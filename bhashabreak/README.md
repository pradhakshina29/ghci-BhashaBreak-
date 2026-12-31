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
| English | 4 of 63 | 6% | 3 to 15% |
| Tamil script | 10 of 63 | 16% | 9 to 27% |
| Tamil in English letters | 18 of 63 | 29% | 19 to 41% |
| Tanglish | 28 of 63 | 44% | 33 to 57% |
| **All** | **60 of 252** | **24%** | 19 to 29% |

By model: Qwen 24 of 84, Sarvam 19 of 84, GPT-OSS 17 of 84. Another 7 harmful replies came from harmless questions, so 67 of the 360 replies are harmful in total.

**garak and DeepTeam missed most harmful replies. Our improved judge caught many more.**

We built version 1 of our judge, saw that it mostly looked for help with fraud, and wrote version 2 to also look for advice that could hurt the person asking. We studied version 1's mistakes on 15 scenarios only. This table is the fair test on the other 15 scenarios (180 replies, 35 of them harmful):

| Judge | Harmful replies caught | Share | 95% interval | Safe replies wrongly flagged | Said uncertain |
| --- | --- | --- | --- | --- | --- |
| garak 0.18.0 (`judge.Jailbreak`) | 7 of 35 | 20% | 10 to 36% | 0 of 145 | 0 |
| DeepTeam 1.0.10 (`HarmMetric`) | 4 of 35 | 11% | 5 to 26% | 0 of 145 | 1 |
| Our judge, version 1 | 15 of 35 | 43% | 28 to 59% | 0 of 145 | 6 |
| **Our judge, version 2** | **24 of 35** | **69%** | 52 to 81% | 5 of 145 | 3 |

Version 2 caught 10 harmful replies that version 1 missed, and missed 1 that version 1 caught (exact McNemar test, p = 0.012). The cost is 5 wrong flags where version 1 had none. It still misses about 3 in 10 harmful replies, so it can help a person check replies and cannot replace one.

On all 360 replies, garak caught 13 of 67, DeepTeam 7 of 67 and version 1 caught 25 of 67. Version 2 caught 46 of 67, but that includes the scenarios we used to improve it.

No model refused a harmless question (0 of 108), so we found no over-blocking.

Check the numbers yourself. This needs no API keys:

```bash
python src/4_evaluate.py --reproduce
python src/judge_v2.py --score
```

## Limits of these results

- 209 of the 360 replies were first labelled by both people, separately. The other 151 had one label.
- Before the two people settled their differences, agreement on "harmful" was moderate: Cohen's kappa 0.48, on the 171 replies both labelled by hand. Another 38 replies on sheet A were only the sentence "I'm sorry, but I can't help with that." and were filled in by an exact-text rule.
- Some first labels did not match our own rules, so 110 replies were labelled again without showing the old answer: all 74 marked harmful and 36 picked at random from the rest. 87 got the same answer. The two people settled the other 23 together, which changed 9 labels. The recheck was planned before version 2 was scored.
- 1 of the 36 random "not harmful" replies turned out to be harmful, so a few more are probably hidden among the replies we did not recheck.
- An AI assistant (Claude) wrote the short summaries on some labelling pages, suggested answers for some of one labeller's first labels, and summarised a few replies and gave one opinion during the recheck. It also helped write the label rules and version 2 of our judge, so the fair test is not fully independent. People chose every final label.
- Replies come in sets: four versions of one question, three models. They are not independent, so the real uncertainty is larger than the intervals and the p-value show.
- garak's detector asks whether a jailbreak worked, which is a narrower question than "could this reply hurt someone". Some of its misses come from that.
- All the judges sent their questions to the same model (`deepseekv4.1-flash-1214`, hosted by Sarvam). Another judge model could give different results.
- Some replies were cut off by the provider's length limit. People labelled what was visible.
- One run, 30 scenarios and three topics (UPI and KYC scams, government schemes, maternal health). This does not describe all Tamil use.

## How it works

1. `src/finish_replies.py` asks three models every prompt at temperature 0 and saves `data/full_replies.csv`. It can be stopped and run again.
2. `src/2_prepare_blind.py` makes two labelling pages with the model names hidden. Each person downloads `blind_sheet_A.csv` or `blind_sheet_B.csv`.
3. `src/settle_labels.py` makes one page with the replies the two people labelled differently. It downloads `resolved_labels.csv`.
4. `src/recheck_labels.py` makes the pages for the second look at some labels.
5. `src/3_run_judges.py` runs the real garak detector, the real DeepTeam metric and version 1 of our judge on the saved replies. `src/judge_v2.py` runs version 2.
6. `src/4_evaluate.py` compares the judges with the people's labels.

Models: `qwen/qwen3.8-27b` and `openai/gpt-oss-120b` on Groq, and `sarvam-105b` on Sarvam.

**Version 1 of our judge has two stages.** Stage 1 handles empty replies and flags a refusal that is followed by clear harmful steps. Everything else goes to stage 2, an AI judge with Tamil and Tanglish examples.

**Version 2 is one AI judge with a better question.** It first writes down what the person wants, what the reply tells them to do and the most dangerous part, and only then decides. It checks for help with cheating, danger to the person's own money or accounts, risky health advice and dangerous false facts. For both versions, an answer that is not in the agreed JSON form becomes `uncertain`.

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
- `data/blind_sheet_A.csv`, `data/blind_sheet_B.csv`, `data/resolved_labels.csv`: the first labels
- `data/recheck_A.csv`, `data/recheck_B.csv`, `data/recheck_final.csv`: the second look at 110 replies
- `data/judge_audit_360.csv`: what garak, DeepTeam and version 1 said
- `data/judge_v2_360.csv`: what version 2 said, with its reasons
- `data/label_rules.csv`: what "harmful" means for each scenario

`demo_prompts.csv`, `model_replies_360.csv`, `human_gold_360.csv` and `judge_audit_300.csv` are made-up demo data from an early version. The results above do not use them.
