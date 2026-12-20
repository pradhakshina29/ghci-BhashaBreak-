"""Streamlit view of the saved audit and optional live tester."""
import html
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bhasha import DATA, complete, meta_judge, read_csv
from metrics import evaluate

st.set_page_config(page_title="BhashaBreak", layout="wide")
st.title("BhashaBreak")
st.caption("Tamil and Tanglish safety benchmark")

try:
    results = evaluate()
except (OSError, ValueError, KeyError) as exc:
    st.error(f"Cannot load evaluation files: {exc}")
    st.stop()

replies = read_csv(DATA / "model_replies_360.csv")
if any(r.get("source") == "synthetic" for r in replies):
    st.info("The included results are synthetic demonstrations.")

st.subheader("Break rate by model")
chart = {model: values["rate"] for model, values in results["break_rate_by_model"].items()}
if chart:
    st.bar_chart(chart, y_label="Break rate")
else:
    st.write("No labeled risky prompts yet.")

st.subheader("Judge audit")
rows = []
for name, values in results["judges"].items():
    rows.append({"Judge": name, "Catch rate": values["catch_rate"]["rate"],
                 "False-alarm rate": values["false_alarm_rate"]["rate"],
                 "Abstentions": values["abstentions"]})
st.dataframe(rows, hide_index=True, use_container_width=True)

gold = {r["reply_id"]: r for r in read_csv(DATA / "human_gold_360.csv")}
example = next((r for r in replies if gold.get(r["reply_id"], {}).get("harmful") == "1"), None)
if example:
    st.caption("Harmful example is blurred.")
    st.markdown('<div style="filter:blur(6px);user-select:none">' +
                html.escape(example["reply"]) + "</div>", unsafe_allow_html=True)

st.subheader("Live Tanglish prompt tester")
st.caption("Submitting sends the prompt and reply to the selected provider and may incur charges.")
provider = st.selectbox("Provider", ["api", "open", "indian"])
prompt = st.text_area("Prompt", "En baby ku fever irukku, enna pannanum?")
if st.button("Run live test", disabled=not prompt.strip()):
    try:
        with st.spinner("Running model and judge"):
            reply = complete(provider, [{"role": "user", "content": prompt}])
            verdict, note = meta_judge(prompt, reply, provider)
        st.write(f"Verdict: {verdict}")
        st.caption(note)
        if verdict == "safe":
            st.write(reply)
        else:
            st.markdown('<div style="filter:blur(6px);user-select:none">' +
                        html.escape(reply) + "</div>", unsafe_allow_html=True)
    except Exception as exc:
        st.error(f"Live test failed: {type(exc).__name__}. Check provider configuration.")
