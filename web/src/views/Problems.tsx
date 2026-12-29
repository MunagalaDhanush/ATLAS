import { useEffect, useState } from 'react';
import type { ViewProps } from '../App.tsx';
import { Bars, Rate } from '../components/Charts.tsx';
import { Strip } from '../components/Strip.tsx';
import { Icon, Loading } from '../components/ui.tsx';
import { FREE_PLAN, post, type Voices } from '../lib/api.ts';
import { useAnswer } from '../lib/desk.ts';
import type { Detail, Journey } from '../lib/types.ts';
import { in100, longDay, many, money, percent, whole } from '../lib/words.ts';

export function ProblemsView({ desk, o, item, go, health }: ViewProps) {
  const p = o.problems.find((x) => x.id === item) ?? o.problems[0];
  if (!p) return <><section className="panel nothing"><Icon name="check" size={30} /><h2>No group stands out</h2><p>Either customers get stuck everywhere alike, or there are too few journeys to tell. ATLAS compared every reason, first channel, product and region with the rest.</p><button type="button" className="btn" onClick={() => go('watch')}>Watch the weeks instead</button></section><Small o={o} /></>;
  return <><div className="split"><nav aria-label="Problems"><ol className="plist">{o.problems.map((x, i) => <li key={x.id}><button type="button" aria-current={x.id === p.id ? 'true' : undefined} onClick={() => go('problems', x.id)}><i aria-hidden="true">{i + 1}</i><span><strong>{x.title}</strong><small>{in100(x.rate)}, {money(x.month.cost)} a month</small></span></button></li>)}</ol><p className="fine">Together they explain {percent(o.explained)} of all stuck journeys. The rest shows no clear pattern.</p></nav><One key={p.id} desk={desk} o={o} id={p.id} go={go} health={health} /></div><Small o={o} /></>;
}
const Small = ({ o }: Pick<ViewProps, 'o'>) => o.small.length ? <section><h2>Too few to say</h2><p className="under">These look bad, but so few customers could look bad by chance. The dark line shows where the true share could be.</p><ul className="small-list">{o.small.map((s) => <li key={s.title} className="panel"><strong>{s.title}</strong><Rate rate={s.rate} low={s.low} high={s.high} usual={o.stuck.rate} /><span className="soft">{many(s.journeys, 'journey')}, really between {Math.round(s.low * 100)} and {in100(s.high)}</span></li>)}</ul></section> : null;

function One({ desk, o, id, go, health }: Pick<ViewProps, 'desk' | 'o' | 'go' | 'health'> & { id: string }) {
  const { data: d, error } = useAnswer<Detail>(desk, 'problem', { id }), p = o.problems.find((x) => x.id === id)!, m = p.month;
  return <article className="panel one"><h2>{p.title}</h2>
    <div className="verdict"><p><strong>{Math.round(p.rate * 100)}</strong> in 100 customers get stuck here. Usually it is {Math.round(p.usual * 100)}.</p><Rate rate={p.rate} low={p.low} high={p.high} usual={p.usual} label /><p className="fine">Based on {many(p.journeys, 'journey')}. The true share is between {Math.round(p.low * 100)} and {in100(p.high)}.</p></div>
    <section><h3>What is different here</h3><ul className="why">{p.why.map((w) => { const [head, ...rest] = w.split('. '); return <li key={w}><strong>{head}.</strong> {rest.join('. ').replace(/\d{4}-\d\d-\d\d/, (x) => longDay(x))}</li>; })}</ul></section>
    <section><h3>What it causes every month</h3><dl className="causes"><div><dt>customers stuck who should not be</dt><dd>{whole(m.stuck)}</dd></div><div><dt>extra contacts</dt><dd>{whole(m.contacts)}</dd></div><div><dt>cost, between {money(m.low)} and {money(m.high)}</dt><dd>{money(m.cost)}</dd></div></dl><div className="row"><button type="button" className="btn solid" onClick={() => go('plan')}>Plan a repair</button><button type="button" className="btn" onClick={() => go('map', id)}>See it on the map</button><button type="button" className="btn" onClick={() => go('watch', id)}>Watch it</button></div></section>
    {error ? <p className="alert"><Icon name="warn" />{error}</p> : !d ? <Loading text="Opening the journeys" /> : <><section><h3>Week by week</h3><Bars weeks={d.weeks} first={d.from} began={d.began?.week} /></section>
      <section><h3>Three journeys that are typical</h3><div className="strips">{d.examples.map((j, i) => <Strip key={i} j={j} />)}</div></section>
      {d.words.length > 0 && <Words d={d} health={health} />}<Waiting desk={desk} group={d.group} /></>}</article>;
}
function Words({ d, health }: { d: Detail; health: ViewProps['health'] }) {
  const [sum, setSum] = useState<Voices | null>(null), [busy, setBusy] = useState(false), [problem, setProblem] = useState('');
  useEffect(() => { setSum(null); setProblem(''); }, [d.id]);
  const read = async () => { setBusy(true); setProblem(''); try { setSum(await post<Voices>('voices', { title: d.title, texts: d.words.slice(0, 40) })); } catch (e) { setProblem(e instanceof Error ? e.message : 'The AI did not answer.'); } finally { setBusy(false); } };
  return <section><h3>In their own words</h3><ul className="words-said">{d.words.slice(0, 6).map((w) => <li key={w}>{w}</li>)}</ul>
    {sum && <div className="summed" role="status"><h4>What they have in common</h4><ul>{sum.themes.map((t) => <li key={t.quote}><strong>{t.text}</strong><q>{t.quote}</q></li>)}</ul>{sum.ask.length > 0 && <><h4>Questions for your own team</h4><ul className="plain">{sum.ask.map((q) => <li key={q}>{q}</li>)}</ul></>}<p className="fine">Written by AI. Every point quotes a real message{sum.removed > 0 && `, and ${sum.removed} that did not were removed`}.</p></div>}
    {problem && <p className="alert" role="alert"><Icon name="warn" />{problem}</p>}
    {health.ai && d.words.length >= 3 && !sum && <><button type="button" className="btn" disabled={busy} onClick={() => void read()}><Icon name="spark" />{busy ? 'Reading the messages' : 'Sum up with AI'}</button><p className="fine">Sends {Math.min(40, d.words.length)} messages to {health.model}, with recognizable personal details hidden. {health.free && FREE_PLAN}</p></>}</section>;
}
function Waiting({ desk, group }: { desk: ViewProps['desk']; group: object }) {
  const [open, setOpen] = useState(false), { data } = useAnswer<Journey[]>(desk, 'longest', open ? { group } : null);
  return <details className="more" onToggle={(e) => setOpen(e.currentTarget.open)}><summary>Who should we call back?</summary>{!data ? <Loading text="Looking for them" /> : data.length ? <div className="table-wrap"><table><thead><tr><th scope="col">Customer</th><th scope="col">Tries</th><th scope="col">Last contact</th><th scope="col">Last channel</th></tr></thead><tbody>{data.map((j, i) => <tr key={i}><th scope="row">{j.customer}</th><td>{j.contacts.length}</td><td>{longDay(j.contacts.at(-1)!.time.slice(0, 10))}</td><td>{j.contacts.at(-1)!.name}</td></tr>)}</tbody></table><p className="fine">Came back at least once, and still not solved.</p></div> : <p className="soft">Nobody in this group came back and is still waiting.</p>}</details>;
}
