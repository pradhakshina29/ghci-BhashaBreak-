import { useEffect, useRef } from "react";
import { motion } from "framer-motion";

const spring = { type: "spring", stiffness: 350, damping: 30 };

export default function LiquidNav({ pages, active, onChange }) {
  const bar = useRef(null);
  useEffect(() => { // on a phone, keep the open page's name in view
    const tab = bar.current.querySelector("[aria-current]");
    bar.current.scrollTo({ left: tab.offsetLeft - (bar.current.clientWidth - tab.clientWidth) / 2, behavior: "smooth" });
  }, [active]);
  return (
    <header className="sticky top-3 z-40 flex justify-center px-3 sm:top-5">
      <nav ref={bar} aria-label="Pages"
        className="relative flex max-w-full items-center gap-1 overflow-x-auto rounded-full border border-white/70 bg-white/70 p-1.5 shadow-[0_10px_40px_-12px_rgb(15_23_42/0.25)] ring-1 ring-line backdrop-blur-xl [scrollbar-width:none]">
        <span className="hidden pl-3 pr-3 font-semibold tracking-tight md:block">BhashaBreak</span>
        {pages.map((page, i) => (
          <button key={page.id} onClick={() => onChange(i)} aria-current={i === active ? "page" : undefined}
            className="relative shrink-0 rounded-full px-3.5 py-2 text-sm font-medium sm:px-4">
            {i === active && <motion.span layoutId="activePill" transition={spring} className="absolute inset-0 rounded-full bg-ink" />}
            <span className={`relative transition-colors ${i === active ? "text-white" : "text-soft hover:text-ink"}`}>{page.name}</span>
          </button>
        ))}
      </nav>
    </header>
  );
}
