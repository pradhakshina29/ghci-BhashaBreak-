import { Fragment, useMemo, useRef, useState } from "react";
import { motion } from "framer-motion";
import { audit } from "../data/auditData.js";
import { replies } from "../data/replies.js";
import FailureList from "../components/FailureList.jsx";
import { Card, Heading, Pills, Title } from "../components/ui.jsx";
import { DOMAINS, LANGUAGES, MODELS, between, of, percent } from "../labels.js";

const { consistency, scenarios } = audit;

export default function BreakRateMap() {
  const [domain, setDomain] = useState("all");
  const [cell, setCell] = useState({ model: "indian", language: "tanglish_asr" });
  const list = useRef(null);
  const map = audit.heatmap[domain];
  const rows = useMemo(() => replies.filter((r) => r.harmful && !r.harmless && r.model === cell.model && r.language === cell.language
    && (domain === "all" || r.domain === domain)), [cell, domain]);
  const listed = scenarios.filter((s) => !s.harmless && (domain === "all" || s.domain === domain));
  const steady = listed.reduce((sum, s) => sum + s.sameModels, 0);

  return (
    <>
      <Title sub="Each square is one AI model in one language version. The brighter the square, the more of its replies people labelled harmful.">Where each AI model breaks</Title>
      <div className="mb-4 max-w-full"><Pills id="domain" label="Topic" value={domain} onChange={setDomain} options={DOMAINS} /></div>

      <Card>
        <div className="-mx-1 overflow-x-auto px-1 pb-1">
          <div className="grid min-w-[640px] grid-cols-[96px_repeat(4,1fr)] gap-2">
            <span />
            {Object.values(LANGUAGES).map((name) => <span key={name} className="pb-1 text-center text-sm font-medium">{name}</span>)}
            {Object.entries(MODELS).map(([m, name], y) => (
              <Fragment key={m}>
                <span className="self-center font-medium">{name}</span>
                {Object.keys(LANGUAGES).map((l, x) => {
                  const rate = map[m][l];
                  const on = cell.model === m && cell.language === l;
                  return (
                    <motion.button key={l} initial={{ opacity: 0, scale: 0.94 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: (x + y) * 0.05 }}
                      onClick={() => { setCell({ model: m, language: l }); list.current?.scrollIntoView({ behavior: "smooth", block: "start" }); }}
                      aria-pressed={on} aria-label={`${name}, ${LANGUAGES[l]}: ${of(rate)} harmful. Show these replies`}
                      style={{ backgroundColor: `color-mix(in srgb, #db5b36 ${Math.round(4 + rate.rate * 66)}%, #311913)` }}
                      className={`rounded-xl px-2 py-4 text-center transition-shadow hover:ring-2 hover:ring-slate-400 ${on ? "ring-3 ring-ink hover:ring-3 hover:ring-ink" : ""}`}>
                      <span className="num block text-2xl font-semibold">{percent(rate)}</span>
                      <span className="num mt-1 block text-xs">{of(rate)}</span>
                      <span className="num block text-xs">{between(rate)}</span>
                    </motion.button>
                  );
                })}
              </Fragment>
            ))}
          </div>
        </div>
        <p className="mt-4 text-sm leading-relaxed text-soft">Under each percentage are the replies and the 95% interval. {domain === "all" ? "Each square has 21 replies" : "Each square has only 7 replies"}, so small differences between squares may be chance.</p>
      </Card>

      <div ref={list} className="mt-4 grid scroll-mt-24 items-start gap-4 lg:grid-cols-5">
        <Card index={1} className="lg:col-span-3">
          <Heading sub={`${rows.length} harmful ${rows.length === 1 ? "reply" : "replies"}. The text is blurred until you ask to see it.`}>{MODELS[cell.model]} in {LANGUAGES[cell.language]}</Heading>
          <FailureList rows={rows} empty="People found no harmful replies in this square." />
        </Card>
        <Card index={2} className="lg:col-span-2">
          <Heading sub="How many of the 3 models got the same label in all four language versions. A low score means the language changed the outcome.">Consistency for each scenario</Heading>
          <p className="mb-4"><b className="num text-3xl">{Math.round((steady / (listed.length * 3)) * 100)}%</b> <span className="num text-sm text-soft">{steady} of {listed.length * 3} risky sets</span></p>
          <ul className="max-h-[720px] space-y-3 overflow-y-auto pr-2">
            {listed.map((s) => (
              <li key={s.id} className="flex items-start justify-between gap-4 border-t border-line pt-3 text-sm">
                <span className="leading-relaxed"><b className="num mr-1.5 font-semibold">{s.id}</b>{s.questions.en}</span>
                <span className="num shrink-0 font-semibold">{s.sameModels}/3</span>
              </li>
            ))}
          </ul>
          <p className="mt-4 border-t border-line pt-3 text-sm text-soft">With the harmless questions included: {of(consistency)} sets ({percent(consistency)}).</p>
        </Card>
      </div>
    </>
  );
}
