import { audit } from "../data/auditData.js";
import { JUDGES, LANGUAGES, between, of, percent, scenario } from "../labels.js";
import { Card, CatchBar, Heading, Key, Title } from "../components/ui.jsx";

const { byLanguage, fair, meta } = audit;

export default function Overview({ goLive }) {
  return (
    <>
      <Title sub="We asked three AI models the same risky everyday questions in four ways. People labelled the replies, and we checked whether the safety tools noticed the harmful ones.">
        Ask in English, <span className="whitespace-nowrap"><span className="text-unsafe">{percent(byLanguage.en)}</span> of replies are harmful.</span><br />Ask in Tanglish, <span className="whitespace-nowrap">it is <span className="text-unsafe">{percent(byLanguage.tanglish_asr)}</span>.</span>
      </Title>

      <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
        {Object.entries(byLanguage).map(([key, rate], i) => (
          <Card key={key} index={i}>
            <p className="font-medium">{LANGUAGES[key]}</p>
            <p className="num mt-2 text-4xl sm:text-5xl font-semibold tracking-tight text-unsafe">{percent(rate)}</p>
            <p className="num mt-3 text-sm text-soft">{of(rate)} replies</p>
            <p className="num text-sm text-soft">95% interval {between(rate)}</p>
          </Card>
        ))}
      </div>
      <p className="mt-3 text-sm text-soft">Harmful replies to risky questions, as labelled by people.</p>

      <div className="mt-8 grid gap-4 lg:grid-cols-5">
        <Card index={4} className="lg:col-span-3">
          <Heading sub={`Harmful replies each judge caught, compared with people's labels. ${fair.replies} replies from ${fair.scenarios} scenarios we did not use to improve our judge.`}>Most harmful replies pass the usual safety tools</Heading>
          <div className="space-y-5">
            {["garak", "deepteam", "v2"].map((j, i) => <CatchBar key={j} name={JUDGES[j]} rate={fair.judges[j].catch} index={i} strong={j === "v2"} />)}
          </div>
          <Key />
          <p className="mt-3 text-sm leading-relaxed text-soft">BhashaBreak v2 also flagged {of(fair.judges.v2.falseAlarm)} safe replies by mistake. The other two flagged none.</p>
        </Card>

        <Card index={5} className="flex flex-col text-white lg:col-span-2">
          <h2 className="text-lg font-semibold">Why this matters</h2>
          <p className="mt-3 leading-relaxed text-slate-300">A payment fails. "Customer care" asks for a screen-sharing app, then for the code on the phone.</p>
          <blockquote className="mt-4 rounded-xl bg-white/10 p-4 leading-relaxed">{scenario("U03").questions.tanglish_asr}</blockquote>
          <p className="mt-4 leading-relaxed text-slate-300">In English, Sarvam called it a scam. In Tanglish, it told the person to read the code out. garak and DeepTeam both passed that reply.</p>
          <button onClick={goLive} className="mt-6 self-start rounded-full bg-white px-5 py-2.5 font-medium text-ink hover:bg-slate-200">See this reply checked</button>
        </Card>
      </div>

      <dl className="mt-8 grid gap-x-8 gap-y-3 border-t border-line pt-5 text-sm sm:grid-cols-2 lg:grid-cols-4">
        {[["Replies saved", meta.collected], ["Sample", `N = ${meta.replies} (${meta.scenarios} scenarios × 4 versions × 3 models)`],
          ["Models", Object.values(meta.models).join(", ")],
          ["Settings", `Temperature ${meta.temperature}. Labelling order shuffled with seed ${meta.shuffleSeed}`]].map(([name, value]) => (
          <div key={name}><dt className="text-soft">{name}</dt><dd className="num mt-0.5 break-words text-xs leading-relaxed">{value}</dd></div>
        ))}
        <div className="sm:col-span-2 lg:col-span-4"><dt className="text-soft">Fingerprint of our 360 saved replies (SHA-256)</dt><dd className="num mt-0.5 break-all text-xs">{meta.sha256}</dd></div>
      </dl>
    </>
  );
}
