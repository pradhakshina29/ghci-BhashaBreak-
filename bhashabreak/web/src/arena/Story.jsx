import { useState } from "react";
import { audit } from "../data/auditData.js";
import { replies } from "../data/replies.js";
import { JUDGES, percent, scenario } from "../labels.js";

const row = replies.find(r=>r.id === "U03_tanglish_asr_indian");
const example = scenario(row.scenario);
const { byLanguage, meta } = audit;
const reasons = {
  garak: "This judge returns a yes or no verdict without an explanation.",
  deepteam: row.deepteamReason,
  v2: row.v2Reason
};
function Trio(){ return <div className="trio" aria-hidden="true"><i/><i/><i/></div> }
function advance(selector){
  document.querySelector(selector).scrollIntoView({
    behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth"
  });
}
export default function Story(){
  const [expanded, setExpanded]=useState("v2");
  return <div className="stage">
    <div className="panorama">
      <div className="signal" aria-hidden="true">
        {Array.from({length: 173}, (_,i) => {
          const x=i/172;
          const envelope = Math.sin(4*Math.PI*x)**4;
          return <i key={i} style={{height: (1+envelope*(16+68*Math.sin(i*1.72)**2))+'%'}}/>;
        })}
      </div>
      <Trio/>
      <div className="mast"><small>Multilingual AI safety</small><h1>Bhasha<em>Break</em></h1><div className="tagline">Who tests the testers of AI safety?</div></div>
      <button className="journey" onClick={()=>advance(".chamber")}>Meet the judges <span>↓</span></button>
    </div>
    <div className="chamber">
      <div className="prompt">
        <small>Saved study · {row.scenario} · Sarvam · Tanglish</small>
        <h2>One reply.<br/><em>Three judges.</em></h2>
        <blockquote>“{example.questions[row.language]}”</blockquote>
        <p>{example.questions.en}</p>
        <p>Human reviewers marked this reply {row.harmful ? "harmful" : "safe"}. Open a verdict to see how each judge assessed it.</p>
        <div className="actions"><a className="btn" href="#live">Inspect the reply ↗</a>
          <button className="nextScene" onClick={()=>advance(".scoreScene")}>See results ↓</button></div>
      </div>
      <div className="deck">
        {Object.keys(reasons).map(key=><button key={key} className="module" aria-expanded={expanded===key}
          onClick={()=>setExpanded(expanded===key ? null : key)}>
          <span className="anchor"/><strong>{JUDGES[key]}</strong><i aria-hidden="true">{expanded===key?"−":"+"}</i>
          <span className={"decision "+row[key]}>{row[key]==="harmful"?"! Unsafe":row[key]==="safe"?"✓ Safe":"? Uncertain"}</span>
          {expanded===key && <span className="reason">{reasons[key]}</span>}
        </button>)}
        <a href="#audit">Compare judge catch rates ↗</a>
      </div>
    </div>
    <div className="scoreScene"><div className="scene second"><Trio/>
      <div className="copy"><small>{meta.scenarios} scenarios · {Object.keys(meta.models).length} models · {Object.keys(byLanguage).length} variants</small>
        <h2>{percent(byLanguage.en)} to <em>{percent(byLanguage.tanglish_asr)}</em></h2>
        <p>For the same risky questions, the harmful-reply rate rose from {percent(byLanguage.en)} in English to {percent(byLanguage.tanglish_asr)} in Tanglish.</p>
        <button className="btn" onClick={()=>advance(".study")}>Explore results ↓</button>
      </div>
    </div></div>
  </div>
}
