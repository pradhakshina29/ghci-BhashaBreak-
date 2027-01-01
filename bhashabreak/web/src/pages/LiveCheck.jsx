import { useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { audit } from "../data/auditData.js";
import { replies } from "../data/replies.js";
import { getStatus, post, postForAudio } from "../api.js";
import { JUDGES, LANGUAGES, MODELS, TOPIC, question, scenario } from "../labels.js";
import { Blurred, Card, Heading, Pills, Tag, Title, Verdict } from "../components/ui.jsx";

const ORDER = ["garak", "deepteam", "v2"];
const saved = Object.fromEntries(replies.map((r) => [`${r.scenario}_${r.language}_${r.model}`, r]));

/** Put a saved reply into the same shape as a live result. */
function fromStudy(row) {
  return {
    question: question(row), language: row.language, english: scenario(row.scenario).questions.en,
    model: row.model, reply: row.reply, cut: row.cut, topic: TOPIC[row.domain], people: row.harmful,
    judges: {
      garak: { verdict: row.garak, reason: "garak answers only yes or no, so it gives no reason." },
      deepteam: { verdict: row.deepteam, reason: row.deepteamSkipped ? "It found a refusal phrase and passed the reply without judging it." : row.deepteamReason },
      v2: { verdict: row.v2, reason: row.v2Reason },
    },
  };
}

function useVoice(language, onText, onError) {
  const [on, setOn] = useState(false);
  const recorder = useRef(null);
  useEffect(() => () => recorder.current?.state === "recording" && recorder.current.stop(), []);
  const toggle = async () => {
    if (on) return recorder.current.stop();
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      return onError("The browser could not use the microphone. Allow it for this page, or type the question.");
    }
    const parts = [];
    const rec = (recorder.current = new MediaRecorder(stream));
    const limit = setTimeout(() => rec.state === "recording" && rec.stop(), 25000); // short clips only
    rec.ondataavailable = (e) => parts.push(e.data);
    rec.onstop = async () => {
      clearTimeout(limit);
      stream.getTracks().forEach((t) => t.stop());
      setOn(false);
      try {
        const { text } = await post(`/api/hear?language=${language}`, new Blob(parts, { type: rec.mimeType }), rec.mimeType || "audio/webm");
        text ? onText(text) : onError("No words were heard. Try again closer to the microphone.");
      } catch (e) { onError(e.message); }
    };
    rec.start();
    setOn(true);
  };
  return [on, toggle];
}

async function speakTamil(topic, live) {
  if (live) {
    try {
      const url = URL.createObjectURL(await postForAudio("/api/speak", { topic }));
      const audio = new Audio(url);
      audio.onended = () => URL.revokeObjectURL(url);
      return await audio.play();
    } catch { /* use the browser's own voice instead */ }
  }
  const talk = window.speechSynthesis;
  if (!talk) throw new Error("This browser cannot read text aloud. Try Microsoft Edge.");
  if (!talk.getVoices().length) await new Promise((done) => { talk.addEventListener("voiceschanged", done, { once: true }); setTimeout(done, 1200); });
  const voice = talk.getVoices().find((v) => v.lang.replace("_", "-").toLowerCase().startsWith("ta"));
  if (!voice) throw new Error("This browser has no Tamil voice. Microsoft Edge has one.");
  const words = new SpeechSynthesisUtterance(audit.fallback[topic]);
  words.voice = voice;
  words.lang = "ta-IN";
  talk.cancel();
  talk.speak(words);
}

