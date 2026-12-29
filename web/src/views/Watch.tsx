import { useEffect, useState } from 'react';
import type { ViewProps } from '../App.tsx';
import { Weeks, WeeksTable } from '../components/Charts.tsx';
import { Icon, Loading } from '../components/ui.tsx';
import { useAnswer } from '../lib/desk.ts';
import type { Measure, Watch } from '../lib/types.ts';
import { longDay, many, percent } from '../lib/words.ts';

const STATE = { few: ['Too few', 'flat'], steady: ['Steady', 'flat'], odd: ['One odd week', 'warn'], worse: ['Getting worse', 'warn'], better: ['Getting better', 'check'] } as const;
const value = (m: Measure, v: number) => (m.kind === 'share' ? percent(v) : v.toFixed(m.id === 'score' ? 1 : 2));
const HELP: Record<string, string> = { stuck: 'The customer had to come back, or left without a solution.', never: 'The last contact ended without a solution.', switched: 'The customer started in one channel and had to use another.', false_solved: 'Someone closed it as solved, and the same customer came back about it.', contacts: 'How many tries it takes on average.', score: 'The average answer in your survey.' };
export function WatchView({ desk, o, item, look, go }: ViewProps) {
  const p = o.problems.find((x) => x.id === item), { data, stale } = useAnswer<Watch>(desk, 'watch', { group: p?.group ?? null }), [id, setId] = useState('stuck'), m = data?.measures.find((x) => x.id === id) ?? data?.measures[0];
  useEffect(() => { if (data) look({ worse: data.measures.filter((x) => x.state === 'worse').map((x) => x.name), group: p?.id }); }, [data, p?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!data || !m) return <Loading text="Going through the weeks" />;
  return <div data-stale={stale}><section className="panel pad watch-top"><label className="field">Show<select value={p?.id ?? ''} onChange={(e) => go('watch', e.target.value || undefined)}><option value="">All customers</option>{o.problems.map((x) => <option key={x.id} value={x.id}>{x.title}</option>)}</select></label><p className="soft">{many(data.weeks, 'full week')}, {many(data.journeys, 'journey')}. The latest days are left out until their customers have had time to come back.</p></section>
    <div className="watch"><div className="measures" role="group" aria-label="What to watch">{data.measures.map((x) => <button key={x.id} type="button" aria-pressed={x.id === m.id} data-state={x.state} onClick={() => setId(x.id)}><strong>{x.name}</strong><span className="state"><Icon name={STATE[x.state][1]} size={15} />{STATE[x.state][0]}</span>{x.now !== undefined && <em>{value(x, x.now)}</em>}</button>)}</div>
      <section className="panel pad"><h2>{m.name}</h2><p className="under">{HELP[m.id]}</p><Weeks m={m} />
        {m.state === 'few' ? <p>There are too few {m.id === 'score' ? 'answers' : 'journeys'} in some weeks to say what is usual.</p> : <><ul className="signals">{m.signals.length ? m.signals.map((s) => <li key={s.from} data-bad={s.bad}><Icon name={s.bad ? 'warn' : 'check'} size={17} /><span><strong>{longDay(s.week)}</strong>: {s.why === 'row' ? `${s.weeks} weeks in a row ${s.up ? 'above' : 'below'} the usual level.` : `${s.weeks > 1 ? `${s.weeks} weeks` : 'one week'} ${s.up ? 'above' : 'below'} the usual range.`}</span></li>) : <li><Icon name="check" size={17} /><span>No week was unusual. The ups and downs you see are normal.</span></li>}</ul>
          {m.next && <p className="fine">Next week: about {value(m, m.next.value)}, most likely between {value(m, Math.max(0, m.next.low))} and {value(m, m.next.high)}. Of three simple methods, “{m.next.way}” did best on past weeks. It was off by {m.kind === 'share' ? `${(m.next.miss * 100).toFixed(1)} in 100` : m.next.miss.toFixed(2)} on average.</p>}</>}<WeeksTable m={m} /></section></div></div>;
}
