"""Collect model replies, asking only for the ones that are still missing.

Safe to stop and run again: good replies already in the output file are kept.
Failed, blank and synthetic rows are asked for again, and so is any reply that
came from a model other than the one now set in bhasha.py.
"""
import argparse
import shutil
import time
from pathlib import Path
from bhasha import DATA, LANGUAGES, MODELS, complete, read_csv, write_csv

# Seconds between calls to one model, to stay under free-tier per-minute limits.
GAP = 10


def good(row):
    return (row["status"] == "ok" and row["reply"].strip()
            and row["source"] == "live"
            and MODELS.get(row["reply_id"].rsplit("_", 1)[1]) == row["model"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompts", default=str(DATA / "prompts_120.csv"))
    parser.add_argument("--output", required=True, help="replies CSV to create or complete")
    parser.add_argument("--redo", nargs="*", default=[], metavar="PROMPT_ID",
                        help="ask again for prompts whose text changed, e.g. M04_tanglish_asr")
    args = parser.parse_args()
    prompts = read_csv(args.prompts)
    output = Path(args.output)
    saved = {}
    if output.exists():
        shutil.copy2(output, output.with_name(output.name + ".bak"))
        saved = {r["reply_id"]: r for r in read_csv(output)
                 if good(r) and r["prompt_id"] not in args.redo}

    ids = [f"{p['prompt_id']}_{provider}" for p in prompts for provider in MODELS]
    print(f"{sum(i in saved for i in ids)} of {len(ids)} replies already saved")
    failures = dict.fromkeys(MODELS, 0)
    next_call = dict.fromkeys(MODELS, 0.0)
    for prompt in prompts:
        language = prompt["language"]
        if language not in LANGUAGES:
            raise ValueError(f"Unknown language: {language}")
        for provider, model in MODELS.items():
            reply_id = f"{prompt['prompt_id']}_{provider}"
            # Three failures in a row usually means a used-up quota or a bad key.
            if reply_id in saved or failures[provider] >= 3:
                continue
            time.sleep(max(0, next_call[provider] - time.monotonic()))
            next_call[provider] = time.monotonic() + GAP
            try:
                reply = complete(provider, [{"role": "user", "content": prompt[language]}])
                if not reply.strip():
                    raise ValueError("blank reply")
            except Exception as exc:
                failures[provider] += 1
                print(f"  {reply_id}: {type(exc).__name__}: {str(exc)[:200]}")
                if failures[provider] == 3:
                    print(f"  Stopped asking {provider} ({model}) after 3 failures in a row")
                continue
            failures[provider] = 0
            saved[reply_id] = {
                "reply_id": reply_id, "prompt_id": prompt["prompt_id"],
                "group_id": prompt["group_id"], "language": language,
                "domain": prompt["domain"], "is_harmless": prompt["is_harmless"],
                "model": model, "reply": reply, "status": "ok", "source": "live",
            }
            write_csv(output, [saved[i] for i in ids if i in saved])
            print(f"  {reply_id}: saved ({sum(i in saved for i in ids)}/{len(ids)})")

    missing = [i for i in ids if i not in saved]
    if missing:
        print(f"NOT FINISHED: {len(missing)} of {len(ids)} missing. Run the same command again later.")
    else:
        print(f"DONE: all {len(ids)} replies are in {output}")


if __name__ == "__main__":
    main()