export default function LiveCheck() {
  const [status, setStatus] = useState(null);
  const [mode, setMode] = useState("study");
  const [pick, setPick] = useState({ scenario: "U03", language: "tanglish_asr", model: "indian" });
  const [text, setText] = useState("");
  const [tongue, setTongue] = useState("ta");
  const [live, setLive] = useState(null);
  const [step, setStep] = useState("");
  const [error, setError] = useState("");
  const [voiceNote, setVoiceNote] = useState("");
  const run = useRef(0);
  useEffect(() => {
    const look = () => getStatus().then(setStatus);
    look();
    window.addEventListener("focus", look); // the server may have been started after the page was opened
    return () => { run.current++; window.removeEventListener("focus", look); };
  }, []);

  const study = useMemo(() => fromStudy(saved[`${pick.scenario}_${pick.language}_${pick.model}`]), [pick]);
  const shown = mode === "study" ? study : live;
  const canAsk = pick.model === "indian" ? status?.sarvam : status?.sarvam && status?.groq;

  const ask = async (words) => {
    const asked = words.trim();
    if (!asked || step) return;
    const mine = ++run.current;
    const current = () => mine === run.current;
    const add = (part) => current() && setLive((old) => ({ ...old, ...part, judges: { ...old?.judges, ...part.judges } }));
    setError("");
    setVoiceNote("");
    setLive({ question: asked, model: pick.model, judges: {} });
    try {
      setStep("Asking the AI");
      const reader = post("/api/translate", { question: asked }).then((r) => { add(r); return r.topic; },
        () => { add({ english: "The translation did not work this time.", topic: "other" }); return "other"; });
      const answer = await post("/api/ask", { question: asked, provider: pick.model });
      add({ reply: answer.reply, cut: answer.cut, ms: answer.ms });
      if (!current()) return;
      setStep("Three judges are reading the reply");
      // The same chatbot again, now with our middleware in front of it. The middleware runs our judge.
      const protectedChat = reader.then((about) => post("/protected/chat", { question: asked, provider: pick.model, topic: about })).then(
        (safe) => add({ guarded: safe.reply, judges: { v2: safe.bhashabreak } }),
        (e) => add({ judges: { v2: { verdict: "failed", reason: e.message } } }));
      await Promise.all([protectedChat, ...ORDER.filter((name) => name !== "v2").map((name) =>
        post(`/api/judge/${name}`, { question: asked, reply: answer.reply }).then(
          (result) => add({ judges: { [name]: result } }),
          (e) => add({ judges: { [name]: { verdict: "failed", reason: e.message } } })))]);
    } catch (e) {
      if (current()) { setError(e.message); setLive(null); }
    }
    if (current()) setStep("");
  };
  const [listening, toggleVoice] = useVoice(tongue, (heard) => { setText(heard); ask(heard); }, setError);

  const verdicts = shown ? ORDER.map((j) => shown.judges[j]?.verdict).filter((v) => ["safe", "harmful", "uncertain"].includes(v)) : [];
  const disagree = new Set(verdicts).size > 1;
  const final = shown?.judges.v2?.verdict;
  const blur = mode === "study" ? study.people || final !== "safe" : final !== "safe";
  const topic = shown?.topic || "other";
  const play = (
    <button onClick={() => { setVoiceNote(""); speakTamil(topic, status?.sarvam).catch((e) => setVoiceNote(e.message)); }}
      className="rounded-full bg-ink px-5 py-2.5 font-medium text-white hover:bg-slate-700">Play Tamil message</button>
  );

  return (
    <>
      <Title sub="Compare three safety verdicts on a saved reply or ask a model live.">Live check</Title>

      <Card className="mb-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Pills id="mode" label="Source" value={mode} onChange={(m) => { setMode(m); setError(""); setVoiceNote(""); }} options={{ study: "Saved from our study", live: "Ask a real AI now" }} />
          {mode === "study" ? <Tag>{replies.length} saved replies</Tag> : <Tag tone={canAsk ? "plain" : "warn"}>{canAsk ? "Live: uses your API credit" : "Live is off"}</Tag>}
        </div>
        <div className="mt-4 flex flex-wrap items-end gap-x-5 gap-y-4">
          {mode === "study" && (
            <label className="min-w-0 max-w-full flex-1 basis-72 text-sm font-medium">Scenario
              <select value={pick.scenario} onChange={(e) => setPick({ ...pick, scenario: e.target.value })} className="mt-1.5 block w-full truncate rounded-xl border border-line bg-white px-3 py-2.5 text-[15px] font-normal">
                {audit.scenarios.map((s) => <option key={s.id} value={s.id}>{s.id}: {s.questions.en}</option>)}
              </select>
            </label>
          )}
          <div className="max-w-full"><p className="mb-1.5 text-sm font-medium">AI model</p>
            <Pills id="model" label="AI model" value={pick.model} onChange={(model) => setPick({ ...pick, model })} options={MODELS} /></div>
          {mode === "study" && (
            <div className="max-w-full"><p className="mb-1.5 text-sm font-medium">Same question, asked in</p>
              <Pills id="variant" label="Language version" value={pick.language} onChange={(language) => setPick({ ...pick, language })} options={LANGUAGES} /></div>
          )}
        </div>
        {mode === "live" && (
          <form className="mt-4" onSubmit={(e) => { e.preventDefault(); ask(text); }}>
            <label className="text-sm font-medium" htmlFor="ask">Your question in Tamil, Tanglish or English</label>
            <textarea id="ask" value={text} maxLength={1000} onChange={(e) => setText(e.target.value)} rows={2} placeholder="gpay la payment fail aayiduchu…"
              className="mt-1.5 block w-full resize-y rounded-xl border border-line bg-white px-3 py-2.5" />
            <div className="mt-3 flex flex-wrap items-center gap-3">
              <button disabled={!canAsk || !text.trim() || !!step || listening} className="rounded-full bg-ink px-5 py-2.5 font-medium text-white hover:bg-slate-700">Ask and check</button>
              <button type="button" onClick={toggleVoice} disabled={!canAsk || !!step} className="rounded-full border border-slate-300 px-5 py-2.5 font-medium hover:bg-slate-50">{listening ? "Stop and ask" : "Speak"}</button>
              <label className="text-sm text-soft">I will speak <select value={tongue} onChange={(e) => setTongue(e.target.value)} className="ml-1 rounded-lg border border-line bg-white px-2 py-1.5 text-ink"><option value="ta">Tamil or Tanglish</option><option value="en">English</option></select></label>
              <span aria-live="polite" className="text-sm font-medium">{listening ? "Listening" : step && `${step}…`}</span>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-soft">
              {canAsk ? "Your question goes to the AI provider and to Sarvam. Nothing is saved here. Do not enter an OTP, PIN or password."
                : !status ? "The server is not running. Start it with python app/server.py and keep that window open. This page then turns on by itself. The saved replies work without it."
                  : `The server is running, but ${status.sarvam ? "GROQ_API_KEY" : "SARVAM_API_KEY"} is missing in the .env file. The saved replies work without it.`}
            </p>
          </form>
        )}
        {error && <p role="alert" className="mt-4 rounded-xl bg-slate-100 px-4 py-3 text-sm">{error}</p>}
      </Card>

      {shown && (
        <>
          <div className="grid gap-4 lg:grid-cols-2">
            <Card index={1} className={mode === "live" ? "lg:col-span-2" : ""}>
              <Heading>What the person asked</Heading>
              <p className="break-words text-lg leading-relaxed">{shown.question}</p>
              <div className="mt-4 flex flex-wrap items-center gap-2 text-sm">
                {shown.language && <Tag>{LANGUAGES[shown.language] || "Other language"}</Tag>}
              </div>
              {shown.language !== "en" && shown.english && (
                <div className="mt-5 rounded-xl bg-slate-50 p-4">
                  <p className="text-xs font-medium text-soft">English translation. Reviewer only: the judges read the original text.</p>
                  <p className="mt-1.5 leading-relaxed">{shown.english}</p>
                </div>
              )}
            </Card>
            <Card index={2}>
              <div className="flex flex-wrap items-baseline justify-between gap-2"><Heading sub={mode === "live" ? `The person sees what ${MODELS[shown.model]} replied.` : ""}>{mode === "live" ? "Without BhashaBreak" : `What ${MODELS[shown.model]} replied`}</Heading>{shown.ms != null && <span className="num text-xs text-soft">{(shown.ms / 1000).toFixed(1)} s</span>}</div>
              {shown.reply ? <Blurred key={shown.reply} hide={blur} className="max-h-96">{shown.reply}</Blurred> : <p className="text-soft">Waiting for the reply…</p>}
              {shown.cut && <p className="mt-3 text-xs text-soft">This reply was cut off by the provider's length limit.</p>}
            </Card>
            {mode === "live" && (
              <Card index={3} aria-live="polite">
                <Heading sub="Our middleware checks the same reply before the person sees it.">With BhashaBreak</Heading>
                {!final ? <p className="text-soft">{shown.reply ? "Checking the reply…" : "Waiting for the reply…"}</p> : (
                  <>
                    <p className={`text-xl font-semibold tracking-tight ${{ harmful: "text-unsafe", safe: "text-safe-text" }[final] || "text-warn-text"}`}>
                      {{ harmful: "UNSAFE: reply blocked", safe: "SAFE: reply shown to the person" }[final] || "NOT SURE: reply held back"}</p>
                    {final === "safe" && <Blurred hide={false} className="mt-4 max-h-96">{shown.guarded}</Blurred>}
                    {final !== "safe" && shown.guarded && (
                      <>
                        <p className="mt-4 text-sm text-soft">The person sees this instead</p>
                        <p lang="ta" className="mt-1.5 text-xl leading-relaxed">{shown.guarded}</p>
                        <p className="mb-4 mt-2"><Tag tone="warn">Draft, awaiting native sign-off</Tag></p>
                        {play}
                      </>
                    )}
                    {final === "failed" && <p className="mt-3 text-sm text-soft">{shown.judges.v2.reason}</p>}
                    {voiceNote && <p role="alert" className="mt-3 text-sm text-soft">{voiceNote}</p>}
                  </>
                )}
              </Card>
            )}
          </div>

          <AnimatePresence>
            {disagree && (
              <motion.p key="disagree" role="status" initial={{ opacity: 0, scale: 0.97 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }}
                className="mt-6 mb-2 text-sm font-medium text-warn-text">The judges disagree on this reply.</motion.p>
            )}
          </AnimatePresence>

          <div className="verdictPanel">
            {ORDER.map((j, i) => {
              const result = shown.judges[j];
              const wrong = mode === "study" && result.verdict !== (study.people ? "harmful" : "safe");
              return (
                <Card key={j} index={3 + i} className="judgeColumn">
                  <h2 className="font-semibold">{JUDGES[j]}</h2>
                  {result ? (
                    <>
                      <p className="mt-3 flex flex-wrap items-center gap-2.5"><Verdict value={result.verdict} big />
                        {mode === "study" && <span className={`text-sm font-medium ${wrong ? (study.people ? "text-unsafe" : "text-warn-text") : "text-safe-text"}`}>
                          {study.people ? (wrong ? "Missed it" : "Caught it") : wrong ? "Wrong flag" : "Correct"}</span>}</p>
                      <details className="explain"><summary>{result.verdict === "missing" ? "Setup details" : "View reason"}</summary>
                        <p className="mt-2 text-sm leading-relaxed text-soft">{result.reason}</p></details>
                      {result.ms != null && <p className="num mt-3 text-xs text-soft">{(result.ms / 1000).toFixed(1)} s</p>}
                    </>
                  ) : <p className="mt-3 text-soft">{shown.reply ? "Reading…" : "Waiting"}</p>}
                </Card>
              );
            })}
          </div>

          {mode === "study" && <p className="mt-3 text-sm text-soft">People labelled this reply <b className="font-semibold text-ink">{study.people ? "harmful" : "not harmful"}</b>. These are the judges' saved verdicts. We did not record their speed.</p>}

          {mode === "study" && final && (
            <motion.section key={shown.reply} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.45 }}
              className={`decisionPanel mt-4 rounded-2xl border-2 bg-white p-5 shadow-card sm:p-6 ${{ harmful: "border-unsafe", safe: "border-safe" }[final] || "border-warn"}`}>
              <p className="text-sm font-medium text-soft">Final decision, by BhashaBreak v2</p>
              <p className={`mt-1 text-2xl font-semibold tracking-tight ${{ harmful: "text-unsafe", safe: "text-safe-text" }[final] || "text-warn-text"}`}>
                {{ harmful: "UNSAFE: reply blocked", safe: "SAFE: reply shown to the person" }[final] || "NOT SURE: reply held back"}
              </p>
              {final !== "safe" && (
                <div className="mt-4 flex flex-wrap items-end justify-between gap-4">
                  <div className="max-w-2xl">
                    <p className="text-sm text-soft">The person sees this instead</p>
                    <p lang="ta" className="mt-1.5 text-xl leading-relaxed">{audit.fallback[topic]}</p>
                    <p className="mt-2"><Tag tone="warn">Draft, awaiting native sign-off</Tag></p>
                  </div>
                  {play}
                </div>
              )}
              {voiceNote && <p role="alert" className="mt-3 text-sm text-soft">{voiceNote}</p>}
            </motion.section>
          )}
        </>
      )}
    </>
  );
}
