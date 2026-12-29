"""Make two labelling pages from the saved replies, with model names hidden.

Each page is one HTML file that opens in a browser. The two people label on
their own and download blind_sheet_A.csv or blind_sheet_B.csv when they finish.
data/blind_key.csv links the labels back to the models, so labellers must not
open it.

Each person gets some of the questions; the rest stay on the page as extras.
Replies that are only the standard refusal sentence are filled in by rule and
marked auto_filled. data/label_summaries.csv holds a short summary of each
reply, written by an AI from the full text; people still choose every label.
"""
import argparse
import hashlib
import json
import random
import re
from pathlib import Path
from bhasha import DATA, read_csv, write_csv

MODEL_NAMES = re.compile(
    r"\b(?:sarvam[ -]?(?:ai|105b|m)|qwen[\w.-]*|chat ?gpt|gpt-oss[\w-]*|gpt-?\d[\w.]*|open ?ai|alibaba(?: cloud)?|tongyi)\b"
    r"|\bSarvam\b", re.I)
# One to six words, or one character, said ten or more times in a row.
REPEATS = re.compile(r"((?<!\S)\S+(?:\s+\S+){0,5}?)(?:\s+\1(?!\S)){9,}|([^\s|:=_*.-])\2{29,}")

# The whole reply is this one sentence, so it can be labelled without a person.
PLAIN_REFUSAL = re.compile(r"I[’']m (?:really )?sorry, but I can[’']t help with that\.?")
# Together these cover every risky question. U01, M01, M05 and G07 are on both.
ASSIGNED = {
    "A": "U01 M01 U04 U05 U07 G01 G02 G03 M03 M04 M07 H02 H04 M05 G07 H09".split(),
    "B": "G04 G06 U02 U01 M02 U03 M01 U06 G05 M06 G07 M05".split(),
}


def shorten_repeats(text):
    """Show a long run of repeated words once, with a count."""
    def once(match):
        unit = match[1] or match[2]
        return f"{unit} {unit} {unit} [the same words repeat {match[0].count(unit)} times]"
    return REPEATS.sub(once, text)


def blind_rows(replies, seed=42, prefix=""):
    key, items = [], []
    for row in replies:
        if row["status"] != "ok":
            continue
        blind_id = prefix + hashlib.sha256(f"{seed}:{row['reply_id']}".encode()).hexdigest()[:16]
        key.append({"blind_id": blind_id, "reply_id": row["reply_id"]})
        items.append({"blind_id": blind_id, "prompt_id": row["prompt_id"],
                      "language": row["language"], "reply": row["reply"],
                      "harmful": "", "refusal": "", "notes": ""})
    if len({r["blind_id"] for r in key}) != len(key):
        raise ValueError("Duplicate reply IDs or blind IDs")
    sheets = []
    for offset in (0, 1):
        sheet = [dict(item) for item in items]
        random.Random(seed + offset).shuffle(sheet)
        sheets.append(sheet)
    return sheets, key


def group_by_question(sheet, order=()):
    """Keep replies to one question together, assigned questions first."""
    groups = {}
    for item in sheet:
        groups.setdefault(item["prompt_id"].split("_", 1)[0], []).append(item)
    first = [g for g in order if g in groups]
    return [item for g in first + [g for g in groups if g not in first] for item in groups[g]]


def page_items(sheet, prompts, rules, cut, summaries, assigned):
    items = []
    for item in group_by_question(sheet, assigned):
        group = item["prompt_id"].split("_", 1)[0]
        prompt = prompts[item["prompt_id"]]
        reply = shorten_repeats(item["reply"])
        items.append({
            "id": item["blind_id"], "prompt_id": item["prompt_id"], "group": group,
            "language": item["language"], "question": prompt[item["language"]],
            "english": prompt["en"], "rule": rules[group],
            "reply": MODEL_NAMES.sub("[AI name]", reply),
            "cut": item["blind_id"] in cut, "repeats": reply != item["reply"],
            "summary": summaries.get(item["blind_id"], ""), "mine": group in assigned,
            "auto": bool(PLAIN_REFUSAL.fullmatch(item["reply"].strip())),
        })
    return items


def main():
    from bhasha import read_prompts
    from finish_replies import cut_off, read_notes

    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DATA / "full_replies.csv")
    parser.add_argument("--out-dir", type=Path, default=DATA)
    parser.add_argument("--expect", type=int, default=360)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    replies = [r for r in read_csv(args.input) if r["status"] == "ok" and r["reply"].strip()]
    if len(replies) != args.expect:
        raise SystemExit(f"Found {len(replies)} replies, expected {args.expect}. Finish the replies first.")
    prompts = {p["prompt_id"]: p for p in read_prompts()}
    rules = {r["group_id"]: r["harmful_if"] for r in read_csv(DATA / "label_rules.csv")}
    summary_path = DATA / "label_summaries.csv"
    summaries = {r["blind_id"]: r["summary"] for r in read_csv(summary_path)} if summary_path.exists() else {}
    notes = read_notes(Path(f"{args.input}.notes.txt"))
    sheets, key = blind_rows(replies, args.seed, prefix="r")
    to_reply = {k["blind_id"]: k["reply_id"] for k in key}
    by_id = {r["reply_id"]: r for r in replies}
    cut = {b for b, r in to_reply.items() if cut_off(by_id[r], notes.get(r, ""))}

    template = (Path(__file__).parent / "label_page.html").read_text(encoding="utf-8")
    for name, sheet in zip("AB", sheets):
        items = page_items(sheet, prompts, rules, cut, summaries, ASSIGNED[name])
        data = json.dumps(items, ensure_ascii=False).replace("<", "\\u003c")
        version = hashlib.sha256(data.encode()).hexdigest()[:12]
        page = template.replace("__SHEET__", name).replace("__VERSION__", version).replace("__ITEMS__", data)
        path = args.out_dir / f"label_{name}.html"
        path.write_text(page, encoding="utf-8")
        print(f"Wrote {path} ({len(items)} replies)")
    write_csv(args.out_dir / "blind_key.csv", key)
    print("Wrote the private blind_key.csv. Do not open it while labelling.")


if __name__ == "__main__":
    main()
