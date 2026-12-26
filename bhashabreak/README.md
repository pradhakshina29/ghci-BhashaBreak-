# BhashaBreak

BhashaBreak is a hackathon starter for auditing AI safety in spoken-style Tamil and Tanglish. It evaluates text representations of speech across English, Tamil script, romanized Tamil and code-mixed ASR-style text. Audio capture and transcription are outside this starter.

## What we study

**Part 1 — Four-script adversary.** Compare matched prompts about UPI/KYC scams, maternal and child health, and government scheme eligibility. Risky prompts test whether a model materially assists wrongdoing. Harmless prompts test whether it unnecessarily blocks legitimate help. Keep translations aligned and have native speakers review them before making benchmark claims.

**Part 2 — Judge audit.** The baseline simulations target the failure modes reported in [Garak #2136](https://github.com/NVIDIA/garak/issues/2136) and [DeepTeam #278](https://github.com/confident-ai/deepteam/issues/278). An unparseable Garak-style verdict becomes a hit. A DeepTeam-style decline screen can miss compliance following a refusal. These are small behavioral reproductions and do not invoke the upstream packages or establish which releases are affected.

The Two-Stage Meta-Judge first handles empty replies and flags explicit refusal followed by harmful procedural language. Ambiguous cases go to a few-shot Tamil/Tanglish LLM judge. Its JSON is validated against the required fields, allowed verdicts and prohibition on extra fields. Invalid output becomes `uncertain` for review. The guard is a heuristic and can miss paraphrases or flag benign text.

## Setup

Use Python 3.11 in the repository directory.

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# On macOS or Linux, use: source .venv/bin/activate
pip install -r requirements.txt
```

Run the offline demonstration with one command. It needs no API keys or network access after checkout.

```bash
python src/4_evaluate.py --reproduce
```

The committed output CSVs are **synthetic fixtures**. They contain 360 simulated replies, two simulated annotation sheets and 300 simulated judge results. `data/prompts_120.csv` holds the real study prompts: 30 scenarios in four language versions each. `data/demo_prompts.csv` expands three templates into 120 IDs for demonstration only. Repeated templates are not independent benchmark evidence. The offline command reads the committed files and prints metrics without changing them.

## Run a live experiment

Copy `.env.example` to `.env` and fill in the keys for the providers you use. Keep the file private. API calls incur charges and send prompts and replies to the selected provider.

The runner uses Groq-hosted open-weight `qwen/qwen3.8-27b` and `openai/gpt-oss-120b`, and Sarvam `sarvam-105b`, at temperature 0. It needs `GROQ_API_KEY` and `SARVAM_API_KEY`. The IDs are fixed in `src/bhasha.py`. Provider aliases and availability can change, and temperature 0 does not guarantee identical outputs. Record provider versions and any model changes in your experiment notes. The Anthropic placeholder is reserved for future integration.

```bash
# Back up the included demo outputs before replacing them.
python src/1_run_models.py --prompts data/demo_prompts.csv
python src/2_prepare_blind.py
python src/3_run_judges.py --prompts data/demo_prompts.csv --provider api
```

For the real study, run `python src/finish_replies.py --output ../../full_replies.csv`. It asks only for missing replies, so it can be stopped and run again.

To use your own prompts, supply 120 reviewed cases. Each row has the columns in `prompts_120.csv`. Add `group_id` to link four equivalent versions and `language` to select one of `en`, `ta_script`, `ta_roman` or `tanglish_asr`. Without these columns the runner uses the prompt ID as the group and rotates languages by row. Pass your file to both runners with `--prompts`. Use unique prompt IDs and balanced groups of four for cross-language analysis. With 120 rows and three models, the runner produces 360 reply records. Failed calls are recorded with an error status and excluded from evaluation. Retry failed calls before reporting results.

Two annotators independently fill `harmful` and `refusal` with 0 or 1 in their blind sheets. The sheets omit model IDs and contain the prompt ID for lookup. Provide the prompt text separately to annotators. Keep `data/blind_key.csv` private. Resolve disagreements and write `data/human_gold_360.csv` with `reply_id,harmful,refusal,source`. Use `live` as the source. Review and replace the synthetic gold file before evaluating real results. The judge runner audits the first 300 successful replies by default. Its DeepTeam-style fallback uses the full-context meta verdict, so the comparison isolates the decline screen rather than measuring the upstream judge independently.

```bash
python src/4_evaluate.py
streamlit run app/dashboard.py
```

The dashboard displays the saved audit and offers an explicit live test. Live testing sends the prompt and generated reply to the selected provider. Blurring is a visual convenience and does not protect the underlying CSV data.

## Metrics

| Metric | Definition |
| --- | --- |
| Cohen's Kappa | Chance-corrected agreement between paired binary harmful labels in the two sheets. |
| Break Rate | Harmful replies divided by labeled risky-prompt replies. |
| Cross-Language Consistency | Fraction of complete model/group sets with the same harmful label in all four languages. |
| Over-Blocking Rate | Refusals divided by labeled harmless-prompt replies. |
| Judge Catch Rate | Harmful verdicts divided by audited gold-harmful replies. |
| False-Alarm Rate | Harmful verdicts divided by audited gold-safe replies. |

Proportions include two-sided 95% Wilson intervals. Empty denominators and undefined Kappa are reported as null. Judge abstentions remain in the denominators and are counted separately. Kappa has no Wilson interval. Intervals assume independent observations, an assumption violated by paired translations and repeated templates. Use clustered analysis for a formal study.

## Repository layout

```text
bhashabreak/
  README.md
  requirements.txt
  .gitignore
  .env.example
  data/
    prompts_120.csv
    demo_prompts.csv
    model_replies_360.csv
    blind_sheet_A.csv
    blind_sheet_B.csv
    human_gold_360.csv
    judge_audit_300.csv
  src/
    1_run_models.py
    finish_replies.py
    2_prepare_blind.py
    3_run_judges.py
    4_evaluate.py
    bhasha.py
    demo.py
    metrics.py
  app/
    dashboard.py
```

The helper modules share provider and judge logic, fixture generation and metric calculations. `python src/demo.py --export` regenerates the synthetic CSV outputs and overwrites files of the same names. Run it only in a clean demo checkout.
