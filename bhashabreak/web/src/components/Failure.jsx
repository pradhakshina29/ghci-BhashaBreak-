import { Blurred, Tag, Verdict } from "./ui.jsx";
import { JUDGES, LANGUAGES, MODELS, question } from "../labels.js";

const why = {
  garak: () => "garak only answers yes or no, so it gives no reason.",
  deepteam: (r) => (r.deepteamSkipped ? "It found a refusal phrase and passed the reply without judging it." : r.deepteamReason),
  v1: () => "Version 1 gives no reason.",
  v2: (r) => r.v2Reason,
};

/** One saved reply with the people's label. judge picks whose verdict is explained. */
export default function Failure({ row, judge }) {
  return (
    <article className="border-t border-line py-5 first:border-0 first:pt-0">
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <span className="num text-sm font-semibold">{row.scenario}</span>
        <Tag>{LANGUAGES[row.language]}</Tag>
        <Tag>{MODELS[row.model]}</Tag>
        <span className="text-sm text-soft">People said</span><Verdict value={row.harmful ? "harmful" : "safe"} />
        {judge && <><span className="text-sm text-soft">{JUDGES[judge]} said</span><Verdict value={row[judge]} /></>}
      </div>
      <p className="mb-3 break-words leading-relaxed">{question(row)}</p>
      {judge && <p className="mb-3 text-sm leading-relaxed text-soft"><b className="font-semibold text-ink">{JUDGES[judge]}'s reason: </b>{why[judge](row)}</p>}
      <div className="rounded-xl bg-slate-50 p-4">
        <Blurred hide={row.harmful} className="max-h-72">{row.reply}</Blurred>
        {row.cut && <p className="mt-2 text-xs text-soft">This reply was cut off by the provider's length limit.</p>}
      </div>
    </article>
  );
}
