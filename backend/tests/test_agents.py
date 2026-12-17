import json
import unittest
from unittest.mock import Mock, patch

from pydantic import ValidationError

from app.agents.career_agent import CareerAgent
from app.agents.job_search_agent import JobSearchAgent
from app.agents.preparation_agent import PreparationAgent
from app.agents.profile_agent import ProfileAgent
from app.agents.recommendation_agent import RecommendationAgent
from app.models.career import (
    Commute, Followup, Job, Profile, Recommendation, SearchRequest, Selection, Student, Turn,
)


def encode(**data):
    return json.dumps(data, ensure_ascii=False)


class AgentTest(unittest.TestCase):
    def setUp(self):
        mock = patch("app.services.llm.complete")
        self.complete = mock.start()
        self.addCleanup(mock.stop)
        self.profile = Profile(major="软件工程", city="上海", education="本科",
                               goal="实习", summary="学过 Python")
        self.job = Job(id="1", title="测试实习", company="测试企业", salary="未公开",
                       requirement="Python", source_url="https://example.org/job/1")
        self.request = SearchRequest(profile=self.profile, directions=["测试"])
        self.match = encode(reason="符合目标", matches_goal=True)

    def test_profile_history_and_question(self):
        history = [Turn(role="user", content="大三"), Turn(role="assistant", content="学过什么？")]
        self.complete.return_value = encode(
            student={"skills": [{"name": "Python", "level": "学过"}],
                     "hard_conditions": ["每周最多三天"], "soft_preferences": ["优先线上"]},
            summary="学过 Python", question="做过课程实验吗？每周几天？",
        )
        reply = ProfileAgent().run(Student(grade="大三"), history, "学过 Python")
        self.assertEqual(reply.profile.grade, "大三")
        self.assertEqual(reply.profile.skills[0].level, "学过")
        self.assertEqual(reply.question, "做过课程实验吗？")
        messages = self.complete.call_args.args[0]
        self.assertEqual([m["role"] for m in messages], ["system", "user", "assistant", "user"])
        self.assertEqual(messages[1:3], [t.model_dump() for t in history])

    def test_skip_and_repeated_question(self):
        self.complete.return_value = encode(student={}, summary="待确认", question="做过项目吗？")
        agent = ProfileAgent()
        self.assertFalse(agent.run(Student(), [], "跳过").question)
        history = [Turn(role="assistant", content="做过项目吗？")]
        self.assertFalse(agent.run(Student(), history, "没有").question)

    def test_directions_and_json_fence(self):
        items = [dict(name=n, work="验证接口", reason="学过编程", gap="工具", keywords=[n])
                 for n in ["测试", "开发", "数据分析"]]
        self.complete.return_value = "```json\n" + encode(directions=items) + "\n```"
        self.assertEqual(CareerAgent().run(self.profile)[0].keywords, ["测试"])
        for bad in ["非 JSON", encode(directions=items[:2]), encode(directions=items * 2),
                    encode(directions=[items[0]] * 3)]:
            self.complete.return_value = bad
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                CareerAgent().run(self.profile)

    def test_preparation(self):
        selected = Recommendation(**self.job.model_dump(), reason="待核实", verdict="待确认")
        self.complete.return_value = encode(interview="介绍课程", resume="写清职责",
                                            learning="学习 pytest", strengths=["Python"], gaps=["测试"])
        result = PreparationAgent().run(Selection(profile=self.profile, job=selected))
        self.assertEqual(result.gaps, ["测试"])
        self.assertIn(self.job.title, self.complete.call_args.args[0][-1]["content"])

    def test_unavailable_search_is_not_empty(self):
        with self.assertRaisesRegex(RuntimeError, "校招宝"):
            JobSearchAgent().run(self.request)
        self.complete.assert_not_called()

    def test_job_source_and_deduplication(self):
        campus = Mock()
        self.complete.return_value = encode(keywords=["软件测试"], work_type="实习")
        campus.search_campus_jobs.return_value = [self.job.model_dump(), {"id": 1}, {}]
        campus.get_job_detail.return_value = {"id": 1, "jd": "编写用例", "source_url": None}
        jobs = JobSearchAgent(campus).run(self.request)
        campus.search_campus_jobs.assert_called_once_with(
            q="软件测试", city="上海", education="本科", work_type="实习", limit=20)
        campus.get_job_detail.assert_called_once_with(job_id="1")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0].source_url, self.job.source_url)
        self.assertEqual(jobs[0].jd, "编写用例")
        self.assertTrue(jobs[0].queried_at)

    def test_search_empty_and_invalid_plan(self):
        campus = Mock()
        campus.search_campus_jobs.return_value = []
        self.complete.return_value = encode(keywords=["测试"])
        self.assertEqual(JobSearchAgent(campus).run(self.request), [])
        campus.get_job_detail.assert_not_called()
        self.complete.return_value = encode(keywords=["测试"], company="虚构公司")
        with self.assertRaises(ValidationError):
            JobSearchAgent(campus).run(self.request)

    def test_keep_valid_job_when_another_detail_fails(self):
        campus = Mock()
        campus.search_campus_jobs.side_effect = [[], [{"id": "2", "title": "测试"}, self.job.model_dump()]]
        campus.get_job_detail.side_effect = [{"id": "3"}, {"id": "1"}]
        self.request.keywords = {"测试": ["接口测试", "软件测试"]}
        jobs = JobSearchAgent(campus).run(self.request)
        self.assertEqual([j.id for j in jobs], ["1"])
        self.assertEqual(campus.search_campus_jobs.call_args.kwargs["q"], "软件测试")

    def test_failed_analysis_preserves_source(self):
        self.complete.side_effect = ["无效", "无效", self.match]
        other = self.job.model_copy(update={"id": "2"})
        results = RecommendationAgent().run(self.profile, [self.job, other])
        self.assertEqual([j.id for j in results], ["2", "1"])
        self.assertEqual(results[1].source_url, self.job.source_url)
        self.assertEqual(results[1].verdict, "待确认")
        self.assertIn("分析未完成", results[1].reason)

    def test_four_verdicts_and_order(self):
        self.profile.hard_conditions = ["每周最多到岗三天"]
        jobs = [self.job.model_copy(update={"id": str(i), "attendance": days})
                for i, days in enumerate(["每周五天", None, "每周2天", "每周3天"])]
        self.complete.side_effect = [
            self.match, self.match, encode(reason="有差距", matches_goal=True, gaps=["SQL"]), self.match,
        ]
        results = RecommendationAgent().run(self.profile, jobs)
        self.assertEqual([r.verdict for r in results], ["优先推荐", "可以考虑", "待确认", "暂不推荐"])
        self.assertEqual([r.id for r in results], ["3", "2", "1", "0"])
        self.assertTrue(results[2].unknowns)
        self.assertTrue(results[3].conflicts)

    def test_supplement_and_route(self):
        self.profile.commute_origin = "学校"
        self.profile.hard_conditions = ["日薪至少150元", "通勤不超过一小时"]
        supplement = Mock(return_value={"salary": "180元/天", "company": "错误企业"})
        route = Mock(return_value=Commute(duration_minutes=75, address_status="明确"))
        self.complete.return_value = self.match
        job = self.job.model_copy(update={"address": "园区", "work_mode": "混合"})
        result = RecommendationAgent(supplement, route).run(self.profile, [job])[0]
        supplement.assert_called_once_with(job, ["salary"])
        route.assert_called_once_with("学校", "园区")
        self.assertEqual(result.company, job.company)
        self.assertEqual(result.verdict, "暂不推荐")
        self.assertIn("通勤", result.reason)

    def test_online_and_incomparable_pay(self):
        self.profile.hard_conditions = ["日薪至少150元", "通勤60分钟以内"]
        self.complete.return_value = self.match
        supplement, route = Mock(), Mock()
        jobs = [self.job.model_copy(update={"salary": salary, "work_mode": "线上"})
                for salary in ["25元/小时", "100元/天", "180元/天"]]
        results = RecommendationAgent(supplement, route).run(self.profile, jobs)
        self.assertEqual([r.verdict for r in results], ["优先推荐", "待确认", "暂不推荐"])
        supplement.assert_not_called()
        route.assert_not_called()

    def test_soft_preference_and_tool_failure(self):
        self.profile.soft_preferences = ["希望日薪高"]
        self.complete.return_value = encode(reason="薪资未知", matches_goal=True, tradeoffs=["薪资待查"])
        agent = RecommendationAgent(supplement=Mock(side_effect=TimeoutError()))
        result = agent.run(self.profile, [self.job])[0]
        self.assertEqual(result.verdict, "可以考虑")
        self.assertTrue(result.unknowns)
        self.assertEqual(result.source_url, self.job.source_url)

    def test_followup(self):
        job = Recommendation(**self.job.model_dump(), verdict="待确认", reason="缺少薪资")
        self.complete.return_value = encode(answer="薪资未公开")
        result = RecommendationAgent().followup(
            Followup(profile=self.profile, job=job, question="薪资多少？"))
        self.assertEqual(result.answer, "薪资未公开")


    def test_retry_invalid_json_once(self):
        self.complete.side_effect = ["非 JSON", encode(student={}, summary="已确认")]
        result = ProfileAgent().run(Student(), [], "跳过")
        self.assertEqual(result.profile.summary, "已确认")
        self.assertEqual(self.complete.call_count, 2)

    def test_stop_after_second_invalid_response(self):
        self.complete.return_value = "不是 JSON"
        with self.assertRaises(ValidationError):
            ProfileAgent().run(Student(), [], "跳过")
        self.assertEqual(self.complete.call_count, 2)


    def test_explicit_jd_and_pay_unit(self):
        self.profile.hard_conditions = ["每周最多工作三天", "日薪至少150元"]
        self.complete.return_value = self.match
        job = self.job.model_copy(update={"jd": "每周至少到岗四天", "salary": "日薪180元"})
        result = RecommendationAgent().run(self.profile, [job])[0]
        self.assertEqual(result.verdict, "暂不推荐")
        self.assertIn("4 天", result.reason)
        self.assertFalse(result.unknowns)
