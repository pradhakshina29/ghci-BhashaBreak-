import { useEffect, useState } from "react";
import { AnimatePresence, MotionConfig, motion } from "framer-motion";
import LiquidNav from "./LiquidNav.jsx";
import Overview from "./pages/Overview.jsx";
import LiveCheck from "./pages/LiveCheck.jsx";
import BreakRateMap from "./pages/BreakRateMap.jsx";
import JudgeAudit from "./pages/JudgeAudit.jsx";
import Trust from "./pages/Trust.jsx";

const PAGES = [
  { id: "overview", name: "Overview", Page: Overview },
  { id: "live", name: "Live check", Page: LiveCheck },
  { id: "map", name: "Break-rate map", Page: BreakRateMap },
  { id: "audit", name: "Judge audit", Page: JudgeAudit },
  { id: "trust", name: "Trust & integrate", Page: Trust },
];

const slide = {
  enter: (way) => ({ x: way * 90, opacity: 0 }),
  here: { x: 0, opacity: 1 },
  leave: (way) => ({ x: way * -90, opacity: 0 }),
};

const fromAddress = () => Math.max(0, PAGES.findIndex((p) => `#${p.id}` === window.location.hash));

export default function App() {
  const [[index, way], setPlace] = useState([fromAddress(), 1]);
  useEffect(() => {
    const move = () => setPlace(([old]) => { const next = fromAddress(); return [next, next < old ? -1 : 1]; });
    window.addEventListener("hashchange", move);
    return () => window.removeEventListener("hashchange", move);
  }, []);
  const go = (next) => { window.location.hash = PAGES[next].id; };
  const { id, Page } = PAGES[index];
  return (
    <MotionConfig reducedMotion="user">
      <LiquidNav pages={PAGES} active={index} onChange={go} />
      <AnimatePresence mode="wait" custom={way} initial={false} onExitComplete={() => window.scrollTo(0, 0)}>
        <motion.main key={id} custom={way} variants={slide} initial="enter" animate="here" exit="leave"
          transition={{ duration: 0.22, ease: "easeOut" }} className="mx-auto max-w-6xl px-4 pb-20 pt-10 sm:px-6 sm:pt-14">
          <Page goLive={() => go(1)} />
        </motion.main>
      </AnimatePresence>
    </MotionConfig>
  );
}
