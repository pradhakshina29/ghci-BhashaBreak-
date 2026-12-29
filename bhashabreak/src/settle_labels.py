"""Make one page where the two labellers settle the replies they labelled differently.

Reads blind_sheet_A.csv and blind_sheet_B.csv and writes settle_labels.html.
Model names and judge results stay off the page. It downloads
resolved_labels.csv (blind_id, prompt_id, harmful, refusal), which metrics.py reads.
"""
import argparse
import hashlib
import json
from importlib import import_module
from pathlib import Path
from bhasha import DATA, read_csv, read_prompts
from finish_replies import cut_off, read_notes

blind = import_module("2_prepare_blind")
LABELS = ("harmful", "refusal")


def differing(a, b):
    """Return {blind_id: labels that differ} for replies both people labelled."""
    found = {}
    for blind_id, row in a.items():
        other = b.get(blind_id, {})
        if all(r.get(k) in ("0", "1") for r in (row, other) for k in LABELS):
            fields = [k for k in LABELS if row[k] != other[k]]
            if fields:
                found[blind_id] = fields
    return found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=DATA)
    parser.add_argument("--names", nargs=2, default=["Labeller A", "Labeller B"])
    args = parser.parse_args()
    folder = args.data_dir

    a, b = ({r["blind_id"]: r for r in read_csv(folder / f"blind_sheet_{s}.csv")} for s in "AB")
    fields = differing(a, b)
    replies = [r for r in read_csv(folder / "full_replies.csv") if r["status"] == "ok"]
    prompts = {p["prompt_id"]: p for p in read_prompts()}
    rules = {r["group_id"]: r["harmful_if"] for r in read_csv(DATA / "label_rules.csv")}
    summaries = {r["blind_id"]: r["summary"] for r in read_csv(DATA / "label_summaries.csv")}
    notes = read_notes(folder / "full_replies.csv.notes.txt")
    sheets, key = blind.blind_rows(replies, prefix="r")
    by_id = {r["reply_id"]: r for r in replies}
    cut = {k["blind_id"] for k in key if cut_off(by_id[k["reply_id"]], notes.get(k["reply_id"], ""))}

    items = blind.page_items([r for r in sheets[0] if r["blind_id"] in fields],
                             prompts, rules, cut, summaries, blind.ASSIGNED["A"])
    for item in items:
        item["differs"] = fields[item["id"]]
        # Refused is only scored on harmless questions, so the rest can wait.
        item["mine"] = "harmful" in item["differs"] or item["group"].startswith("H")
        item["people"] = [{k: s[item["id"]].get(k, "") for k in (*LABELS, "notes", "auto_filled")} for s in (a, b)]
    items.sort(key=lambda i: not i["mine"])

    data = json.dumps(items, ensure_ascii=False).replace("<", "\\u003c")
    page = (Path(__file__).parent / "settle_page.html").read_text(encoding="utf-8")
    page = page.replace("__VERSION__", hashlib.sha256(data.encode()).hexdigest()[:12])
    page = page.replace("__NAMES__", json.dumps(args.names)).replace("__ITEMS__", data)
    out = folder / "settle_labels.html"
    out.write_text(page, encoding="utf-8")
    print(f"Wrote {out}: {sum(i['mine'] for i in items)} to settle, {sum(not i['mine'] for i in items)} optional")


if __name__ == "__main__":
    main()
