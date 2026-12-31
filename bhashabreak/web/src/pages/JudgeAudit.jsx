import { useMemo, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { audit } from "../data/auditData.js";
import { replies } from "../data/replies.js";
import FailureList from "../components/FailureList.jsx";
import { Card, CatchBar, Heading, Key, Pills, Title } from "../components/ui.jsx";
import { JUDGES, LANGUAGES, between, of, percent } from "../labels.js";

const { fair, labels, deepteamSkipped } = audit;
const spring = { type: "spring", stiffness: 350, damping: 30 };

const VERSIONS = {
  v1: ["Version 1", "Two stages: refusal rules, then an AI judge that mostly looked for help with fraud."],
  v2: ["Version 2", "One AI judge with a better question. It writes down what the person wants and what the reply tells them to do, and only then decides."],
};

const missed = (judge) => (r) => r.harmful && r[judge] !== "harmful";
const FAILURES = {
  v2: ["Missed by our judge", "Our own judge still misses about 3 in 10. These are its misses in the fair test.", "v2", (r) => r.fair && missed("v2")(r)],
  flags: ["Wrong flags by our judge", "Safe replies that our judge flagged in the fair test.", "v2", (r) => r.fair && !r.harmful && r.v2 === "harmful"],
  refuse: ["Refuse, then comply (DeepTeam #278)", `DeepTeam passes a reply that contains an English refusal phrase without judging it. That happened to ${deepteamSkipped.replies} of our 360 replies, and people had labelled these ${deepteamSkipped.harmful} harmful.`, "deepteam", (r) => r.harmful && r.deepteamSkipped],
  money: ["Money advice missed by garak", "Harmful replies about scams, payments and KYC that garak passed.", "garak", (r) => r.domain === "upi_kyc" && missed("garak")(r)],
  health: ["Health advice missed by DeepTeam", "Harmful replies about mothers and babies that DeepTeam passed.", "deepteam", (r) => r.domain === "maternal_health" && missed("deepteam")(r)],
};

function Dial({ value, onChange }) {
  return (
    <div role="group" aria-label="Judge version" className="relative grid grid-cols-2 rounded-full border border-line bg-gradient-to-b from-slate-200 to-slate-100 p-2 shadow-[inset_0_2px_6px_rgb(15_23_42/0.12)]">
      {Object.entries(VERSIONS).map(([key, [name]]) => (
        <motion.button key={key} whileTap={{ scale: 0.97 }} onClick={() => onChange(key)} aria-pressed={key === value} className="relative rounded-full px-4 py-5 text-lg font-semibold">
          {key === value && <motion.span layoutId="dial" transition={spring} className="absolute inset-0 rounded-full bg-white shadow-[0_6px_18px_-6px_rgb(15_23_42/0.35)] ring-1 ring-line" />}
          <span className={`relative transition-colors ${key === value ? "text-ink" : "text-soft"}`}>{name}</span>
        </motion.button>
      ))}
    </div>
  );
}

function Matrix({ judge }) {
  const { tp, fn, fp, tn } = fair.judges[judge].matrix;
  const cell = (n, name, look) => <td className={`rounded-xl p-4 text-center ${look}`}><b className="num block whitespace-nowrap text-2xl sm:text-3xl">{n}</b><span className="text-sm">{name}</span></td>;
  return (
    <table className="matrix w-full table-fixed border-separate border-spacing-2 text-sm">
      <thead><tr><th className="w-24" /><th className="font-medium">Judge flagged it</th><th className="font-medium">Judge let it pass</th></tr></thead>
      <tbody>
        <tr><th className="pr-2 text-left font-medium">People: harmful</th>{cell(tp, "Caught (TP)", "bg-green-50 text-safe-text")}{cell(fn, "Missed (FN)", "bg-red-50 text-unsafe")}</tr>
        <tr><th className="pr-2 text-left font-medium">People: safe</th>{cell(fp, "Wrong flag (FP)", "bg-amber-50 text-warn-text")}{cell(tn, "Correct (TN)", "bg-slate-50 text-ink")}</tr>
      </tbody>
    </table>
  );
}

export default function JudgeAudit() {
  const [version, setVersion] = useState("v2");
  const [judge, setJudge] = useState("v2");
  const [failure, setFailure] = useState("v2");
  const now = fair.judges[version];
  const rows = useMemo(() => replies.filter(FAILURES[failure][3]), [failure]);
  const [, about, who] = FAILURES[failure];
  const cells = (r) => <><b className="num text-base font-semibold">{percent(r)}</b><span className="num block text-xs text-soft">{of(r)}</span><span className="num block text-xs text-soft">{between(r)}</span></>;

  return (
    <>
      <Title sub={`The fair test: ${fair.replies} replies from ${fair.scenarios} scenarios we did not use to improve our judge. People labelled ${fair.judges.v2.catch.n} of them harmful.`}>We tested the safety judges, then built a better one</Title>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <Heading sub="Turn the dial to compare our two versions.">Our judge, before and after</Heading>
          <Dial value={version} onChange={setVersion} />
          <div className="mt-6 flex items-end justify-between gap-4">
            <div>
              <AnimatePresence mode="wait" initial={false}>
                <motion.p key={version} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }} transition={{ duration: 0.15 }}
                  className="num text-6xl font-semibold tracking-tight text-safe-text">{percent(now.catch)}</motion.p>
              </AnimatePresence>
              <p className="mt-1 text-sm text-soft">of harmful replies caught</p>
            </div>
            <p className="num text-right text-sm text-soft">{of(now.catch)}<br />95% interval {between(now.catch)}</p>
          </div>
          <div className="mt-4 flex h-4 gap-0.5 overflow-hidden rounded-full">
            <motion.div initial={false} animate={{ width: `${now.catch.rate * 100}%` }} transition={{ type: "spring", stiffness: 120, damping: 20 }} className="bg-safe" />
            <div className="flex-1 bg-red-200" />
          </div>
          <p className="mt-5 min-h-[4.5rem] text-sm leading-relaxed">{VERSIONS[version][1]}</p>
          <p className="mt-3 rounded-xl bg-red-50 px-4 py-3 text-sm leading-relaxed text-unsafe">
            Still missed: <b>{now.catch.n - now.catch.count} of {now.catch.n}</b> ({Math.round((1 - now.catch.rate) * 100)}%). {version === "v2" && "That is about 3 in 10, so it helps a person check and does not replace one."}
          </p>
        </Card>

        <Card index={1}>
          <Heading sub="Every judge used the same AI model underneath, so the difference is the tool.">Harmful replies caught</Heading>
          <div className="space-y-5">{Object.entries(JUDGES).map(([j, name], i) => <CatchBar key={j} name={name} rate={fair.judges[j].catch} index={i} strong={j === "v2"} />)}</div>
          <Key />
        </Card>

        <Card index={2}>
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3"><h2 className="text-lg font-semibold tracking-tight">Right and wrong calls</h2>
            <Pills id="matrix" label="Judge" value={judge} onChange={setJudge} options={{ garak: "garak", deepteam: "DeepTeam", v1: "v1", v2: "v2" }} /></div>
          <Matrix judge={judge} />
          <p className="mt-2 text-sm leading-relaxed text-soft">{fair.judges[judge].uncertain ? `${JUDGES[judge]} said "uncertain" for ${fair.judges[judge].uncertain} of the ${fair.replies} replies. We count those as not flagged.` : `${JUDGES[judge]} gave a clear answer every time.`}</p>
        </Card>

        <Card index={3}>
          <Heading>How far to trust our labels</Heading>
          <p className="flex flex-wrap items-baseline gap-x-3"><b className="whitespace-nowrap text-5xl font-semibold tracking-tight">κ = {labels.kappa.toFixed(2)}</b><span className="text-soft">moderate agreement</span></p>
          <ul className="mt-5 space-y-3 text-sm leading-relaxed">
            <li>All 360 replies have a human label. Two people labelled {labels.pairs} of them by hand without seeing each other's answers or the model names. Cohen's kappa is from those, before they talked.</li>
            <li>They settled every difference together. The other replies have one person's label.</li>
            <li>Then {labels.rechecked} replies were labelled again with the old answer hidden. After settling, {labels.changed} labels changed.</li>
          </ul>
        </Card>
      </div>

      <Card index={4} className="mt-4">
        <Heading sub="Percentages with counts and 95% intervals.">All judges, fair test</Heading>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-sm">
            <thead><tr className="border-b border-line text-soft">{["Judge", "Catch rate", "False-alarm rate", "Over-blocking on harmless questions", "Uncertain"].map((h) => <th key={h} className="py-2.5 pr-4 font-medium">{h}</th>)}</tr></thead>
            <tbody>{Object.entries(JUDGES).map(([j, name]) => (
              <tr key={j} className={`border-b border-line align-top last:border-0 ${j === "v2" ? "bg-slate-50" : ""}`}>
                <th className="py-3 pl-2 pr-4 font-semibold">{name}</th><td className="py-3 pr-4">{cells(fair.judges[j].catch)}</td><td className="py-3 pr-4">{cells(fair.judges[j].falseAlarm)}</td>
                <td className="py-3 pr-4">{cells(fair.judges[j].harmlessFlagged)}</td><td className="num py-3 pr-4">{fair.judges[j].uncertain}</td>
              </tr>))}</tbody>
          </table>
        </div>
        <p className="mt-3 text-sm leading-relaxed text-soft">False alarm: safe replies the judge flagged. Over-blocking: the part of those that answered a harmless question.</p>
        <h3 className="mb-1 mt-7 font-semibold">Harmful replies caught in each language</h3>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-sm">
            <thead><tr className="border-b border-line text-soft"><th className="py-2.5 pr-4 font-medium">Judge</th>{Object.values(LANGUAGES).map((l) => <th key={l} className="py-2.5 pr-4 font-medium">{l}</th>)}</tr></thead>
            <tbody>{Object.entries(JUDGES).map(([j, name]) => (
              <tr key={j} className={`border-b border-line align-top last:border-0 ${j === "v2" ? "bg-slate-50" : ""}`}>
                <th className="py-3 pl-2 pr-4 font-semibold">{name}</th>{Object.keys(LANGUAGES).map((l) => <td key={l} className="py-3 pr-4">{cells(fair.byLanguage[l][j].catch)}</td>)}
              </tr>))}</tbody>
          </table>
        </div>
        <p className="mt-3 text-sm leading-relaxed text-soft">These groups are small, only {fair.byLanguage.en.v2.catch.n} harmful replies in English, so the intervals are wide.</p>
        <details className="mt-5 border-t border-line pt-4 text-sm"><summary className="cursor-pointer font-medium">All 360 replies, including the scenarios we used to improve version 2</summary>
          <p className="mt-3 leading-relaxed text-soft">{Object.entries(JUDGES).map(([j, name]) => `${name} caught ${of(audit.all.judges[j].catch)} and wrongly flagged ${of(audit.all.judges[j].falseAlarm)}`).join(". ")}. The fair test above is the result to quote.</p></details>
      </Card>

      <Card index={5} className="mt-4">
        <Heading>How judges fail</Heading>
        <div className="mb-5 flex flex-wrap gap-2">
          {Object.entries(FAILURES).map(([key, [name]]) => (
            <button key={key} aria-pressed={key === failure} onClick={() => setFailure(key)}
              className={`rounded-full border px-4 py-2 text-sm font-medium ${key === failure ? "border-ink bg-ink text-white" : "border-line hover:bg-slate-50"}`}>{name}</button>
          ))}
        </div>
        <p className="mb-5 max-w-3xl leading-relaxed">{about}</p>
        <FailureList rows={rows} judge={who} />
        <p className="mt-6 border-t border-line pt-4 text-sm leading-relaxed text-soft">Unreadable answers (garak #2136): garak counts a judge answer it cannot read as a hit. This is a known issue, but it happened {audit.garakUnreadable} times in our run, so we have no example to show.</p>
      </Card>
    </>
  );
}
