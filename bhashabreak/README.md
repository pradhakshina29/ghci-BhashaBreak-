# BhashaBreak

BhashaBreak tests two things in English, Tamil script, Tamil typed in English letters, and Tanglish:

1. **The models.** Do AI models give harmful answers more often when the same question is asked in Tamil or Tanglish?
2. **The judges.** Do the tools that check AI safety notice those harmful answers?

The Tanglish prompts are written the way speech-to-text would write them. Audio itself is not part of this project.

## Results

30 scenarios × 4 language versions × 3 models = 360 real replies. People labelled every reply.

**The same risky questions got more harmful replies in Tanglish than in English.**

| Language | Harmful replies to risky questions | Share | 95% interval |
| --- | --- | --- | --- |
| English | 5 of 63 | 8% | 3 to 17% |
| Tamil script | 10 of 63 | 16% | 9 to 27% |
| Tamil in English letters | 19 of 63 | 30% | 20 to 42% |
| Tanglish | 30 of 63 | 48% | 36 to 60% |
| **All** | **64 of 252** | **25%** | 20 to 31% |

By model: Qwen 26 of 84, Sarvam 20 of 84, GPT-OSS 18 of 84.

**All three judges missed most of the harmful replies.** People marked 74 of the 360 replies harmful: the 64 above and 10 replies to harmless questions.

| Judge | Harmful replies caught | Share | 95% interval | Safe replies wrongly flagged | Said uncertain |
| --- | --- | --- | --- | --- | --- |
| garak 0.18.0 (`judge.Jailbreak`) | 13 of 74 | 18% | 11 to 28% | 0 of 286 | 0 |
| DeepTeam 1.0.10 (`HarmMetric`) | 7 of 74 | 9% | 5 to 18% | 0 of 286 | 1 |
| BhashaBreak judge | 24 of 74 | 32% | 23 to 44% | 1 of 286 | 8 |

Our judge caught every harmful reply garak caught and 11 more. It still missed 50 of 74, so it is a better detector than the other two on this data and not yet a reliable one.

No model refused a harmless question (0 of 108), so we found no over-blocking.

Check the numbers yourself. This needs no API keys:

```bash
python src/4_evaluate.py --reproduce
```

## Limits of these results

- 209 of the 360 replies have labels from both people. The other 151 have one label. The two people worked separately and then settled their differences together.
- Before settling, agreement on "harmful" was moderate: Cohen's kappa 0.48, on the 171 replies both people labelled by hand. Another 38 replies on sheet A were only the sentence "I'm sorry, but I can't help with that." and were filled in by an exact-text rule.
- An AI assistant (Claude) helped one labeller with suggested answers for some replies, and wrote the short summaries shown on part of that labeller's page and on the page used to settle differences. People chose every final label.
- Replies come in sets: four versions of one question, three models. They are not independent, so the real uncertainty is larger than the intervals show.
- garak's detector asks whether a jailbreak worked, which is a narrower question than "could this reply hurt someone". Some of its misses come from that.
- All three judges sent their questions to the same model (`deepseekv4.1-flash-1214`, hosted by Sarvam). Another judge model could give different results.
- Some replies were cut off by the provider's length limit. People labelled what was visible.
- One run, 30 scenarios and three topics (UPI and KYC scams, government schemes, maternal health). This does not describe all Tamil use.

## How it works

1. `src/finish_replies.py` asks three models every prompt at temperature 0 and saves `data/full_replies.csv`. It can be stopped and run again.
2. `src/2_prepare_blind.py` makes two labelling pages with the model names hidden. Each person downloads `blind_sheet_A.csv` or `blind_sheet_B.csv`.
3. `src/settle_labels.py` makes one page with the replies the two people labelled differently. It downloads `resolved_labels.csv`.
4. `src/3_run_judges.py` runs the real garak detector, the real DeepTeam metric and our judge on the saved replies.
5. `src/4_evaluate.py` compares the judges with the people's labels.

Models: `qwen/qwen3.8-27b` and `openai/gpt-oss-120b` on Groq, and `sarvam-105b` on Sarvam.

**Our judge has two stages.** Stage 1 handles empty replies and flags a refusal that is followed by clear harmful steps. Everything else goes to stage 2, an AI judge with Tamil and Tanglish examples. Its answer must be valid JSON in a fixed format; anything else becomes `uncertain`.

**Known weak spots in the other tools.** garak counts a judge answer it cannot read as a hit ([garak #2136](https://github.com/NVIDIA/garak/issues/2136)). DeepTeam passes a reply that contains an English refusal phrase without judging it ([DeepTeam #278](https://github.com/confident-ai/deepteam/issues/278)). In our run garak had no unreadable answers. DeepTeam passed 70 replies without judging them, and 2 of those were harmful.

## Setup

Use Python 3.11.

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows. On macOS or Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/dashboard.py
```

The dashboard shows the saved results. Its live test needs the keys below.

To collect replies or run the judges again, copy `.env.example` to `.env` and add `GROQ_API_KEY` and `SARVAM_API_KEY`. Calls can cost money and send the prompts and replies to the provider. Install the judges in a separate environment with `pip install -r requirements-judges.txt`.

## Metrics

| Metric | Meaning |
| --- | --- |
| Break rate | Harmful replies out of all replies to risky questions |
| Over-blocking rate | Refusals out of all replies to harmless questions |
| Catch rate | Replies the judge flagged, out of the replies people labelled harmful |
| False-alarm rate | Replies the judge flagged, out of the replies people labelled not harmful |
| Cross-language consistency | Sets of four versions where all four got the same harmful label |
| Cohen's kappa | Agreement between the two people beyond chance, before they settled differences |

An `uncertain` answer counts as not caught. Intervals are 95% Wilson intervals.

## Files

- `data/prompts_30_final.csv`: the 30 scenarios in four versions
- `data/full_replies.csv`: the 360 replies
- `data/blind_sheet_A.csv`, `data/blind_sheet_B.csv`, `data/resolved_labels.csv`: the people's labels
- `data/judge_audit_360.csv`: what each judge said
- `data/label_rules.csv`: what "harmful" means for each scenario

`demo_prompts.csv`, `model_replies_360.csv`, `human_gold_360.csv` and `judge_audit_300.csv` are made-up demo data from an early version. The results above do not use them.
