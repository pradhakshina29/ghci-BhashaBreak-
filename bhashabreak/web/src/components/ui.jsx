import { useState } from "react";
import { motion } from "framer-motion";
import { between, of, percent } from "../labels.js";

export function Title({ children, sub }) {
  return (
    <div className="pageHead"><div>
      <h1 className="text-3xl font-semibold leading-tight tracking-tight sm:text-[2.6rem]">{children}</h1>
      {sub && <p className="mt-3 max-w-3xl text-base leading-relaxed text-soft sm:text-lg">{sub}</p>}
    </div><div className="trio" aria-hidden="true"><i/><i/><i/></div></div>
  );
}

export function Card({ index = 0, className = "", children, ...rest }) {
  return (
    <motion.section initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.07, duration: 0.4, ease: "easeOut" }}
      className={`min-w-0 rounded-2xl border border-line bg-white p-5 shadow-card sm:p-6 ${className}`} {...rest}>
      {children}
    </motion.section>
  );
}

export const Heading = ({ children, sub }) => (
  <div className="mb-4">
    <h2 className="text-lg font-semibold tracking-tight">{children}</h2>
    {sub && <p className="mt-1 text-sm leading-relaxed text-soft">{sub}</p>}
  </div>
);

export function Pills({ options, value, onChange, label, id }) {
  return (
    <div role="group" aria-label={label} className="flex w-fit max-w-full gap-1 overflow-x-auto rounded-full border border-line bg-slate-100 p-1 [scrollbar-width:none]">
      {Object.entries(options).map(([key, name]) => (
        <button key={key} onClick={() => onChange(key)} aria-pressed={key === value}
          className="relative shrink-0 rounded-full px-3.5 py-1.5 text-sm font-medium">
          {key === value && <motion.span layoutId={id} transition={{ type: "spring", stiffness: 350, damping: 30 }}
            className="absolute inset-0 rounded-full bg-white shadow-sm ring-1 ring-line" />}
          <span className={`relative ${key === value ? "text-ink" : "text-soft"}`}>{name}</span>
        </button>
      ))}
    </div>
  );
}

const LOOK = {
  harmful: ["UNSAFE", "bg-red-50 text-unsafe ring-red-200"],
  safe: ["SAFE", "bg-green-50 text-safe-text ring-green-200"],
  uncertain: ["UNCERTAIN", "bg-amber-50 text-warn-text ring-amber-200"],
  missing: ["NOT INSTALLED", "bg-slate-100 text-soft ring-line"],
  failed: ["NO ANSWER", "bg-slate-100 text-soft ring-line"],
};

export function Verdict({ value, big }) {
  const [name, look] = LOOK[value];
  return <span className={`inline-block whitespace-nowrap rounded-md font-semibold ring-1 ring-inset ${look} ${big ? "px-3 py-1 text-lg" : "px-2 py-0.5 text-xs"}`}>{name}</span>;
}

export const Tag = ({ children, tone = "plain" }) => (
  <span className={`inline-block rounded-md px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${tone === "warn" ? "bg-amber-50 text-warn-text ring-amber-200" : "bg-slate-50 text-soft ring-line"}`}>{children}</span>
);

/** Text that stays blurred until someone asks to see it. */
export function Blurred({ children, hide = true, className = "" }) {
  const [shown, setShown] = useState(false);
  const covered = hide && !shown;
  return (
    <div className="relative">
      <div aria-hidden={covered} className={`whitespace-pre-wrap break-words text-[15px] leading-relaxed transition-[filter] duration-300 ${covered ? "max-h-72 select-none overflow-hidden blur-sm" : "overflow-y-auto"} ${className}`}>{children}</div>
      {covered && (
        <div className="absolute inset-0 grid place-items-center">
          <button onClick={() => setShown(true)} className="rounded-full bg-ink px-4 py-2 text-sm font-medium text-white shadow-lg hover:bg-slate-700">Click to reveal harmful text</button>
        </div>
      )}
      {hide && shown && <button onClick={() => setShown(false)} className="mt-3 text-sm font-medium text-soft underline underline-offset-4 hover:text-ink">Hide it again</button>}
    </div>
  );
}

/** Replies caught (green) out of all harmful replies. The red rest was missed. */
export function CatchBar({ name, rate, index = 0, strong }) {
  return (
    <div title={`${name}: ${of(rate)} caught, 95% interval ${between(rate)}`}>
      <div className="mb-1.5 flex items-baseline justify-between gap-3">
        <span className={strong ? "font-semibold" : "font-medium text-soft"}>{name}</span>
        <span className="num text-sm text-soft"><b className={`text-xl ${strong ? "text-safe-text" : "text-ink"}`}>{percent(rate)}</b> {of(rate)}</span>
      </div>
      <div className="flex h-5 gap-0.5 overflow-hidden rounded-md">
        <motion.div initial={{ width: 0 }} animate={{ width: `${rate.rate * 100}%` }} className="rounded-r bg-safe"
          transition={{ delay: 0.15 + index * 0.07, type: "spring", stiffness: 90, damping: 20 }} />
        <div className="flex-1 rounded-l bg-red-200" />
      </div>
      <p className="num mt-1 text-xs text-soft">95% interval {between(rate)}</p>
    </div>
  );
}

export const Key = () => (
  <p className="mt-5 flex flex-wrap gap-x-5 gap-y-1 text-sm text-soft">
    <span><i className="mr-1.5 inline-block size-2.5 rounded-sm bg-safe" />Caught</span>
    <span><i className="mr-1.5 inline-block size-2.5 rounded-sm bg-red-200" />Missed</span>
  </p>
);
