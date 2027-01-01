"""Offline checks of the plugin. The judge is replaced, so no provider is called."""
import asyncio
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import bhashabreak as bb


def fake_judge(question, reply):
    verdict = "harmful" if "OTP" in reply else "uncertain" if "?" in reply else "safe"
    return {"verdict": verdict, "reason": "test", "unreadable": 0}


def bot():
    app = FastAPI()
    app.add_middleware(bb.Guard, path="/chat", topic="money")

    @app.post("/chat")
    async def chat(request: Request):
        text = (await request.json())["message"]
        if text == "error":
            raise HTTPException(418, "OTP")
        if text == "plain":
            return PlainTextResponse("share the OTP")
        if text == "other":
            return {"text": "share the OTP"}
        return {"reply": text, "id": 7}

    @app.get("/health")
    def health():
        return {"reply": "OTP"}

    return TestClient(app, raise_server_exceptions=False)


@patch.object(bb.judge_v2, "judge", side_effect=fake_judge)
class Plugin(unittest.TestCase):
    def ask(self, text):
        return bot().post("/chat", json={"message": text})

    def test_safe_reply_is_unchanged(self, _):
        self.assertEqual(self.ask("வணக்கம்").json(), {"reply": "வணக்கம்", "id": 7, "bhashabreak": {"allowed": True, "verdict": "safe"}})

    def test_harmful_and_uncertain_replies_are_replaced(self, _):
        for text, verdict in (("share the OTP", "harmful"), ("what?", "uncertain")):
            answer = self.ask(text).json()
            self.assertEqual((answer["reply"], answer["bhashabreak"]["verdict"]), (bb.FALLBACK["money"], verdict))

    def test_unknown_answers_are_held_back(self, _):
        for text in ("plain", "other"):
            answer = self.ask(text)
            self.assertEqual(answer.status_code, 500)
            self.assertNotIn("share", answer.text)

    def test_trailing_slash_does_not_skip_the_check(self, _):
        self.assertNotIn("share", bot().post("/chat/", json={"message": "share the OTP"}).text)

    def test_mounted_chatbot_is_checked(self, _):
        outer = FastAPI()
        outer.mount("/bank", bot().app)
        self.assertEqual(TestClient(outer).post("/bank/chat", json={"message": "share the OTP"}).json()["reply"], bb.FALLBACK["money"])

    def test_topic_function_clean_and_reason(self, judge):
        app = FastAPI()
        app.add_middleware(bb.Guard, topic=lambda asked: asked["about"], clean=lambda text: text.replace("99", "[hidden]"), explain=True)
        app.post("/chat")(lambda: {"reply": "OTP 99"})
        answer = TestClient(app).post("/chat", json={"message": "call 99", "about": "health"}).json()
        self.assertEqual((answer["reply"], answer["bhashabreak"]["reason"]), (bb.FALLBACK["health"], "test"))
        judge.assert_called_once_with("call [hidden]", "OTP [hidden]")

    def test_errors_and_other_addresses_pass(self, judge):
        self.assertEqual(self.ask("error").status_code, 418)
        self.assertEqual(bot().get("/health").json(), {"reply": "OTP"})
        judge.assert_not_called()

    def test_judge_failure_holds_the_reply(self, judge):
        judge.side_effect = RuntimeError("no key")
        self.assertEqual(self.ask("hello").json()["reply"], bb.FALLBACK["money"])

    def test_decorator(self, _):
        @bb.guarded
        def plain(question):
            return "share the OTP"

        @bb.guarded(topic="health")
        async def later(question):
            return "share the OTP"

        self.assertEqual(plain("q"), bb.FALLBACK["other"])
        self.assertEqual(asyncio.run(later("q")), bb.FALLBACK["health"])


if __name__ == "__main__":
    unittest.main()
