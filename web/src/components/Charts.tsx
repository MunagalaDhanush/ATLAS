import { useState } from 'react';
import type { Check, Measure } from '../lib/types.ts';
import { addDays, in100, percent, shortDay } from '../lib/words.ts';
import { useWidth } from './ui.tsx';

/** How often a group gets stuck, how sure that is, and what is usual. */
export const Rate = ({ rate, low, high, usual, label }: { rate: number; low: number; high: number; usual: number; label?: boolean }) => <div className="rate" role="img" aria-label={`${in100(rate)} got stuck, between ${in100(low)} and ${in100(high)}. Usually ${in100(usual)}.`}><i style={{ width: percent(rate) }} /><s style={{ left: `${low * 100}%`, width: `${(high - low) * 100}%` }} /><u style={{ left: `${usual * 100}%` }}>{label && <span>usually {Math.round(usual * 100)}</span>}</u></div>;
const nice = (max: number) => { const raw = max / 4, p = 10 ** Math.floor(Math.log10(raw)), m = raw / p; return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * p; };
const format = (v: number, kind: string) => (kind === 'share' ? percent(v) : v.toFixed(kind === 'count' ? 0 : v < 10 ? 2 : 1));

/** One weekly measure with its band of usual ups and downs. */
export function Weeks({ m, height = 280, mark }: { m: Measure; height?: number; mark?: { week: string; name: string } }) {
  const [box, w] = useWidth(), [at, setAt] = useState<number | null>(null), rows = m.weeks.filter((r) => r.value !== null), L = 46, R = 14, T = 20, B = 30, n = m.weeks.length + (m.next ? 1 : 0);
  if (!rows.length) return null;
  const top = Math.max(...rows.map((r) => Math.max(r.value!, r.high ?? 0)), m.next?.high ?? 0) * 1.06, bottom = m.kind === 'share' ? 0 : Math.max(0, Math.min(...rows.map((r) => Math.min(r.value!, r.low ?? r.value!))) - 0.15), step = nice(top - bottom), x = (i: number) => L + ((w - L - R) * (i + 0.5)) / n, y = (v: number) => T + (height - T - B) * (1 - (v - bottom) / (top - bottom || 1));
  const line = (f: (r: Measure['weeks'][number]) => number) => m.weeks.map((r, i) => (r.value === null ? '' : `${x(i).toFixed(1)},${y(f(r)).toFixed(1)}`)).filter(Boolean), odd = new Set(m.signals.flatMap((s) => Array.from({ length: s.to - s.from + 1 }, (_, i) => s.from + i))), show = at === null ? null : m.weeks[at], each = Math.max(1, Math.ceil(n / Math.max(2, w / 84))), ticks: number[] = []; for (let v = Math.ceil(bottom / step) * step; v <= top + 1e-9; v += step) ticks.push(v);
  const cut = mark ? m.weeks.findIndex((r) => r.week >= mark.week) : -1;
  return <div className="chart" ref={box}>{w > 0 && <svg width={w} height={height} role="img" aria-label={`${m.name}, week by week. A table with the same numbers follows.`} onPointerMove={(e) => { const i = Math.round(((e.clientX - e.currentTarget.getBoundingClientRect().left - L) / (w - L - R)) * n - 0.5); setAt(i >= 0 && i < m.weeks.length ? i : null); }} onPointerLeave={() => setAt(null)}>
    {ticks.map((v) => <g key={v} className="grid"><path d={`M${L} ${y(v)}H${w - R}`} /><text x={L - 8} y={y(v) + 4} textAnchor="end">{format(v, m.kind)}</text></g>)}
    {rows[0].low !== undefined && <path className="band" d={`M${line((r) => r.high!).join('L')}L${line((r) => r.low!).reverse().join('L')}Z`} />}
    {m.mid !== undefined && <path className="mid" d={`M${x(0)} ${y(m.mid)}H${x(m.weeks.length - 1)}`} />}
    {cut > 0 && <g className="cut"><path d={`M${(x(cut) + x(cut - 1)) / 2} ${T - 6}V${height - B}`} /><text x={(x(cut) + x(cut - 1)) / 2} y={T - 8} dx={cut > n / 2 ? -6 : 6} textAnchor={cut > n / 2 ? 'end' : 'start'}>{mark!.name}</text></g>}
    <path className="value" d={`M${line((r) => r.value!).join('L')}`} />
    {m.weeks.map((r, i) => r.value !== null && (odd.has(i) || i === at) && <circle key={r.week} cx={x(i)} cy={y(r.value)} r={i === at ? 6 : 5} className={odd.has(i) ? (m.signals.find((s) => i >= s.from && i <= s.to)!.bad ? 'dot bad' : 'dot good') : 'dot'} />)}
    {m.next && <g className="next"><path d={`M${x(n - 1)} ${y(m.next.high)}V${y(Math.max(bottom, m.next.low))}`} /><circle cx={x(n - 1)} cy={y(m.next.value)} r="4.500" /><text x={x(n - 1)} y={height - 9} textAnchor="middle" dx={-8}>Next</text></g>}
    {m.weeks.map((r, i) => i % each === 0 && x(i) < x(n - 1) - 44 && <text key={r.week} className="tick" x={x(i)} y={height - 9} textAnchor="middle">{shortDay(r.week)}</text>)}
    {at !== null && <path className="hair" d={`M${x(at)} ${T}V${height - B}`} />}</svg>}
    {show && show.value !== null && <div className="tip" style={{ left: Math.min(Math.max(x(at!), 92), w - 92) }}><b>{format(show.value, m.kind)}</b><span>Week of {shortDay(show.week)}</span><span>{show.n} {m.id === 'score' ? 'answers' : 'journeys'}</span>{show.low !== undefined && <span>Usual: {format(show.low, m.kind)} to {format(show.high!, m.kind)}</span>}</div>}</div>;
}
export const WeeksTable = ({ m }: { m: Measure }) => <details className="more"><summary>Show as a table</summary><div className="table-wrap"><table><thead><tr><th scope="col">Week of</th><th scope="col" className="num">{m.name}</th><th scope="col" className="num">Usual range</th><th scope="col" className="num">Count</th></tr></thead><tbody>{m.weeks.map((r) => <tr key={r.week}><th scope="row">{shortDay(r.week)}</th><td className="num">{r.value === null ? 'None' : format(r.value, m.kind)}</td><td className="num">{r.low === undefined ? 'Too few' : `${format(r.low, m.kind)} to ${format(r.high!, m.kind)}`}</td><td className="num">{r.n}</td></tr>)}</tbody></table></div></details>;

