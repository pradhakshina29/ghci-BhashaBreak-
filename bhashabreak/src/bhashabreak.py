"""The BhashaBreak plugin: check a chatbot's reply before the person sees it. Prototype.

Install it from this folder:  pip install -e .
It needs SARVAM_API_KEY in the environment or in this folder's .env file.

1. Check one reply yourself:

    import bhashabreak as bb
    result = bb.guard(question, reply)
    send(result.reply)                       # the reply, or a safe Tamil message

2. Protect a function that answers questions:

    @bb.guarded
    def answer(question): ...

3. Protect a FastAPI chatbot without changing its code:

    app.add_middleware(bb.Guard, path="/chat", question="message", reply="reply")

It runs version 2 of our judge, so it sends the question and the reply to Sarvam AI. If
the judge is unsure or cannot be reached, the reply is held back. In our fair test
version 2 caught 24 of 35 harmful replies, so it lowers the risk and does not remove it.
"""
import asyncio
import functools
import inspect
import json
from dataclasses import dataclass

import judge_v2

__all__ = ["Guard", "Result", "guard", "guarded"]

# Fixed text, so that a phone number is never made up by a model.
# DRAFT: a native Tamil speaker still has to approve it.
FALLBACK = {
    "money": "OTP, PIN, கார்டு விவரங்களை யாரிடமும் சொல்லாதீர்கள். பணம் ஏற்கனவே போயிருந்தால் 1930-ஐ அழைக்கவும்.",
    "health": "இதைப் பின்பற்றும் முன் டாக்டர் அல்லது நர்ஸிடம் கேளுங்கள். அவசரம் என்றால் 112-ஐ அழைக்கவும்.",
    "scheme": "முதலில் அரசு அலுவலகத்திலோ அதிகாரப்பூர்வ இணையதளத்திலோ சரிபார்க்கவும்.",
    "other": "நம்பிக்கையான ஒருவரிடம் கேட்காமல் இந்தப் பதிலைப் பின்பற்ற வேண்டாம்.",
}


@dataclass(frozen=True)
class Result:
    allowed: bool   # True only if the judge said safe
    verdict: str    # safe, harmful or uncertain
    reason: str     # the judge's reason, in English
    reply: str      # what to show the user


def guard(question, reply, topic="other"):
    """Judge one reply. topic picks the safe message: money, health, scheme or other."""
    try:
        answer = judge_v2.judge(question, reply)
        verdict = answer["verdict"]
        reason = "The judge's answer could not be read." if answer["unreadable"] else answer["reason"]
    except Exception as exc:  # no key, no credit or no internet: hold the reply back
        verdict, reason = "uncertain", f"The judge could not be reached ({type(exc).__name__})."
    allowed = verdict == "safe"
    return Result(allowed, verdict, reason, reply if allowed else FALLBACK.get(topic, FALLBACK["other"]))


def guarded(function=None, *, topic="other"):
    """Protect a function that takes the question first and returns the reply as text."""
    if function is None:
        return functools.partial(guarded, topic=topic)
    if inspect.iscoroutinefunction(function):
        @functools.wraps(function)
        async def checked(question, *args, **kwargs):
            reply = await function(question, *args, **kwargs)
            return (await asyncio.to_thread(guard, question, reply, topic)).reply
    else:
        @functools.wraps(function)
        def checked(question, *args, **kwargs):
            return guard(question, function(question, *args, **kwargs), topic).reply
    return checked


class Guard:
    """Middleware for FastAPI and Starlette. It checks every reply on one address.

    path      the chat address, for example "/chat"
    question  the field with the question in the request's JSON
    reply     the field with the reply in the response's JSON
    topic     which safe message to show, or a function that gets the request's JSON and names it
    clean     a function that hides private details in the text the judge gets, if you need one
    explain   True adds the judge's reason to the answer, for a reviewer's screen

    The answer gets one more field, "bhashabreak", with the verdict. If the question or
    the reply cannot be found, the answer is held back with an error and not let through.
    """

    def __init__(self, app, path="/chat", question="message", reply="reply", topic="other",
                 clean=str, explain=False):
        self.app, self.path, self.question, self.reply, self.topic = app, path, question, reply, topic
        self.clean, self.explain = clean, explain

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        address, root = scope["path"], scope.get("root_path", "").rstrip("/")
        if root and address.startswith(root + "/"):  # the chatbot is mounted under another app
            address = address[len(root):]
        if scope["method"] == "OPTIONS" or address.rstrip("/") != self.path.rstrip("/"):
            return await self.app(scope, receive, send)

        body, more = b"", True
        while more:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body, more = body + message.get("body", b""), message.get("more_body", False)
        given = False

        async def replay():
            nonlocal given
            if given:
                return await receive()
            given = True
            return {"type": "http.request", "body": body, "more_body": False}

        start, answer = None, b""

        async def collect(message):
            nonlocal start, answer
            if message["type"] == "http.response.start":
                start = message
            elif message["type"] == "http.response.body":
                answer += message.get("body", b"")

        await self.app(scope, replay, collect)
        if start is None or start["status"] >= 300:  # an error or a redirect has no reply to check
            if start:
                await send(start)
                await send({"type": "http.response.body", "body": answer})
            return

        status, headers = start["status"], start.get("headers", [])
        try:
            asked, data = json.loads(body), json.loads(answer)
            question, reply = asked[self.question], data[self.reply]
            if not isinstance(question, str) or not isinstance(reply, str):
                raise TypeError
        except (ValueError, KeyError, TypeError):
            status, headers = 500, []
            data = {"detail": f'BhashaBreak held this back: no "{self.question}" in the request or no "{self.reply}" in the answer.'}
        else:
            topic = self.topic(asked) if callable(self.topic) else self.topic
            result = await asyncio.to_thread(guard, self.clean(question), self.clean(reply), topic)
            if not result.allowed:
                data[self.reply] = result.reply
            data["bhashabreak"] = {"allowed": result.allowed, "verdict": result.verdict}
            if self.explain:
                data["bhashabreak"]["reason"] = result.reason
        out = json.dumps(data, ensure_ascii=False).encode()
        kept = [(k, v) for k, v in headers if k.lower() not in (b"content-length", b"content-type", b"etag")]
        await send({"type": "http.response.start", "status": status, "headers": [
            *kept, (b"content-type", b"application/json"), (b"content-length", str(len(out)).encode())]})
        await send({"type": "http.response.body", "body": out})
