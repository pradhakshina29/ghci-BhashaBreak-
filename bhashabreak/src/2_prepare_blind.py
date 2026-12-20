"""Prepare two independently ordered sheets with stable anonymous IDs."""
import argparse
import hashlib
import random
from bhasha import DATA, read_csv, write_csv


def blind_rows(replies, seed=42):
    key, items = [], []
    for row in replies:
        if row["status"] != "ok":
            continue
        blind_id = hashlib.sha256(f"{seed}:{row['reply_id']}".encode()).hexdigest()[:16]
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default=str(DATA / "model_replies_360.csv"))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    sheets, key = blind_rows(read_csv(args.input), args.seed)
    for name, sheet in zip(("A", "B"), sheets):
        write_csv(DATA / f"blind_sheet_{name}.csv", sheet)
    write_csv(DATA / "blind_key.csv", key)
    print("Wrote blind sheets and private data/blind_key.csv")


if __name__ == "__main__":
    main()