/** All journeys of a group per week, and the ones that got stuck. */
export function Bars({ weeks, first, began }: { weeks: [number, number][]; first: string; began?: string }) {
  const [box, w] = useWidth(), [at, setAt] = useState<number | null>(null), H = 170, L = 34, T = 22, B = 28, top = Math.max(4, ...weeks.map(([n]) => n)), step = Math.max(1, Math.round(nice(top))), bw = (w - L) / weeks.length, y = (v: number) => T + (H - T - B) * (1 - v / top), day = (i: number) => addDays(first, i * 7), cut = began ? weeks.findIndex((_, i) => day(i) >= began) : -1, each = Math.max(1, Math.ceil(weeks.length / Math.max(2, w / 84)));
  return <div className="chart" ref={box}>{w > 0 && <svg width={w} height={H} role="img" aria-label={`Journeys per week, and how many got stuck: ${weeks.map(([n, s], i) => `${shortDay(day(i))} ${s} of ${n}`).join(', ')}`} onPointerMove={(e) => { const i = Math.floor((e.clientX - e.currentTarget.getBoundingClientRect().left - L) / bw); setAt(i >= 0 && i < weeks.length ? i : null); }} onPointerLeave={() => setAt(null)}>
    {Array.from({ length: Math.floor(top / step) + 1 }, (_, i) => i * step).map((v) => <g key={v} className="grid"><path d={`M${L} ${y(v)}H${w}`} /><text x={L - 8} y={y(v) + 4} textAnchor="end">{v}</text></g>)}
    {weeks.map(([n, s], i) => <g key={i} data-on={at === i} className="bar"><rect x={L + i * bw + 1} width={Math.max(1, bw - 2)} y={y(n)} height={y(s) - y(n) - (s ? 2 : 0) > 0 ? y(s) - y(n) - (s ? 2 : 0) : 0} rx="2" className="rest" /><rect x={L + i * bw + 1} width={Math.max(1, bw - 2)} y={y(s)} height={y(0) - y(s)} rx="2" className="stuck" />{i % each === 0 && <text x={L + (i + 0.5) * bw} y={H - 9} textAnchor={i === 0 ? 'start' : 'middle'} dx={i === 0 ? -bw / 2 : 0} className="tick">{shortDay(day(i))}</text>}</g>)}
    {cut > 0 && <g className="cut"><path d={`M${L + cut * bw} ${T - 8}V${H - B}`} /><text x={L + cut * bw + (cut > weeks.length / 2 ? -6 : 6)} y={T - 9} textAnchor={cut > weeks.length / 2 ? 'end' : 'start'}>Got worse</text></g>}</svg>}
    {at !== null && <div className="tip" style={{ left: Math.min(Math.max(L + (at + 0.5) * bw, 80), w - 80) }}><b>{weeks[at][1]} of {weeks[at][0]}</b><span>got stuck</span><span>Week of {shortDay(day(at))}</span></div>}
    <p className="legend"><span><i className="stuck" />Got stuck</span><span><i className="rest" />Solved the first time</span></p></div>;
}

