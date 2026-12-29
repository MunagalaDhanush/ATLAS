import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import { FREE_PLAN, post, type Health, type Said } from '../lib/api.ts';
import { ask } from '../lib/engine.ts';
import type { Advice } from '../lib/types.ts';
import { Grow, Icon } from './ui.tsx';

const Figure = lazy(() => import('../vendor/particle-agent/ParticleAgent.tsx').then((m) => ({ default: m.ParticleAgent })));
const DRAWS = (() => { try { const gl = document.createElement('canvas').getContext('webgl'); gl?.getExtension('WEBGL_lose_context')?.loseContext(); return !!gl; } catch { return false; } })();
type Entry = { q: string; a?: string[]; ai?: boolean; note?: string };
const PLACES: Record<string, string> = { home: 'Ready', map: 'Following the lines', problems: 'Looking into this', plan: 'Counting with you', proof: 'Comparing fairly', watch: 'Keeping watch', share: 'Packing up' };
export const Orb = ({ n, large }: { n: number; large?: boolean }) => <span className={`orb${large ? ' large' : ''}`} aria-hidden="true">{Array.from({ length: n }, (_, i) => <i key={i} style={{ ['--i' as string]: i }} />)}</span>;

/** The companion. It follows the work, says what matters, and answers from the results themselves. */
export function Companion({ place, id, seen, tick, busy: working, health, leaving, onGo, onClose }: { place: string; id?: string; seen: object; tick: string; busy: boolean; health: Health; leaving: boolean; onGo(v: string, item?: string): void; onClose(): void }) {
  const [advice, setAdvice] = useState<Advice | null>(null), [log, setLog] = useState<Entry[]>([]), [text, setText] = useState(''), [busy, setBusy] = useState(false), [talk, setTalk] = useState(false), [fresh, setFresh] = useState(true), end = useRef<HTMLDivElement>(null), key = JSON.stringify(seen);
  useEffect(() => { let on = true; const t = setTimeout(() => void ask<Advice>('advise', { place, id, seen: JSON.parse(key) }).then((a) => { if (on) setAdvice(a); }, () => {}), 250); return () => { on = false; clearTimeout(t); }; }, [place, id, key, tick]);
  useEffect(() => { setTalk(true); const t = setTimeout(() => setTalk(false), 2000); return () => clearTimeout(t); }, [advice?.say, log.length]);
  useEffect(() => { const t = setTimeout(() => setFresh(false), 1000); return () => clearTimeout(t); }, []);
  useEffect(() => { setLog([]); }, [place]);
  useEffect(() => { if (log.length) end.current?.scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); }, [log.length, busy]);
  async function put(raw: string) {
    const q = raw.trim().slice(0, 400); if (q.length < 2 || busy) return;
    setText(''); setBusy(true); setLog((l) => [...l, { q }]); const last = (e: Entry) => setLog((l) => [...l.slice(0, -1), e]);
    try {
      const mine = await ask<{ text: string[]; sure: boolean }>('reply', { question: q, place, id });
      if (mine.sure || !health.ai) { last({ q, a: mine.text }); return; }
      try {
        const facts = place === 'home' ? [] : await ask<string[]>('facts', { id });
        const a = await post<Said>('ask', { question: q, place, facts, history: log.filter((e) => e.a).slice(-3).map((e) => ({ question: e.q, answer: e.a!.join(' ').slice(0, 1500) })) });
        last(a.parts.length ? { q, ai: true, a: a.parts.map((p) => p.text) } : { q, a: ['The data does not answer that.', ...(a.next[0] ? [`You could ask: ${a.next[0]}`] : [])] });
      } catch (e) { last({ q, a: mine.text, note: e instanceof Error ? e.message : 'The AI did not answer.' }); }
    } catch (e) { last({ q, a: [e instanceof Error ? e.message : 'I could not answer that.'] }); } finally { setBusy(false); }
  }
  const asked = new Set(log.map((e) => e.q)), asks = (advice?.asks ?? []).filter((q) => !asked.has(q)).slice(0, log.length ? 2 : 4), say = working ? 'I am joining the contacts of each customer. This takes a few seconds.' : advice?.say ?? 'I join every contact a customer made into one journey, and show you where people get stuck.';
  const mood = leaving || fresh ? 'streaming' : busy || working ? 'thinking' : text ? 'listening' : talk ? 'speaking' : advice?.mood ?? 'idle';
  return <aside className="companion" aria-label="Companion" data-leaving={leaving}>
    <div className="stage-top"><div className="agent" aria-hidden="true">{DRAWS ? <Suspense fallback={null}><Figure state={mood as 'idle'} className="agent-root" /></Suspense> : <Orb n={60} large />}</div><span className="status"><i data-busy={busy || working} />{busy ? 'Thinking' : PLACES[place] ?? 'Ready'}</span><button type="button" className="round on-dark" aria-label="Send the companion away" onClick={onClose}><Icon name="close" /></button></div>
    <div className="talk" tabIndex={0} role="region" aria-label="What the companion says"><p className="says" aria-live="polite" key={say}>{say}</p>
      {!working && !!advice?.tips.length && <ul className="tips">{advice.tips.map((t) => <li key={t.text}><strong>{t.text}</strong>{t.why && <span>{t.why}</span>}{t.button && <button type="button" className="btn small" onClick={() => onGo(t.go, t.item || undefined)}>{t.button}</button>}</li>)}</ul>}
      <div role="log" aria-live="polite" className="log">{log.map((e, i) => <div key={i} className="turn"><p className="asked">{e.q}</p>{e.note && <p className="fine">{e.note}</p>}{e.a && <div className="answer">{e.a.map((x, k) => <p key={k}>{x}</p>)}{e.ai && <p className="fine">Written by AI from your results. Each statement was matched to its source.</p>}</div>}</div>)}{busy && <p className="fine">Looking through the results</p>}<div ref={end} /></div></div>
    <div className="ask">{asks.length > 0 && <ul aria-label="Questions you may want to ask now">{asks.map((q) => <li key={q}><button type="button" onClick={() => void put(q)}>{q}</button></li>)}</ul>}
      <form onSubmit={(e) => { e.preventDefault(); void put(text); }}><Grow label="Ask the companion" placeholder="Ask about this" value={text} onChange={setText} onEnter={() => void put(text)} /><button className="btn solid" disabled={busy || text.trim().length < 2}>Ask</button></form>
      <p className="fine">{health.ai ? `Open questions go to ${health.model}, with your totals but no customer numbers and no messages. ${health.free ? FREE_PLAN : ''}` : 'Answers come from your own results. Nothing leaves this browser.'}</p></div>
  </aside>;
}
