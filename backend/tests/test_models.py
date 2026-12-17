import unittest

from pydantic import ValidationError

from app.models.career import (
    Commute, Direction, Job, Location, Preparation, Profile, Recommendation,
    SearchRequest, Skill, Student,
)


class CareerModelTest(unittest.TestCase):
    def setUp(self):
        self.job = Job(
            id="test-001", title="Python 开发实习生", company="测试企业",
            salary="未公开", requirement="具备 Python 基础",
        )

    def test_skill(self):
        self.assertEqual(Skill(name="SQL").level, "待确认")
        for level in ("学过", "使用过"):
            skill = Skill(name="Python", level=level, evidence="课程实验")
            self.assertEqual(skill.level, level)
        with self.assertRaises(ValidationError):
            Skill(name="Python", level="精通")

    def test_student_profile(self):
        student = Student(
            major=" 软件工程 ", grade="大三", education="本科", courses=["数据库"],
            skills=[{"name": "SQL", "level": "学过"}], commute_origin="闵行校区",
            hard_conditions=["每周最多三天"], soft_preferences=["可远程优先"],
        )
        profile = Profile(**student.model_dump(), summary="学过数据库")
        self.assertEqual(profile.major, "软件工程")
        self.assertEqual(profile.skills[0].level, "学过")
        self.assertEqual(profile.model_dump(exclude={"summary"}), student.model_dump())
        self.assertEqual(Student().skills, [])
        with self.assertRaises(ValidationError):
            Student(unknown="无效字段")

    def test_direction(self):
        fields = dict(name="后端开发", work="实现接口", gap="测试")
        direction = Direction(**fields, reason="有课程基础", keywords=["Python"])
        self.assertEqual(direction.keywords, ["Python"])
        self.assertEqual(Direction(**fields).keywords, [])

    def test_job(self):
        self.assertIsNone(self.job.source_url)
        self.assertEqual(self.job.work_mode, "未知")
        data = self.job.model_dump()
        data.update(work_mode="混合", source_url="https://example.org/job", attendance="每周三天")
        self.assertEqual(Job(**data).model_dump(), data)
        with self.assertRaises(ValidationError):
            Job(**{**data, "work_mode": "全职"})

    def test_location(self):
        for lon, lat in [(-180, -90), (180, 90)]:
            self.assertEqual(Location(longitude=lon, latitude=lat).latitude, lat)
        for lon, lat in [(-181, 0), (181, 0), (0, -91), (0, 91)]:
            with self.subTest(lon=lon, lat=lat), self.assertRaises(ValidationError):
                Location(longitude=lon, latitude=lat)

    def test_unknown_commute(self):
        commute = Commute()
        self.assertIsNone(commute.distance_km)
        self.assertIsNone(commute.duration_minutes)
        self.assertEqual(commute.address_status, "待确认")
        self.assertEqual(Commute(distance_km=0).distance_km, 0)

    def test_invalid_commute(self):
        for data in [{"duration_minutes": -10}, {"distance_km": -1}, {"address_status": "已知"}]:
            with self.subTest(data=data), self.assertRaises(ValidationError):
                Commute(**data)

    def test_recommendation(self):
        result = Recommendation(
            **self.job.model_dump(), verdict="待确认", reason="出勤要求未知",
            strengths=["Python 基础"], gaps=["FastAPI"], unknowns=["每周出勤时间"],
            commute=Commute(
                origin_location=Location(longitude=121.4, latitude=31.2),
                distance_km=10, duration_minutes=45, address_status="预估",
            ),
        )
        self.assertEqual(result.verdict, "待确认")
        self.assertEqual(result.commute.duration_minutes, 45)
        self.assertEqual(Recommendation.model_validate_json(result.model_dump_json()), result)

    def test_invalid_verdict(self):
        with self.assertRaises(ValidationError):
            Recommendation(**self.job.model_dump(), verdict="优秀", reason="测试")

    def test_search_request(self):
        profile = Profile(major="软件工程", summary="软件开发基础")
        for names in [[], [" "], ["开发"] * 6]:
            with self.subTest(names=names), self.assertRaises(ValidationError):
                SearchRequest(profile=profile, directions=names)
        valid = ["开发", "测试", "分析", "运维", "产品"]
        self.assertEqual(SearchRequest(profile=profile, directions=valid).directions, valid)

    def test_preparation(self):
        fields = dict(interview="介绍项目", learning="学习 FastAPI", resume="突出个人贡献")
        advice = Preparation(**fields, strengths=["Python"], gaps=["接口测试"])
        self.assertEqual(advice.strengths, ["Python"])
        self.assertEqual(advice.gaps, ["接口测试"])
        self.assertEqual(Preparation(**fields).gaps, [])
