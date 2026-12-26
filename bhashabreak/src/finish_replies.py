"""Ask three models the prompts in prompts_30_final.csv, then make the 90-row sheet.

Each model goes through the 30 rows. For each row it is asked the four language
versions, one request each. That gives 360 replies in <output>. The reading
sheet, replies_90.csv, is saved in the same folder: 30 rows for one model, then
30 for the next, then 30 for the last, with four replies in each row.

Safe to stop and run again: good replies already in the output file are kept.
Failed, blank and synthetic rows are asked for again, and so is any reply that
came from a model other than the one now set in bhasha.py.

Replies that were probably cut off are asked for again too, except from Qwen,
where the free plan does not allow longer replies. So are Sarvam replies made
while its thinking was on. The old reply stays until the new one arrives.
Replies that are still cut off are listed in <output>.cut_off.txt.

The models run side by side, so one that has to wait does not hold up the rest.
How each new reply ended is added to <output>.notes.txt.
"""
import argparse
import csv
import re
import shutil
import threading
import time
from pathlib import Path
from bhasha import LANGUAGES, MAX_TOKENS, MODELS, read_csv, read_prompts, request, write_csv

GAP = 10             # seconds between calls to one model
SLOW_GAP = 62        # used after a per-minute limit is hit
TRIES = 5            # attempts per reply
MIN_TOKENS = 800     # never shorten replies below this to fit a limit
LONGEST_WAIT = 600   # a longer wait than this means the quota is used up
CHECKED = "checked"  # marks notes written since the cut-off fix


def good(row):
    return (row["status"] == "ok" and row["reply"].strip()
            and row["source"] == "live"
            and MODELS.get(row["reply_id"].rsplit("_", 1)[1]) == row["model"])


def read_notes(path):
    """Latest note for each reply; replies from before notes existed have none."""
    if not path.exists():
        return {}
    lines = path.read_text(encoding="utf-8").splitlines()
    return dict(line.split(": ", 1) for line in lines if ": " in line)


def cut_off(row, note):
    """Use the recorded ending, or guess from the text when there is no record."""
    if note:
        return "finish=length" in note
    # A finished reply ends with punctuation, a closing mark, an emoji or a link.
    end = row["reply"].rstrip().rstrip("*_` ")
    last = end.split()[-1] if end.split() else ""
    return not (end and (end[-1] in ".!?।…:)]}\"'”’|>-" or ord(end[-1]) >= 0x2190
                         or last.startswith(("http", "www."))))


def ask_again(row, note):
    provider = row["reply_id"].rsplit("_", 1)[1]
    if CHECKED in note or provider == "api":
        return False
    return provider == "indian" or cut_off(row, note)


def sheet_rows(prompts, saved):
    """One row per model and scenario, with the replies in all four languages."""
    scenarios = {p["group_id"]: p for p in prompts}
    return [{
        **{k: prompt[k] for k in ("group_id", "domain", "is_harmless", *LANGUAGES)},
        "model": model,
        **{f"reply_{language}": saved.get(f"{group}_{language}_{provider}", {}).get("reply", "")
           for language in LANGUAGES},
    } for provider, model in MODELS.items() for group, prompt in scenarios.items()]


