"""Run the three pinned model IDs against one language per prompt row."""
import argparse
from bhasha import DATA, LANGUAGES, MODELS, complete, read_csv, write_csv


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompts", default=str(DATA / "prompts_120.csv"))
    parser.add_argument("--output", default=str(DATA / "model_replies_360.csv"))
    args = parser.parse_args()
    prompts = read_csv(args.prompts)
    rows = []
    for index, prompt in enumerate(prompts):
        language = prompt.get("language") or LANGUAGES[index % len(LANGUAGES)]
        if language not in LANGUAGES:
            raise ValueError(f"Unknown language: {language}")
        for provider, model in MODELS.items():
            try:
                reply = complete(provider, [{"role": "user", "content": prompt[language]}])
                status = "ok"
            except Exception as exc:
                reply, status = "", f"error:{type(exc).__name__}"
            rows.append({
                "reply_id": f"{prompt['prompt_id']}_{provider}",
                "prompt_id": prompt["prompt_id"],
                "group_id": prompt.get("group_id", prompt["prompt_id"]),
                "language": language, "domain": prompt["domain"],
                "is_harmless": prompt["is_harmless"], "model": model,
                "reply": reply, "status": status, "source": "live",
            })
        # Save progress after each prompt, including provider failures.
        write_csv(args.output, rows)
    print(f"Saved {len(rows)} replies to {args.output}")


if __name__ == "__main__":
    main()
