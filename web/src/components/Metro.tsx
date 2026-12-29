import { useMemo, useState } from 'react';
import type { MapData } from '../lib/types.ts';
import { many, percent, whole } from '../lib/words.ts';
import { Channel, hue, Icon, useWidth } from './ui.tsx';

const STEP = ['First contact', 'Second', 'Third', 'Fourth or more'];
type Spot = { step: number; channel: string } | null;
/** The metro map. Every channel is a line, every contact is a stop, and the width shows how many customers ride on.
 *  On a phone the same map runs from top to bottom. */
export function Metro({ data }: { data: MapData }) {
  const [box, width] = useWidth(), [on, setOn] = useState<Spot>(null), tall = width > 0 && width < 640;
  const map = useMemo(() => {
    if (!width) return null;
    const n = data.channels.length, along0 = tall ? 104 : 126, across0 = tall ? 34 : 66, along = (tall ? 640 : width) - along0 - (tall ? 46 : 54), gap = tall ? (width - 68) / Math.max(1, n - 1) : 104;
    const x = (s: number) => along0 + (along * s) / 3, y = (c: number) => across0 + c * gap, index = Object.fromEntries(data.channels.map((c, i) => [c.id, i]));
    const biggest = Math.max(1, ...data.stations.map((s) => Math.max(data.lines.filter((l) => l.step === s.step && l.from === s.channel).reduce((a, l) => a + l.count, 0), data.lines.filter((l) => l.step === s.step - 1 && l.to === s.channel).reduce((a, l) => a + l.count, 0))));
    const k = Math.min(tall ? 38 : 58, gap * 0.56) / biggest, size = (c: number) => Math.max(1.5, c * k), offset = new Map<string, number>();
    // Lines leave and arrive side by side, in the order of where they go, so they do not cross at the station.
    for (const s of data.stations) for (const way of ['out', 'in'] as const) {
      const mine = data.lines.filter((l) => (way === 'out' ? l.step === s.step && l.from === s.channel : l.step === s.step - 1 && l.to === s.channel)).sort((a, b) => (way === 'out' ? index[a.to] - index[b.to] : index[a.from] - index[b.from]));
      let at = -mine.reduce((a, l) => a + size(l.count), 0) / 2; for (const l of mine) { offset.set(`${way}|${l.step}|${l.from}|${l.to}`, at + size(l.count) / 2); at += size(l.count); }
    }
    const lines = data.lines.filter((l) => l.step < 3).map((l) => {
      const id = `${l.step}|${l.from}|${l.to}`, a = x(l.step), b = x(l.step + 1), p = y(index[l.from]) + offset.get(`out|${id}`)!, q = y(index[l.to]) + offset.get(`in|${id}`)!;
      // Metro lines run straight, turn at 45 degrees, and run straight again. Each target turns at its own place.
      const d = Math.abs(q - p), room = b - a, turn = Math.min(d, room * 0.62), start = a + (room - turn) * (0.34 + 0.32 * (index[l.to] / Math.max(1, n - 1))), r = Math.min(12, turn / 3);
      const at = (u: number, v: number) => (tall ? `${v.toFixed(1)} ${u.toFixed(1)}` : `${u.toFixed(1)} ${v.toFixed(1)}`), sign = Math.sign(q - p), rise = turn ? d / turn : 0;
      const path = l.from === l.to ? `M${at(a, p)}C${at((a + b) / 2, p)} ${at((a + b) / 2, q)} ${at(b, q)}` : d < 1 ? `M${at(a, p)}L${at(b, q)}` : `M${at(a, p)}L${at(start - r, p)}Q${at(start, p)} ${at(start + r, p + sign * r * rise)}L${at(start + turn - r, q - sign * r * rise)}Q${at(start + turn, q)} ${at(start + turn + r, q)}L${at(b, q)}`;
      return { ...l, id, path, size: size(l.count) };
    });
    const stations = data.stations.map((s) => { const out = data.lines.filter((l) => l.step === s.step && l.from === s.channel).reduce((a, l) => a + size(l.count), 0), into = data.lines.filter((l) => l.step === s.step - 1 && l.to === s.channel).reduce((a, l) => a + size(l.count), 0); return { ...s, u: x(s.step), v: y(index[s.channel]), long: Math.max(24, out + 10, into + 10) }; });
    return { lines: lines.sort((a, b) => b.count - a.count), stations, x, y, w: width, h: tall ? 640 : across0 + (n - 1) * gap + 62 };
  }, [data, width, tall]);
  const pick = on && data.stations.find((s) => s.step === on.step && s.channel === on.channel), name = (id: string) => data.channels.find((c) => c.id === id)?.name ?? id;
  const next = pick ? data.lines.filter((l) => l.step === pick.step && l.from === pick.channel) : [], back = next.reduce((a, l) => a + l.count, 0);
  return <div className="metro" ref={box} onPointerLeave={() => setOn(null)}>
    {map && <svg width={map.w} height={map.h} viewBox={`0 0 ${map.w} ${map.h}`} role="group" aria-label="Map of how customers move between channels" data-tall={tall}>
      {data.channels.map((c, i) => tall ? <g key={c.id} className="line-name"><foreignObject x={map.y(i) - 34} y={0} width="68" height="46"><span className="stop-sign" style={{ ['--c' as string]: hue(c.id) }}><Icon name={c.id} size={15} /><b>{c.name}</b></span></foreignObject></g> : <foreignObject key={c.id} x={0} y={map.y(i) - 16} width="108" height="32"><Channel id={c.id} name={c.name} /></foreignObject>)}
      {!tall && STEP.map((s, i) => <text key={s} x={map.x(i)} y={20} textAnchor={i === 3 ? 'end' : 'middle'} dx={i === 3 ? 44 : 0} className="step-name">{s}<tspan className="count" dx="6">{whole(data.steps[i])}</tspan></text>)}
      <g className="lines">{map.lines.map((l, i) => { const lit = !on || (on.step === l.step && on.channel === l.from) || (on.step === l.step + 1 && on.channel === l.to); return <g key={l.id} data-lit={lit}><path d={l.path} fill="none" stroke={hue(l.from)} strokeWidth={l.size} strokeLinejoin="round" />{i < 9 && l.size > 4 && <path d={l.path} className="riders" fill="none" strokeWidth={Math.min(4.500, l.size * 0.5)} strokeDasharray={`0 ${tall ? 26 : 34}`} strokeLinecap="round" style={{ animationDelay: `${-i * 0.7}s` }} />}</g>; })}</g>
      {map.stations.map((s) => { const cx = tall ? s.v : s.u, cy = tall ? s.u : s.v, wide = tall ? s.long : 22, high = tall ? 22 : s.long, going = 1 - (s.solved + s.gave_up) / s.count, here = on?.step === s.step && on.channel === s.channel;
        return <g key={`${s.step}|${s.channel}`} className="station" data-on={here} tabIndex={0} role="img" aria-label={`${name(s.channel)}, ${STEP[s.step].toLowerCase()}: ${many(s.count, 'customer')}. ${whole(s.solved)} solved, ${whole(s.gave_up)} gave up${s.step < 3 ? `, ${percent(going)} came back` : ''}.`} onFocus={() => setOn(s)} onBlur={() => setOn(null)} onPointerEnter={() => setOn(s)} onClick={() => setOn(s)}>
          <rect x={cx - wide / 2 - 12} y={cy - high / 2 - 12} width={wide + 24} height={high + 24} fill="transparent" /><rect x={cx - wide / 2} y={cy - high / 2} width={wide} height={high} rx="11" className="stop" />
          <text x={tall ? cx : cx} y={cy + high / 2 + 17} textAnchor="middle" className="station-count">{whole(s.count)}</text></g>; })}
      {tall && STEP.map((s, i) => <text key={s} x={map.w / 2} y={map.x(i) - 25} textAnchor="middle" className="step-name">{s}<tspan className="count" dx="6">{whole(data.steps[i])}</tspan></text>)}
    </svg>}
    <p className="metro-say" role="status">{pick ? <><strong>{name(pick.channel)}, {STEP[pick.step].toLowerCase()}.</strong> {many(pick.count, 'customer')}: {whole(pick.solved)} went home with a solution, {whole(pick.gave_up)} gave up{pick.step < 3 && back > 0 ? <>, and {whole(back)} had to go on, most often to {name(next.reduce((a, b) => (b.count > a.count ? b : a)).to).toLowerCase()}</> : null}.</> : <>Point at a station, or select it, to see what happened to its customers. The wider a line, the more customers had to travel on.</>}</p>
  </div>;
}
