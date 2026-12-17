import unittest
from unittest.mock import patch

from app.agents.demo import DemoPlanner

from httpx import ASGITransport, AsyncClient

from app.main import app


class ConsultationTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        self.addAsyncCleanup(self.client.aclose)

    async def post(self, path, data):
        params = {}
        if path == "directions":
            params["confirmed"] = True
        response = await self.client.post("/api/" + path, params=params, json=data)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    @patch("app.api.routes.planner", DemoPlanner())
    @patch("app.services.llm.configured", lambda: True)
    async def test_demo(self):
        self.assertEqual((await self.client.get("/api/health")).json()["mode"], "live")
        profile = await self.post("profile", {
            "school": "示例大学", "major": "计算机", "goal": "实习", "city": "上海",
            "availability": "每周三天", "experience": "Python",
        })
        profile = profile["profile"]
        directions = await self.post("directions", profile)
        jobs = await self.post("recommendations", {
            "profile": profile, "directions": [directions[0]["name"], "运维"],
        })
        self.assertEqual(len(jobs), 2)
        self.assertIn("每周三天", jobs[1]["reason"])
        selected = {"profile": profile, "job": jobs[1]}
        prep = await self.post("preparation", selected)
        self.assertIn("运维", prep["interview"])
        reply = await self.post("followup", {**selected, "question": "出勤要求？"})
        self.assertIn("运维", reply["answer"])

    async def test_incomplete_form(self):
        response = await self.client.post("/api/profile", json={"school": "  "})
        self.assertEqual(response.status_code, 422)

    @patch("app.api.routes.planner", DemoPlanner())
    @patch("app.services.llm.configured", lambda: True)
    async def test_chat_without_experience(self):
        turn = await self.post("chat", {"student": {}, "message": "没有项目，能实习吗？"})
        self.assertIn("感兴趣", turn["answer"])
        reply = await self.post("chat", {"student": turn["student"], "message": "跳过，暑假找兼职"})
        self.assertEqual(reply["student"]["experience"], "")
        self.assertFalse(reply["directions"])
        self.assertTrue(reply["result"]["ready"])
        directions = await self.post("directions", reply["result"]["profile"])
        self.assertIn("兼职", directions[1]["name"])
        profile = await self.post("profile", {"major": "计算机"})
        self.assertEqual(profile["profile"]["experience"], "")

    async def test_model_receives_history(self):
        with patch("app.services.llm.configured", return_value=True), patch(
            "app.services.llm.complete", return_value='{"student":{"city":"上海"},"summary":"上海求职"}'
        ) as complete:
            reply = await self.post("chat", {
                "student": {"major": "数学"},
                "history": [{"role": "user", "content": "我想实习"}], "message": "上海",
            })
            self.assertEqual(complete.call_args.args[0][1]["content"], "我想实习")
            self.assertEqual(reply["student"]["major"], "数学")
            self.assertEqual(reply["student"]["city"], "上海")

    async def test_legacy_demo_requests_never_call_model(self):
        with patch("app.api.routes.planner.profile") as profile:
            old = await self.client.post("/api/profile?demo=true", json={"school": "学校"})
            chat = await self.client.post("/api/chat", json={"student": {}, "message": "你好", "use_model": False})
            self.assertEqual((old.status_code, chat.status_code), (409, 422))
            profile.assert_not_called()

    async def test_bad_upload(self):
        response = await self.client.post("/api/attachments", files={"file": ("bad.jpg", b"bad")})
        self.assertEqual(response.status_code, 422)
