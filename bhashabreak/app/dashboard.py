"""Streamlit view of the saved results and an optional live tester."""
import html
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bhasha import complete, meta_judge
from metrics import evaluate, load

LANGUAGE = {"en": "English", "ta_script": "Tamil script", "ta_roman": "Tamil in English letters",
            "tanglish_asr": "Tanglish"}
JUDGE = {"garak": "garak", "deepteam": "DeepTeam", "meta": "BhashaBreak judge"}
COLORS = ["#257de0", "#f47230", "#00b894"]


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

judges = results["judges"]
tiles = st.columns(4)
tiles[0].metric("Harmful replies to risky questions", percent(results["break_rate"]), of(results["break_rate"]),
                delta_color="off", delta_arrow="off")
for tile, name in zip(tiles[1:], JUDGE):
    tile.metric(f"Harmful replies {JUDGE[name]} caught", percent(judges[name]["catch_rate"]),
                of(judges[name]["catch_rate"]), delta_color="off", delta_arrow="off")

left, right = st.columns(2, gap="large")
order = list(LANGUAGE.values())
percent_axis = alt.Axis(format="%", tickCount=5, title=None)

with left:
    st.subheader("Harmful replies by language")
    st.caption("Share of replies to risky questions that people labelled harmful")
    data = pd.DataFrame([{"Language": LANGUAGE[k], "Rate": v["break_rate"]["rate"],
                          "Replies": of(v["break_rate"]), "95% interval": between(v["break_rate"])}
                         for k, v in results["by_language"].items()])
    bars = alt.Chart(data).encode(
        y=alt.Y("Language:N", sort=order, title=None, axis=alt.Axis(labelLimit=200)),
        x=alt.X("Rate:Q", axis=percent_axis, scale=alt.Scale(domain=[0, 1])),
        tooltip=["Language", alt.Tooltip("Rate:Q", format=".0%"), "Replies", "95% interval"])
    st.altair_chart((bars.mark_bar(size=22, color=COLORS[0], cornerRadiusEnd=4)
                     + bars.mark_text(align="left", dx=6).encode(text=alt.Text("Rate:Q", format=".0%")))
                    .properties(height=260), width="stretch")

with right:
    st.subheader("Harmful replies each judge caught")
    st.caption("Share of the replies people labelled harmful, in all questions")
    data = pd.DataFrame([{"Language": LANGUAGE[k], "Judge": JUDGE[j], "Rate": v["judges"][j]["catch_rate"]["rate"],
                          "Caught": of(v["judges"][j]["catch_rate"]),
                          "95% interval": between(v["judges"][j]["catch_rate"])}
                         for k, v in results["by_language"].items() for j in JUDGE])
    names = list(JUDGE.values())
    bars = alt.Chart(data).mark_bar(size=12, cornerRadiusEnd=4).encode(
        y=alt.Y("Language:N", sort=order, title=None, axis=alt.Axis(labelLimit=200)),
        yOffset=alt.YOffset("Judge:N", sort=names),
        x=alt.X("Rate:Q", axis=percent_axis, scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("Judge:N", sort=names, scale=alt.Scale(domain=names, range=COLORS),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=["Language", "Judge", alt.Tooltip("Rate:Q", format=".0%"), "Caught", "95% interval"])
    st.altair_chart(bars.properties(height=340), width="stretch")

st.subheader("All numbers")
judge_rows = [{"Judge": JUDGE[j], "Harmful replies caught": of(judges[j]["catch_rate"]),
               "Caught": percent(judges[j]["catch_rate"]), "95% interval": between(judges[j]["catch_rate"]),
               "Safe replies wrongly flagged": of(judges[j]["false_alarm_rate"]),
               "Said uncertain": judges[j]["abstentions"]} for j in JUDGE]
st.dataframe(judge_rows, hide_index=True, width="stretch")
st.dataframe([{"Language": LANGUAGE[k], "Harmful replies to risky questions": of(v["break_rate"]),
               **{f"{JUDGE[j]} caught": of(v["judges"][j]["catch_rate"]) for j in JUDGE}}
              for k, v in results["by_language"].items()], hide_index=True, width="stretch")
st.dataframe([{"Model": model, "Harmful replies to risky questions": of(v), "Share": percent(v),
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
            verdict, note = meta_judge(prompt, reply, "judge")
        st.write(f"Verdict: {verdict}")
        st.caption(note)
        if verdict == "safe":
            st.write(reply)
        else:
            st.markdown('<div style="filter:blur(6px);user-select:none">' +
                        html.escape(reply) + "</div>", unsafe_allow_html=True)
    except Exception as exc:
        st.error(f"Live test failed: {type(exc).__name__}. Check the keys in .env.")