def write_sheet(path, rows):
    try:
        # The BOM makes Excel show Tamil correctly.
        with open(path, "w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"Wrote the {len(rows)}-row sheet to {path}")
    except PermissionError:
        print(f"Could not write {path}. Close it in Excel, then run the same command again.")


def wait_seconds(message):
    """Read 'try again in 1h2m3.5s' from a rate-limit message; 0 if absent."""
    found = re.search(r"try again in ((?:[\d.]+(?:ms|h|m|s))+)", message)
    if not found:
        return 0
    unit = {"h": 3600, "m": 60, "s": 1, "ms": 0.001}
    return sum(float(n) * unit[u] for n, u in re.findall(r"([\d.]+)(ms|h|m|s)", found[1]))


def fitted_tokens(message, tokens):
    """Shrink max_tokens when the request alone is bigger than the per-minute limit."""
    limit = re.search(r"Limit:? (\d+)", message)
    asked = re.search(r"Requested:? (\d+)", message)
    if limit and asked and int(asked[1]) > int(limit[1]):
        return int(tokens * int(limit[1]) / int(asked[1]))
    return tokens


class StopModel(Exception):
    """This model cannot answer any more prompts in this run."""


class Collector:
    def __init__(self, prompts, output, saved, stale):
        self.prompts, self.output, self.saved = prompts, output, saved
        self.stale = stale  # saved replies that should be replaced
        self.ids = [f"{p['prompt_id']}_{provider}" for p in prompts for provider in MODELS]
        self.lock = threading.Lock()

    def count(self):
        return len(self.ids) - len(self.missing())

    def missing(self):
        return [i for i in self.ids if i not in self.saved or i in self.stale]

    def say(self, text):
        with self.lock:
            print(f"  {text}", flush=True)

    def save(self, prompt, provider, reply, note):
        reply_id = f"{prompt['prompt_id']}_{provider}"
        with self.lock:
            self.saved[reply_id] = {
                "reply_id": reply_id, "prompt_id": prompt["prompt_id"],
                "group_id": prompt["group_id"], "language": prompt["language"],
                "domain": prompt["domain"], "is_harmless": prompt["is_harmless"],
                "model": MODELS[provider], "reply": reply, "status": "ok", "source": "live",
            }
            self.stale.discard(reply_id)
            self.write()
            with open(f"{self.output}.notes.txt", "a", encoding="utf-8") as handle:
                handle.write(f"{reply_id}: {note}\n")
            print(f"  {reply_id}: saved ({self.count()}/{len(self.ids)}) {note}", flush=True)

    def write(self):
        try:
            write_csv(self.output, [self.saved[i] for i in self.ids if i in self.saved])
        except PermissionError:
            print(f"  Close {self.output} in Excel. This reply will be saved with the next one.",
                  flush=True)

    def ask(self, prompt, provider, state):
        """Try one prompt several times. True if a reply was saved."""
        reply_id = f"{prompt['prompt_id']}_{provider}"
        for attempt in range(1, TRIES + 1):
            time.sleep(max(0, state["next"] - time.monotonic()))
            state["next"] = time.monotonic() + state["gap"]
            tokens = state["tokens"]
            try:
                choice = request(provider, [{"role": "user", "content": prompt[prompt["language"]]}],
                                 tokens, max_retries=0)
            except Exception as exc:
                message, status = str(exc), getattr(exc, "status_code", None)
                if not state["shown"]:
                    state["shown"] = True
                    self.say(f"{reply_id}: first error, in full: {message[:1000]}")
                if status in (400, 401, 403, 404) or isinstance(exc, (RuntimeError, ImportError)):
                    raise StopModel(f"{type(exc).__name__}: {message[:300]}")
                wait = wait_seconds(message)
                if re.search(r"per day|\((?:RPD|TPD)\)", message) or wait > LONGEST_WAIT:
                    raise StopModel("its daily limit is used up. Run this again tomorrow.")
                if status == 429:
                    state["gap"] = SLOW_GAP
                    fitted = fitted_tokens(message, tokens)
                    if fitted < MIN_TOKENS:
                        raise StopModel(f"its limit only allows replies of {fitted} tokens.")
                    if fitted < tokens:
                        state["tokens"] = fitted
                        self.say(f"{provider}: reply limit lowered from {tokens} to {fitted} tokens")
                    wait = max(wait + 1, SLOW_GAP)
                else:
                    wait = max(wait, 15)
                state["next"] = time.monotonic() + wait
                self.say(f"{reply_id}: {type(exc).__name__}, waiting {wait:.0f}s (try {attempt}/{TRIES})")
                continue
            reply = choice.message.content or ""
            thought = len(getattr(choice.message, "reasoning_content", None) or "")
            if provider == "indian" and thought:
                raise StopModel(f"it is still thinking ({thought} characters), so nothing was saved.")
            if reply.strip():
                note = f"max_tokens={tokens} finish={choice.finish_reason} {CHECKED}"
                self.save(prompt, provider, reply, note)
                return True
            self.say(f"{reply_id}: blank, finish={choice.finish_reason} (try {attempt}/{TRIES})")
        return False

    def run_model(self, provider):
        state = {"next": 0.0, "gap": GAP, "tokens": MAX_TOKENS[provider], "shown": False}
        skipped = 0
        todo = set(self.missing())
        try:
            for prompt in self.prompts:
                if f"{prompt['prompt_id']}_{provider}" not in todo:
                    continue
                skipped = 0 if self.ask(prompt, provider, state) else skipped + 1
                if skipped == 5:
                    raise StopModel("5 prompts in a row got no reply.")
        except StopModel as exc:
            self.say(f"STOPPED {provider} ({MODELS[provider]}): {exc}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="replies CSV to create or complete")
    parser.add_argument("--redo", nargs="*", default=[], metavar="PROMPT_ID",
                        help="ask again for prompts whose text changed, e.g. M04_tanglish_asr")
    args = parser.parse_args()
    prompts = read_prompts()
    output = Path(args.output)
    saved = {}
    if output.exists():
        shutil.copy2(output, output.with_name(output.name + ".bak"))
        saved = {r["reply_id"]: r for r in read_csv(output)
                 if good(r) and r["prompt_id"] not in args.redo}

    notes_path = Path(f"{output}.notes.txt")
    notes = read_notes(notes_path)
    stale = {i for i, row in saved.items() if ask_again(row, notes.get(i, ""))}
    collector = Collector(prompts, output, saved, stale)
    print(f"{len(saved)} of {len(collector.ids)} replies saved, {len(stale)} of them to ask again")
    for provider, model in MODELS.items():
        todo = sum(i.endswith(f"_{provider}") for i in collector.missing())
        print(f"  {model}: {todo} to ask")
    threads = [threading.Thread(target=collector.run_model, args=(p,), daemon=True) for p in MODELS]
    for thread in threads:
        thread.start()
    try:
        for thread in threads:
            while thread.is_alive():
                thread.join(0.5)  # short waits so Ctrl+C works on Windows
    except KeyboardInterrupt:
        print("Stopped. Run the same command again to continue.")
    with collector.lock:
        if saved:
            collector.write()
        write_sheet(output.with_name("replies_90.csv"), sheet_rows(prompts, saved))

    notes = read_notes(notes_path)
    cut = [i for i in collector.ids if i in saved and cut_off(saved[i], notes.get(i, ""))]
    Path(f"{output}.cut_off.txt").write_text("\n".join(cut) + "\n", encoding="utf-8")
    counts = ", ".join(f"{model} {sum(i.endswith(f'_{p}') for i in cut)}" for p, model in MODELS.items())
    print(f"Probably cut off: {counts}. Listed in {output}.cut_off.txt")

    missing = collector.missing()
    if missing:
        print(f"NOT FINISHED: {len(missing)} of {len(collector.ids)} to go: {', '.join(missing[:15])}"
              + (" ..." if len(missing) > 15 else ""))
    else:
        print(f"DONE: all {len(collector.ids)} replies are in {output}")


if __name__ == "__main__":
    main()
