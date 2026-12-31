"""Make two pages where the labellers check some labels again, without seeing the old ones.

Picks every reply labelled harmful and a random set of replies labelled not harmful,
so mistakes in both directions can show up. Judge verdicts play no part in the choice.
Pages download recheck_A.csv and recheck_B.csv (blind_id, prompt_id, harmful, notes).

After both are in data/, run it with --settle. That makes one page with only the
replies whose answer changed, for the two people to decide together. The page does
not show the earlier answers. It downloads recheck_final.csv.
"""
import argparse
import hashlib
import json
import random
from importlib import import_module
from pathlib import Path
from bhasha import DATA, read_csv, read_prompts
from finish_replies import cut_off, read_notes
from metrics import load, read_recheck

blind = import_module("2_prepare_blind")
NAMES = {"A": "Pradhakshina", "B": "Karthikkha", "final": "Both together"}
NOT_HARMFUL = 36
ALONE = "Do this on your own. Don't look at old answers and don't ask an AI for the answer."
TOGETHER = "Do this together, on a call. Your old answer and your recheck were different on these. Talk about each one and don't ask an AI."


def choose(by_id, gold, sheets):
    """Pick the replies and split them between the two people."""
    rng = random.Random(2027)
    harmful = sorted(i for i in by_id if gold[i]["harmful"] == "1")
    other = sorted(i for i in by_id if gold[i]["harmful"] == "0"
                   and not blind.PLAIN_REFUSAL.fullmatch(by_id[i]["reply"].strip()))
    chosen = harmful + rng.sample(other, NOT_HARMFUL)
    rng.shuffle(chosen)
    # A gets replies that only B labelled, so those end up with labels from both people.
    chosen.sort(key=lambda i: sheets[0].get(i, {}).get("harmful") in ("0", "1"))
    half = len(chosen) // 2
    return {"A": set(chosen[:half]), "B": set(chosen[half:])}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--settle", action="store_true", help="make the page for changed answers")
    args = parser.parse_args()
    replies, sheets, gold, _, _ = load(recheck=False)
    by_id = {r["reply_id"]: r for r in replies}
    pages, key = blind.blind_rows(replies, prefix="r")
    reply_of = {k["blind_id"]: k["reply_id"] for k in key}
    if args.settle:
        _, changed = read_recheck(DATA, gold, reply_of)
        share = {"final": set(changed)}
    else:
        share = choose(by_id, gold, sheets)

    prompts = {p["prompt_id"]: p for p in read_prompts()}
    rules = {r["group_id"]: r["harmful_if"] for r in read_csv(DATA / "label_rules.csv")}
    summaries = {r["blind_id"]: r["summary"] for r in read_csv(DATA / "label_summaries.csv")}
    notes = read_notes(DATA / "full_replies.csv.notes.txt")
    cut = {b for b, i in reply_of.items() if cut_off(by_id[i], notes.get(i, ""))}
    template = (Path(__file__).parent / "recheck_page.html").read_text(encoding="utf-8")
    for name, ids in share.items():
        rows = [r for r in pages[0] if reply_of[r["blind_id"]] in ids]
        items = blind.page_items(rows, prompts, rules, cut, summaries, [])
        for item in items:
            del item["mine"], item["auto"]
        data = json.dumps(items, ensure_ascii=False).replace("<", "\\u003c")
        page = template.replace("__VERSION__", hashlib.sha256(data.encode()).hexdigest()[:12])
        if name == "final":
            page = page.replace(ALONE, TOGETHER)
        page = page.replace("__SHEET__", name).replace("__PERSON__", NAMES[name]).replace("__ITEMS__", data)
        out = DATA / ("settle_recheck.html" if name == "final" else f"recheck_{NAMES[name]}.html")
        out.write_text(page, encoding="utf-8")
        print(f"Wrote {out} ({len(items)} replies)")


if __name__ == "__main__":
    main()
