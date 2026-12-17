"""所有外部调用均使用本地样例，测试不消耗服务额度。"""
import unittest
from unittest.mock import Mock, patch

import httpx
from pydantic import ValidationError

from app.agents.job_search_agent import JobSearchAgent, SearchPlan
from app.agents.recommendation_agent import Assessment, Claim, RecommendationAgent, Verification
from app.models.career import Commute, Job, Location, Place, Profile, SearchRequest, Selection
from app.services.amap import AmapService
from app.services.campus import CampusService, CampusUnavailable, normalize
from app.services.tavily import SearchHit, TavilyService


def response(data, status=200):
    return httpx.Response(status, json=data, request=httpx.Request("GET", "https://example.org"))


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.campus = CampusService()
        self.amap = AmapService("test")
        self.row = dict(id=123, company="样例公司", position="软件开发", city="上海",
                        url="https://xiaozhaobao.com.cn/job/123?ref=api&utm_source=api")

    def test_mixed_direction_keywords(self):
        agent = JobSearchAgent()
        req = SearchRequest(profile=Profile(summary="兼职"), directions=["测试", "自填", "运营"],
                            keywords={"运营": ["市场"], "测试": ["软件测试"], "未选": ["无关"]})
        with patch.object(agent, "ask_json", return_value=SearchPlan(keywords=["助理"], work_type="兼职")) as ask:
            plan = agent.build_plan(req)
        self.assertEqual(ask.call_args.args[0]["directions"], ["自填"])
        self.assertEqual(plan.keywords, ["软件测试", "助理", "市场"])
        self.assertEqual(plan.work_type, "兼职")

    @patch("httpx.get")
    def test_reuse_keyword_with_internship_batch(self, get):
        get.return_value = response({"results": []})
        req = SearchRequest(profile=Profile(summary="测试", city="上海市", goal="专业实习", education="本科"),
                            directions=["测试"], keywords={"测试": ["软件测试实习生"]})
        with patch.object(JobSearchAgent, "ask_json") as ask:
            self.assertEqual(JobSearchAgent(self.campus).run(req), [])
            ask.assert_not_called()
        params = get.call_args.kwargs["params"]
        self.assertEqual([params[k] for k in ("q", "city", "batch", "education")], ["软件测试", "上海", "实习", "本科"])

    @patch("httpx.get")
    def test_same_source_search_and_detail(self, get):
        get.side_effect = [response({"results": [self.row, self.row]}),
                           response({"result": {**self.row, "jd": "工作地址：科创路1号\n出勤要求：每周三天"}})]
        agent = JobSearchAgent(self.campus)
        req = SearchRequest(profile=Profile(city="上海", summary="开发"), directions=["软件开发"])
        with patch.object(agent, "build_plan", return_value=SearchPlan(keywords=["开发"], work_type="实习")):
            jobs = agent.run(req)
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0].source_url, self.row["url"])
        self.assertEqual(jobs[0].attendance, "每周三天")
        self.assertEqual(jobs[0].address, "科创路1号")
        self.assertEqual(get.call_args_list[0].kwargs["params"]["batch"], "实习")
        self.assertEqual(get.call_count, 2)

    @patch("httpx.get")
    def test_part_time_and_no_results(self, get):
        get.return_value = response({"results": []})
        self.assertEqual(self.campus.search_jobs(q="店员", work_type="兼职"), [])
        self.assertNotIn("batch", get.call_args.kwargs["params"])

    @patch("httpx.get")
    def test_throttling_not_empty(self, get):
        get.return_value = response({}, 429)
        with self.assertRaises(CampusUnavailable):
            self.campus.search_jobs(q="开发")

    def test_no_cross_posting_extraction(self):
        row = normalize({**self.row, "position": "软件开发、运营", "jd": "工作地址：路1号"})
        self.assertNotIn("address", row)
        with self.assertRaises(ValueError):
            normalize({**self.row, "url": "https://example.org/job/123"})

    def test_restricted_tools(self):
        with self.assertRaises(ValueError):
            JobSearchAgent(self.campus).call_tool("search_web", query="测试")
        with self.assertRaises(ValidationError):
            self.campus.get_job_detail("../other")
        with self.assertRaises(ValidationError):
            self.campus.search_jobs(q="测试", limit=21)
        with self.assertRaises(ValidationError):
            SearchPlan(tool="plan_transit", keywords=["测试"])

    def test_unconfigured(self):
        with self.assertRaisesRegex(RuntimeError, "高德"):
            AmapService("").geocode("示例大学")
        with self.assertRaisesRegex(RuntimeError, "Tavily"):
            TavilyService("").search("示例公司")

    @patch("httpx.post")
    def test_search_hit(self, post):
        post.return_value = response({"results": [{"title": "实习公告", "url": "https://example.org",
                                                   "content": "软件开发", "score": 0.9}]})
        hits = TavilyService("test").search("示例公司")
        self.assertEqual(hits[0].title, "实习公告")
        self.assertEqual(post.call_args.kwargs["json"]["max_results"], 5)

    @patch("httpx.get")
    def test_geocoding_poi_and_units(self, get):
        row = dict(name="学校", address="校区", citycode="021", location="121.5,31.2")
        get.side_effect = [
            response({"status": "1", "geocodes": [row]}),
            response({"status": "1", "pois": [row]}),
            response({"status": "1", "route": {"transits": [
                {"distance": "12500", "cost": {"duration": "2700"}}]}}),
        ]
        start = self.amap.geocode("学校", "上海")
        end = self.amap.search_poi("学校", "上海")[0]
        route = self.amap.plan_transit(start.location, end.location, start.citycode, end.citycode)
        self.assertEqual(get.call_args.kwargs["params"]["city1"], "021")
        self.assertEqual((route.distance_km, route.duration_minutes), (12.5, 45))

    @patch("httpx.get")
    def test_business_error_and_no_match(self, get):
        get.side_effect = [response({"status": "0", "infocode": "10001"}),
                           response({"status": "1", "geocodes": []})]
        with self.assertRaises(RuntimeError):
            self.amap.search_poi("学校", "上海")
        self.assertIsNone(self.amap.geocode("找不到"))

    @patch("httpx.get")
    def test_no_transit(self, get):
        get.return_value = response({"status": "1", "route": {"transits": []}})
        point = Location(longitude=121, latitude=31)
        with self.assertRaises(RuntimeError):
            self.amap.plan_transit(point, point, "021", "021")


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.profile = Profile(city="上海", campus="示例校区", summary="学生", hard_conditions=["日薪至少150元"])
        self.job = Job(id="1", title="软件开发", company="示例公司", salary="未公开",
                       requirement="编程", city="上海", grad_year="2027", batch="实习", work_mode="线下")
        self.map = Mock()
        self.web = Mock()
        self.agent = RecommendationAgent(tavily=self.web, amap=self.map)
        self.assessment = Assessment(reason="技能相符", matches_goal=True)
        self.agent.ask_json = Mock(return_value=self.assessment)
        self.web.search.return_value = []
        self.place = Place(name="示例公司", address="科创路1号", citycode="021",
                           location=Location(longitude=121, latitude=31))
        self.map.search_poi.return_value = []
        self.map.geocode.return_value = self.place
        self.map.plan_transit.return_value = Commute(duration_minutes=40)

    def evaluate(self):
        return self.agent.run(self.profile, [self.job])[0]

    def test_verified_snippet_and_attribution(self):
        self.web.search.return_value = [SearchHit(title="示例公司 2027 实习 软件开发 上海",
            content="日薪180元/天", url="https://example.org/job")]
        self.agent.ask_json.side_effect = [
            Verification(claims=[Claim(field="salary", value="180元/天", index=0)]), self.assessment]
        result = self.evaluate()
        self.assertEqual(result.salary, "180元/天")
        self.assertEqual(result.evidence[0].url, "https://example.org/job")
        self.assertNotIn("示例校区", self.web.search.call_args.kwargs["query"])

    def test_wrong_company_and_year_rejected(self):
        self.web.search.return_value = [
            SearchHit(title=name, content="日薪180元", url="https://example.org")
            for name in ["示例公司 2026 实习 软件开发 上海", "其他公司 2027 实习 软件开发 上海"]]
        self.assertEqual(self.evaluate().salary, "未公开")
        self.agent.ask_json.assert_called_once()

    def test_optional_service_failure(self):
        self.web.search.side_effect = httpx.ConnectTimeout("timeout")
        self.map.search_poi.side_effect = RuntimeError("失败")
        result = self.evaluate()
        self.assertEqual(result.id, self.job.id)
        self.assertIsNone(result.commute)
        self.assertEqual(result.verdict, "待确认")

    def test_estimated_address(self):
        self.map.search_poi.return_value = [self.place]
        result = self.evaluate()
        self.assertEqual(result.commute.address_status, "预估")
        self.assertIsNone(result.address)

    def test_many_places_need_confirmation(self):
        other = self.place.model_copy(update={"address": "二号园区"})
        self.map.search_poi.return_value = [self.place, other]
        result = self.evaluate()
        self.assertEqual(len(result.places), 2)
        self.map.plan_transit.assert_not_called()
        selected = self.agent.confirm_place(Selection(profile=self.profile, job=result), 1)
        self.assertEqual(selected.commute.destination, "二号园区")
        self.map.plan_transit.assert_called_once()
        self.web.search.assert_called_once()

    def test_online_skips_map_and_no_missing_fields(self):
        self.job.work_mode = "线上"
        self.job.salary = "200元/天"
        self.assertIsNone(self.evaluate().commute)
        self.web.search.assert_not_called()
        self.assertEqual(self.map.mock_calls, [])
