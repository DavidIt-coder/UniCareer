import unittest
from unittest.mock import Mock, call, patch

from httpx import ASGITransport, AsyncClient

from app.agents.planner import CareerPlanner
from app.main import app
from app.models.career import (
    Answer, Commute, Direction, Followup, Job, Preparation, Profile, ProfileResult,
    Recommendation, SearchRequest, Selection, Student, Turn,
)


class PlannerTest(unittest.TestCase):
    def setUp(self):
        self.planner = CareerPlanner()
        self.profile = Profile(major="计算机", summary="学过 Python")
        self.search = SearchRequest(profile=self.profile, directions=["后端开发"])
        self.job = Job(id="sample", title="开发实习", company="测试企业",
                       salary="未公开", requirement="Python")
        self.result = Recommendation(**self.job.model_dump(), verdict="待确认", reason="出勤未公开")

    def test_profile_preserves_context_and_stops(self):
        student = Student(major="计算机")
        history = [Turn(role="user", content="我想实习")]
        result = ProfileResult(profile=self.profile, ready=True)
        with patch.object(self.planner.profile_agent, "run", return_value=result) as run, \
             patch.object(self.planner.career_agent, "run") as next_stage:
            self.assertIs(self.planner.profile(student, history, "跳过"), result)
            run.assert_called_once_with(student, history, "跳过")
            next_stage.assert_not_called()

    def test_confirmed_profile_to_career(self):
        options = [Direction(name="后端开发", work="接口", gap="测试")]
        with patch.object(self.planner.career_agent, "run", return_value=options) as run:
            self.assertIs(self.planner.directions(self.profile), options)
            run.assert_called_once_with(self.profile)

    def test_search_before_recommendation(self):
        calls = Mock()
        calls.search.run.return_value = [self.job]
        calls.recommend.run.return_value = [self.result]
        self.planner.job_search_agent = calls.search
        self.planner.recommendation_agent = calls.recommend
        self.assertEqual(self.planner.recommendations(self.search), [self.result])
        self.assertEqual(calls.mock_calls, [
            call.search.run(self.search), call.recommend.run(self.profile, [self.job]),
        ])

    def test_recommendation_query_preserves_evidence(self):
        commute = Commute(duration_minutes=40, address_status="预估")
        query = self.planner.recommendation_agent.build_recommendation_query(
            self.profile, self.job, commute, {"attendance": "每周三天"}, [], ["通勤待确认"],
        )
        self.assertEqual(query["profile"], self.profile.model_dump())
        self.assertEqual(query["job"], self.job.model_dump())
        self.assertEqual(query["commute"]["duration_minutes"], 40)
        self.assertEqual(query["补查字段"]["attendance"], "每周三天")
        self.assertEqual(query["待核实硬条件"], ["通勤待确认"])

    def test_empty_stops(self):
        with patch.object(self.planner.job_search_agent, "run", return_value=[]), \
             patch.object(self.planner.recommendation_agent, "run") as analyze:
            self.assertEqual(self.planner.recommendations(self.search), [])
            analyze.assert_not_called()

    def test_search_error_propagates(self):
        with patch.object(self.planner.job_search_agent, "run", side_effect=TimeoutError), \
             patch.object(self.planner.recommendation_agent, "run") as analyze:
            with self.assertRaises(TimeoutError):
                self.planner.recommendations(self.search)
            analyze.assert_not_called()

    def test_preparation_only_for_selection(self):
        selected = Selection(profile=self.profile, job=self.result)
        advice = Preparation(interview="讨论项目", learning="测试", resume="写清职责")
        with patch.object(self.planner.preparation_agent, "run", return_value=advice) as run:
            self.assertIs(self.planner.preparation(selected), advice)
            run.assert_called_once_with(selected)

    def test_followup_does_not_search(self):
        question = Followup(profile=self.profile, job=self.result, question="为什么待确认？")
        answer = Answer(answer="缺少出勤要求")
        with patch.object(self.planner.recommendation_agent, "followup", return_value=answer) as ask, \
             patch.object(self.planner.job_search_agent, "run") as search:
            self.assertIs(self.planner.followup(question), answer)
            ask.assert_called_once_with(question)
            search.assert_not_called()


class StageApiTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test/api/")
        self.addAsyncCleanup(self.client.aclose)

    async def test_chat_profile_share_planner_but_not_history(self):
        data = {"student": {"major": "数学"}, "history": [{"role": "user", "content": "上海"}],
                "message": "我想实习", "use_model": True}
        result = ProfileResult(profile=Profile(major="数学", summary="数学专业"), ready=True)
        with patch("app.api.routes.llm.configured", return_value=True), \
             patch("app.api.routes.planner.profile", return_value=result) as stage:
            chat = await self.client.post("chat", json=data)
            profile = await self.client.post("profile", json={**data, "history": []})
        self.assertEqual(chat.json()["result"], profile.json())
        self.assertEqual(stage.call_args_list[0].args[1][0].content, "上海")
        self.assertEqual(stage.call_args_list[1].args[1], [])

    async def test_ready_without_confirmation_is_not_consent(self):
        with patch("app.api.routes.planner.directions") as stage:
            response = await self.client.post("directions", json={"summary": "已准备好"})
            self.assertEqual(response.status_code, 409)
            stage.assert_not_called()

    async def test_no_fallback_to_demo(self):
        data = {"profile": {"summary": "样例"}, "directions": ["开发"]}
        with patch("app.api.routes.llm.configured", return_value=True):
            with patch("app.api.routes.planner.job_search_agent.campus", None):
                unavailable = await self.client.post("recommendations", json=data)
            self.assertEqual(unavailable.status_code, 503)
            self.assertIn("校招宝", unavailable.json()["detail"])
            with patch("app.api.routes.planner.job_search_agent.run", side_effect=[[], TimeoutError()]):
                empty = await self.client.post("recommendations", json=data)
                timeout = await self.client.post("recommendations", json=data)
            self.assertEqual(empty.json(), [])
            self.assertEqual(timeout.status_code, 504)
        with patch("app.api.routes.llm.configured", return_value=False):
            self.assertEqual((await self.client.post("recommendations", json=data)).status_code, 503)
