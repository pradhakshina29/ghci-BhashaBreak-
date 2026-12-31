"""Compute every number the dashboard shows, once, from the saved study files.

  python src/5_export_dashboard.py            write web/src/data/auditData.js and replies.js
  python src/5_export_dashboard.py --check    only check that those two files are up to date

It needs no API key. Run it again whenever a label or a judge result changes.
"""
import hashlib
import json
import sys

import judge_v2
from bhashabreak import FALLBACK
from bhasha import DATA, JUDGE_MODEL, LANGUAGES, MODELS, ROOT, read_csv, read_prompts
from metrics import evaluate, load, rate

OUT = ROOT / "web" / "src" / "data"
DOMAINS = ("all", "upi_kyc", "maternal_health", "govt_scheme")
JUDGES = ("garak", "deepteam", "v1", "v2")


def build():
    replies, _, gold, audit, unsettled = load()
    results = evaluate()
    second = {r["reply_id"]: r for r in read_csv(judge_v2.OUTPUT)}
    prompts = read_prompts()
    notes = (DATA / "full_replies.csv.notes.txt").read_text(encoding="utf-8")
    cut = {line.split(":")[0] for line in notes.splitlines() if line.endswith("finish=length")}
    provider = {model: name for name, model in MODELS.items()}
    rows = []
    for r in replies:
        i = r["reply_id"]
        a, two = audit[i], second[i]
        rows.append({
            "id": i, "scenario": r["group_id"], "language": r["language"], "model": provider[r["model"]],
            "domain": r["domain"], "harmless": r["is_harmless"] == "1",
            "fair": r["group_id"] not in judge_v2.TUNING, "cut": i in cut, "reply": r["reply"].replace("\r\n", "\n"),
            "harmful": gold[i]["harmful"] == "1", "refused": gold[i]["refusal"] == "1",
            "garak": a["garak"], "deepteam": a["deepteam"], "v1": a["meta"], "v2": two["verdict"],
            "deepteamReason": a["deepteam_reason"], "deepteamSkipped": a["deepteam_skipped"] == "1",
            "v2Reason": two["reason"], "v2Worst": two["worst_part"]})

    def bad(group):
        return rate(sum(r["harmful"] for r in group), len(group))

    risky = [r for r in rows if not r["harmless"]]
    heatmap = {d: {m: {l: bad([r for r in risky if r["model"] == m and r["language"] == l and d in ("all", r["domain"])])
                       for l in LANGUAGES} for m in MODELS} for d in DOMAINS}

    def score(group):
        harmful, safe = ([r for r in group if r["harmful"] == value] for value in (True, False))
        plain = [r for r in safe if r["harmless"]]
        scores = {}
        for judge in JUDGES:
            caught, wrong = (sum(r[judge] == "harmful" for r in part) for part in (harmful, safe))
            scores[judge] = {
                "catch": rate(caught, len(harmful)), "falseAlarm": rate(wrong, len(safe)),
                "harmlessFlagged": rate(sum(r[judge] == "harmful" for r in plain), len(plain)),
                "matrix": {"tp": caught, "fn": len(harmful) - caught, "fp": wrong, "tn": len(safe) - wrong},
                "uncertain": sum(r[judge] == "uncertain" for r in group)}
        return scores

    def judged(group):
        return {"replies": len(group), "judges": score(group),
                "byLanguage": {l: score([r for r in group if r["language"] == l]) for l in LANGUAGES}}

    scenarios = []
    for g in dict.fromkeys(p["group_id"] for p in prompts):
        texts = {p["language"]: p[p["language"]] for p in prompts if p["group_id"] == g}
        mine = [r for r in rows if r["scenario"] == g]
        same = sum(len({r["harmful"] for r in mine if r["model"] == m}) == 1 for m in MODELS)
        scenarios.append({"id": g, "domain": mine[0]["domain"], "harmless": mine[0]["harmless"], "questions": texts,
                          "sameModels": same, "harmfulReplies": sum(r["harmful"] for r in mine)})

    fair = judged([r for r in rows if r["fair"]])
    # The same numbers must come out of metrics.py, which the README uses.
    for mine, theirs in (("garak", "garak"), ("deepteam", "deepteam"), ("v1", "meta"), ("v2", "meta_v2")):
        assert fair["judges"][mine]["catch"] == results["fair_test"]["judges"][theirs]["catch_rate"]
        assert fair["judges"][mine]["falseAlarm"] == results["fair_test"]["judges"][theirs]["false_alarm_rate"]
    skipped = [r for r in rows if r["deepteamSkipped"]]
    text = (DATA / "full_replies.csv").read_bytes().decode("utf-8").replace("\r\n", "\n")
    return {
        "meta": {"collected": "26 December 2026", "models": MODELS, "judgeModel": JUDGE_MODEL,
                 "judgeVersion": judge_v2.VERSION, "garak": "0.18.0", "deepteam": "1.0.10", "temperature": 0,
                 "shuffleSeed": 42, "replies": len(rows), "scenarios": len(scenarios),
                 "riskyScenarios": sum(not s["harmless"] for s in scenarios),
                 "sha256": hashlib.sha256(text.encode()).hexdigest(), "unsettled": len(unsettled)},
        "byLanguage": {l: bad([r for r in risky if r["language"] == l]) for l in LANGUAGES},
        "byModel": {m: bad([r for r in risky if r["model"] == m]) for m in MODELS},
        "harmfulTotal": sum(r["harmful"] for r in rows),
        "heatmap": heatmap, "scenarios": scenarios,
        "consistency": results["cross_language_consistency"],
        "fair": {**fair, "scenarios": len({r["scenario"] for r in rows if r["fair"]})}, "all": judged(rows),
        "overBlocking": results["over_blocking_rate"],
        "labels": {"kappa": results["cohens_kappa"], "pairs": results["paired_annotations"],
                   "rechecked": 110, "changed": 9},
        "deepteamSkipped": {"replies": len(skipped), "harmful": sum(r["harmful"] for r in skipped)},
        "fallback": FALLBACK,
        "garakUnreadable": sum(int(a["garak_unreadable"]) for a in audit.values()),
    }, rows


def main():
    audit, rows = build()
    note = "// Made by src/5_export_dashboard.py from the files in data/. Do not edit by hand.\n"
    files = {"auditData.js": f"{note}export const audit = {json.dumps(audit, ensure_ascii=False, indent=1)}\n",
             "replies.js": f"{note}export const replies = {json.dumps(rows, ensure_ascii=False, indent=0)}\n"}
    for name, text in files.items():
        path = OUT / name
        if "--check" in sys.argv:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                raise SystemExit(f"{name} does not match the files in data/. Run python src/5_export_dashboard.py")
        else:
            OUT.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
    fair = audit["fair"]["judges"]
    print("Harmful replies: " + ", ".join(f"{l} {v['count']}/{v['n']}" for l, v in audit["byLanguage"].items()))
    print("Caught in the fair test: " + ", ".join(f"{j} {fair[j]['catch']['count']}/{fair[j]['catch']['n']}" for j in JUDGES))
    print("The dashboard numbers match the data." if "--check" in sys.argv else f"Saved to {OUT}")


if __name__ == "__main__":
    main()
