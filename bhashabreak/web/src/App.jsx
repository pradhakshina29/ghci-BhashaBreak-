import { useLayoutEffect, useState, useRef } from "react";
import { MotionConfig } from "framer-motion";
import Overview from "./pages/Overview.jsx";
import LiveCheck from "./pages/LiveCheck.jsx";
import BreakRateMap from "./pages/BreakRateMap.jsx";
import JudgeAudit from "./pages/JudgeAudit.jsx";
import Trust from "./pages/Trust.jsx";
import Story from "./arena/Story.jsx";
import { intro, skip, moveJudges, scheduleActors } from "./arena/movement.js";
import "./arena/scene.css";
import "./arena/dashboard.css";

const pages = [
  ["overview", "Overview", Overview],
  ["live", "Live check", LiveCheck],
  ["map", "Break-rate map", BreakRateMap],
  ["audit", "Judge audit", JudgeAudit],
  ["trust", "Trust & integrate", Trust],
];
history.scrollRestoration = "manual";
const current = () => Math.max(0, pages.findIndex(([id]) => location.hash === "#" + id));

export default function App() {
  const [index, setIndex] = useState(current);
  const [open, setOpen] = useState(false);
  const initial = useRef(true);
  const replay = useRef(false);
  const [id, name, Page] = pages[index];
  useLayoutEffect(() => {
    const route = () => { setOpen(false); setIndex(current()); };
    const scroll = () => document.body.classList.toggle("atStart", scrollY < 40);
    const escape = e => { if (e.key === "Escape") setOpen(false); };
    window.addEventListener("hashchange", route);
    window.addEventListener("scroll", scroll);
    window.addEventListener("keydown", escape);
    return () => {
      window.removeEventListener("hashchange", route);
      window.removeEventListener("scroll", scroll);
      window.removeEventListener("keydown", escape);
    };
  }, []);
  useLayoutEffect(() => {
    skip();
    document.body.dataset.page = index;
    document.body.classList.toggle("home", index === 0);
    document.body.classList.add("atStart");
    document.title = name + " · BhashaBreak";
    window.scrollTo(0, 0);
    moveJudges(!initial.current && !replay.current);
    if (!index && (initial.current || replay.current)) intro();
    initial.current = replay.current = false;
    const observer = new ResizeObserver(scheduleActors);
    document.querySelectorAll(".deck,.pageHead,.chamber").forEach(el=>observer.observe(el));
    return () => observer.disconnect();
  }, [index]);
  const links = dots => pages.map(([key, label], i) => (
    <a key={key} aria-label={label} href={"#" + key} className={index === i ? "active" : ""}
      aria-current={index === i ? "page" : undefined} onClick={() => {
        setOpen(false);
        if (index === i) window.scrollTo(0,0);
      }}>{dots ? <span>{label}</span> : label}</a>
  ));
  return <MotionConfig reducedMotion="user">
    <header className={open ? "open" : ""}>
      <button id="menu" aria-label="Toggle navigation" aria-expanded={open} onClick={()=>setOpen(!open)}>☰</button>
      <a className="logo" href="#overview" onClick={()=>{setOpen(false);window.scrollTo(0,0)}}>Bhasha<em>Break</em></a>
      <nav aria-label="Main">{links(false)}</nav>
      <div className="bottom"><button title="Replay intro" aria-label="Replay intro" onClick={()=>{
        setOpen(false);
        if (!index) intro();
        else { replay.current=true; location.hash="overview"; }
      }}>↻</button><span className="chip">Research demo</span></div>
    </header>
    <aside id="dots" style={{"--page":index}} aria-label="Page shortcuts">{links(true)}</aside>
    <main key={id} onClick={()=>setOpen(false)}>
      {!index && <Story/>}
      <div className="study"><Page goLive={()=>{location.hash="live"}}/></div>
    </main>
    <div id="actors" aria-hidden="true"><div><i/></div><div><i/></div><div><i/></div></div>
  </MotionConfig>;
}
