"""The BhashaBreak guard: check a chatbot's reply before the user sees it. Prototype.

    import bhashabreak as bb
    result = bb.guard(question, reply)
    send(result.reply)            # the chatbot's reply, or a safe Tamil message

It runs version 2 of our judge, so it needs SARVAM_API_KEY in .env, and it sends the
question and the reply to Sarvam AI. If the judge is unsure or cannot be reached, the
reply is held back. In our fair test version 2 caught 24 of 35 harmful replies, so it
lowers the risk and does not remove it.
"""
from dataclasses import dataclass

import judge_v2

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
