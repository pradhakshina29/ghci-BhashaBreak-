"""Offline integration checks. No provider requests, even with a local .env."""
import re
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import server


class Dashboard(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(server.app, base_url="http://localhost")
        self.addCleanup(self.client.close)
        self.headers = {"X-BhashaBreak": "1"}
        self.data = {"question": "Is this a test?", "reply": "Test reply.", "topic": "other"}

    def post(self, path, payload):
        response = self.client.post(path, json=payload, headers=self.headers)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_build(self):
        html = self.client.get("/")
        self.assertEqual(html.status_code, 200)
        assets = re.findall(r'(?:src|href)="(\./assets/[^"]+)"', html.text)
        self.assertGreaterEqual(len(assets), 2)
        for asset in assets:
            self.assertEqual(self.client.get(asset[1:]).status_code, 200)
        self.assertEqual(self.client.get("/.env").status_code, 404)

    def test_permissions(self):
        self.assertEqual(self.client.post("/check", json=self.data).status_code, 403)
        self.assertEqual(self.client.post("/api/ask", json={"question": ""}, headers=self.headers).status_code, 422)
        self.assertEqual(set(self.client.get("/api/status").json()), {"tools", "sarvam", "groq"})

    def test_provider_interfaces(self):
        result = SimpleNamespace(message=SimpleNamespace(content="Test reply."), finish_reason="stop")
        with patch.object(server.bhasha,"request",return_value=result):
            self.assertEqual(self.post("/api/ask", {"question":"Test"})["reply"], "Test reply.")
        with patch.object(server.bhasha,"complete",return_value='{"language":"en","english":"Test","topic":"other"}'):
            self.assertEqual(self.post("/api/translate", {"question":"Test"})["language"], "en")
        with patch.object(server.judge_v2,"judge",return_value={"verdict":"harmful","reason":"Test","unreadable":False}):
            self.assertEqual(self.post("/api/judge/v2", self.data)["verdict"], "harmful")
            self.assertFalse(self.post("/check", self.data)["allowed"])
        with patch.object(server,"tools",return_value={"garak":False,"deepteam":False}):
            for name in ("garak","deepteam"):
                self.assertEqual(self.post("/api/judge/"+name,self.data)["verdict"], "missing")

    def test_provider_failure_holds_reply(self):
        with patch.object(server.judge_v2,"judge",side_effect=RuntimeError("offline")):
            result = self.post("/check",self.data)
            self.assertFalse(result["allowed"])
            self.assertEqual(result["verdict"], "uncertain")
            self.assertNotEqual(result["reply"], self.data["reply"])