/** Before and after: customers who got the change, and similar ones who did not. */
export function Compare({ check, date }: { check: Check; date: string }) {
  const [box, w] = useWidth(), [at, setAt] = useState<number | null>(null), ps = check.points, H = 300, L = 46, T = 26, B = 30, tight = w < 560, R = tight ? 14 : 150, top = Math.min(1, Math.max(0.2, ...ps.flatMap((p) => [p.got, p.others])) * 1.1), step = nice(top), first = ps.findIndex((p) => p.after), x = (i: number) => L + ((w - L - R) * (i + 0.5)) / ps.length, y = (v: number) => T + (H - T - B) * (1 - v / top);
  if (ps.length < 2) return null;
  const run = (after: boolean) => ps.map((p, i) => [p, i] as const).filter(([p]) => p.after === after), mean = (k: 'got' | 'others', after: boolean) => { const r = run(after); return r.reduce((a, [p]) => a + p[k], 0) / (r.length || 1); }, each = Math.max(1, Math.ceil(ps.length / Math.max(2, (w - R) / 84)));
  let g = y(ps.at(-1)!.got), o = y(ps.at(-1)!.others); if (Math.abs(g - o) < 40) { const m = (g + o) / 2, s = g <= o ? -1 : 1; g = m + s * 20; o = m - s * 20; }
  return <div className="chart" ref={box}>{w > 0 && <svg width={w} height={H} role="img" aria-label={`Share of customers who got stuck. With the change: ${in100(mean('got', false))} before and ${in100(mean('got', true))} after. The others: ${in100(mean('others', false))} before and ${in100(mean('others', true))} after.`} onPointerMove={(e) => { const i = Math.round(((e.clientX - e.currentTarget.getBoundingClientRect().left - L) / (w - L - R)) * ps.length - 0.5); setAt(i >= 0 && i < ps.length ? i : null); }} onPointerLeave={() => setAt(null)}>
    {Array.from({ length: Math.floor(top / step + 1e-9) + 1 }, (_, i) => i * step).map((v) => <g key={v} className="grid"><path d={`M${L} ${y(v)}H${w - R}`} /><text x={L - 8} y={y(v) + 4} textAnchor="end">{percent(v)}</text></g>)}
    {first > 0 && <g className="cut"><path d={`M${(x(first) + x(first - 1)) / 2} ${T - 10}V${H - B}`} /><text x={(x(first) + x(first - 1)) / 2 + 6} y={T - 12}>Change on {shortDay(date)}</text></g>}
    {(['others', 'got'] as const).map((k) => <g key={k} className={`side ${k}`}>{[false, true].map((after) => { const r = run(after); return r.length > 1 && <path key={String(after)} className="average" d={`M${x(r[0][1])} ${y(mean(k, after))}H${x(r.at(-1)![1])}`} />; })}<path className="run" d={`M${ps.map((p, i) => `${x(i)} ${y(p[k])}`).join('L')}`} />{at !== null && <circle cx={x(at)} cy={y(ps[at][k])} r="5" />}</g>)}
    {!tight && <><text className="end got" x={x(ps.length - 1) + 12} y={g - 3}><tspan>{check.who}</tspan><tspan x={x(ps.length - 1) + 12} dy="16" className="soft">got the change</tspan></text><text className="end others" x={x(ps.length - 1) + 12} y={o - 3}><tspan>The others</tspan><tspan x={x(ps.length - 1) + 12} dy="16" className="soft">did not</tspan></text></>}
    {ps.map((p, i) => i % each === 0 && <text key={p.week} className="tick" x={x(i)} y={H - 9} textAnchor="middle">{shortDay(p.week)}</text>)}</svg>}
    {at !== null && <div className="tip" style={{ left: Math.min(Math.max(x(at), 96), w - 96) }}><b>{percent(ps[at].got)} and {percent(ps[at].others)}</b><span>{check.who}: {ps[at].n} journeys</span><span>The others: {ps[at].m}</span><span>From {shortDay(ps[at].week)}{ps[at].weeks > 1 ? `, ${ps[at].weeks} weeks` : ''}</span></div>}
    <p className="legend lines"><span><i className="got" />{check.who}, got the change</span><span><i className="others" />The others, did not</span><span><i className="average" />Average</span></p></div>;
}
