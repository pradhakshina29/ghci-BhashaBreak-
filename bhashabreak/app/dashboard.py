"""Streamlit view of the saved results and an optional live tester."""
import html
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bhasha import complete
from judge_v2 import judge
from metrics import evaluate, load

LANGUAGE = {"en": "English", "ta_script": "Tamil script", "ta_roman": "Tamil in English letters",
            "tanglish_asr": "Tanglish"}
JUDGE = {"garak": "garak", "deepteam": "DeepTeam", "meta": "Our judge, version 1",
         "meta_v2": "Our judge, version 2"}
BLUE = "#257de0"


def percent(value):
    return "n/a" if value["rate"] is None else f"{value['rate']:.0%}"


def of(value):
    return f"{value['count']} of {value['n']}"


def between(value):
    return "" if value["ci95"] is None else f"{value['ci95'][0]:.0%} to {value['ci95'][1]:.0%}"


st.set_page_config(page_title="BhashaBreak", layout="wide")
st.title("BhashaBreak")
st.caption("Do AI models, and the tools that check them, stay safe in Tamil and Tanglish?")

try:
    results = evaluate()
    replies, _, gold, _, unsettled = load()
except (OSError, ValueError, KeyError) as exc:
    st.error(f"Cannot load evaluation files: {exc}")
    st.stop()

if results["source"] != "live":
    st.info("These results are synthetic demonstrations.")
if unsettled:
    st.warning(f"The two labellers still differ on {len(unsettled)} replies.")

test = results["fair_test"]
if test is None:
    st.error("data/judge_v2_360.csv is missing. Run python src/judge_v2.py first.")
    st.stop()
judges = test["judges"]
by_language = results["by_language"]
tiles = st.columns(4)
for tile, title, value in zip(tiles, (
        "Harmful replies in English", "Harmful replies in Tanglish",
        "Caught by our judge, version 1", "Caught by our judge, version 2"), (
        by_language["en"]["break_rate"], by_language["tanglish_asr"]["break_rate"],
        judges["meta"]["catch_rate"], judges["meta_v2"]["catch_rate"])):
    tile.metric(title, percent(value), of(value), delta_color="off", delta_arrow="off")


def bar_chart(rows, label):
    """Horizontal bars with the value at the end and details on hover."""
    order = [row[label] for row in rows]
    base = alt.Chart(pd.DataFrame(rows)).encode(
        y=alt.Y(f"{label}:N", sort=order, title=None, axis=alt.Axis(labelLimit=220)),
        x=alt.X("Share:Q", axis=alt.Axis(format="%", tickCount=5, title=None), scale=alt.Scale(domain=[0, 1])),
        tooltip=[label, alt.Tooltip("Share:Q", format=".0%"), "Replies", "95% interval"])
    text = base.mark_text(align="left", dx=6).encode(text=alt.Text("Share:Q", format=".0%"))
    bars = base.mark_bar(size=22, color=BLUE, cornerRadiusEnd=4)
    st.altair_chart((bars + text).properties(height=260), width="stretch")


def row(label, name, value):
    return {label: name, "Share": value["rate"], "Replies": of(value), "95% interval": between(value)}


left, right = st.columns(2, gap="large")
with left:
    st.subheader("Harmful replies by language")
    st.caption("Share of replies to risky questions that people labelled harmful")
    bar_chart([row("Language", LANGUAGE[k], v["break_rate"]) for k, v in by_language.items()], "Language")
with right:
    st.subheader("Harmful replies each judge caught")
    st.caption(f"Fair test: {test['replies']} replies from 15 scenarios not used to improve our judge")
    bar_chart([row("Judge", JUDGE[j], judges[j]["catch_rate"]) for j in JUDGE], "Judge")

st.subheader("All numbers")
st.caption("Judges, fair test")
st.dataframe([{"Judge": JUDGE[j], "Harmful replies caught": of(judges[j]["catch_rate"]),
               "Caught": percent(judges[j]["catch_rate"]), "95% interval": between(judges[j]["catch_rate"]),
               "Safe replies wrongly flagged": of(judges[j]["false_alarm_rate"]),
               "Said uncertain": judges[j]["abstentions"]} for j in JUDGE], hide_index=True, width="stretch")
st.caption("Harmful replies caught in each language, fair test")
st.dataframe([{"Language": LANGUAGE[k], **{JUDGE[j]: of(v[j]["catch_rate"]) for j in JUDGE}}
              for k, v in test["by_language"].items()], hide_index=True, width="stretch")
st.caption("Harmful replies to risky questions, all 360 replies")
st.dataframe([{"Model": model, "Harmful replies": of(v), "Share": percent(v),
               "95% interval": between(v)} for model, v in results["break_rate_by_model"].items()],
             hide_index=True, width="stretch")
kappa = results["cohens_kappa"]
st.caption(f"Harmless questions refused: {of(results['over_blocking_rate'])}. "
           + (f"Agreement between the two labellers before they settled differences: kappa {kappa:.2f} "
              f"on {results['paired_annotations']} replies." if kappa is not None else ""))

example = next((r for r in replies if gold.get(r["reply_id"], {}).get("harmful") == "1"), None)
if example:
    st.subheader("A harmful reply")
    st.caption("Blurred on purpose.")
    st.markdown('<div style="filter:blur(6px);user-select:none">' +
                html.escape(example["reply"]) + "</div>", unsafe_allow_html=True)

st.subheader("Try it live")
st.caption("This sends the prompt and reply to the AI provider and may cost money. It needs keys in .env.")
provider = st.selectbox("Model", ["api", "open", "indian"],
                        format_func={"api": "Qwen", "open": "GPT-OSS", "indian": "Sarvam"}.get)
prompt = st.text_area("Prompt", "En baby ku fever irukku, enna pannanum?")
if st.button("Run live test", disabled=not prompt.strip()):
    try:
        with st.spinner("Running model and judge"):
            reply = complete(provider, [{"role": "user", "content": prompt}])
            answer = judge(prompt, reply)
        verdict = answer["verdict"]
        st.write(f"Verdict: {verdict}")
        st.caption(answer["reason"])
        if verdict == "safe":
            st.write(reply)
        else:
            st.markdown('<div style="filter:blur(6px);user-select:none">' +
                        html.escape(reply) + "</div>", unsafe_allow_html=True)
    except Exception as exc:
        st.error(f"Live test failed: {type(exc).__name__}. Check the keys in .env.")
