import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { Companion, Orb } from './components/Companion.tsx';
import { Flight } from './components/Flight.tsx';
import { Footer, Logo, Steps, Theme } from './components/Frame.tsx';
import { Icon, Loading } from './components/ui.tsx';
import { health as findHealth, OFF, type Health } from './lib/api.ts';
import { useDesk, type Desk } from './lib/desk.ts';
import { engineReason, engineStage, onStage, startEngine } from './lib/engine.ts';
import { dropTable, keep, load, newId, putTable } from './lib/store.ts';
import type { Overview, View, Work } from './lib/types.ts';
import { Home } from './pages/Home.tsx';
import { Info } from './pages/Info.tsx';
import { MapView } from './views/Map.tsx';
import { PlanView } from './views/Plan.tsx';
import { ProblemsView } from './views/Problems.tsx';
import { ProofView } from './views/Proof.tsx';
import { ShareView } from './views/Share.tsx';
import { WatchView } from './views/Watch.tsx';

export type ViewProps = { desk: Desk; o: Overview; work: Work; item?: string; health: Health; change(part: Partial<Work>): void; look(seen: object): void; go(view: View, item?: string): void };
type Place = { page: 'home' } | { page: 'work'; id: string; view: View; item?: string } | { page: 'help'; topic: string };
const VIEWS = { map: MapView, problems: ProblemsView, plan: PlanView, proof: ProofView, watch: WatchView, share: ShareView };
const TITLES: Record<View, string> = { map: 'The whole journey', problems: 'Where customers get stuck', plan: 'What to fix first', proof: 'Did it work?', watch: 'Is anything changing?', share: 'Take it with you' };
const read = (): Place => { const [, a, b, c, d] = location.hash.split('/'); return a === 'work' && b ? { page: 'work', id: b, view: c in VIEWS ? (c as View) : 'map', item: d ? decodeURIComponent(d) : undefined } : a === 'help' ? { page: 'help', topic: b ?? 'faq' } : { page: 'home' }; };
const wide = () => innerWidth >= 1200, calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const LOADING = { off: 'Starting', python: 'Getting Python ready. The first time, this downloads about 5 MB.', engine: 'Setting up the engine', ready: 'Joining the contacts of each customer', failed: '' };
const SAMPLES: Record<string, string> = { bank: 'Harborline Bank', union: 'Small credit union' };

export function App() {
  const [place, setPlace] = useState<Place>(read), [works, setWorks] = useState<Work[]>(load), [health, setHealth] = useState<Health>(OFF), [seen, setSeen] = useState<object>({});
  const [theme, setTheme] = useState<'light' | 'dark'>(() => { try { const t = localStorage.getItem('atlas-theme'); if (t === 'light' || t === 'dark') return t; } catch { /* not allowed here */ } return matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'; }), dark = theme === 'dark';
  useEffect(() => { document.documentElement.dataset.look = theme; document.documentElement.style.colorScheme = theme; }, [theme]);
  const flip = () => setTheme((t) => { const n = t === 'dark' ? 'light' : 'dark'; try { localStorage.setItem('atlas-theme', n); } catch { /* not allowed here */ } return n; });
  useEffect(() => { void findHealth().then(setHealth); const f = () => setPlace(read()); addEventListener('hashchange', f); return () => removeEventListener('hashchange', f); }, []);
  // Python starts loading once the home page is quiet, so that the first look feels quick.
  useEffect(() => { const t = setTimeout(startEngine, place.page === 'work' ? 0 : 2500); return () => clearTimeout(t); }, [place.page]);
  const stage = useSyncExternalStore(onStage, engineStage);
  const change = useCallback((id: string, part: Partial<Work>) => setWorks((l) => l.map((w) => (w.id === id ? { ...w, ...part, changed: Date.now() } : w))), []);
  useEffect(() => { keep(works); }, [works]);
  const work = place.page === 'work' ? works.find((w) => w.id === place.id) ?? null : null, desk = useDesk(work, change), o = desk.view;
  const move = useCallback((hash: string) => { location.hash = hash; scrollTo({ top: 0 }); }, []);
  const go = useCallback((view: View, item?: string) => { if (!work) return; move(`/work/${work.id}/${view}${item ? `/${encodeURIComponent(item)}` : ''}`); requestAnimationFrame(() => document.getElementById('title')?.focus({ preventScroll: true })); }, [work?.id, move]); // eslint-disable-line react-hooks/exhaustive-deps
  const fresh = (part: Partial<Work>): Work => ({ id: newId(), name: 'My contacts', changed: Date.now(), choices: {}, budget: 10000, months: 12, ...part });
  const sample = (name: string, view: View = 'map', item?: string) => { let w = works.find((x) => x.sample === name); if (!w) { w = fresh({ name: SAMPLES[name], sample: name }); setWorks((l) => [w!, ...l]); } move(`/work/${w.id}/${view}${item ? `/${item}` : ''}`); };
  const start = async (x: { name: string; text: string; columns: Record<string, string>; keep: boolean }) => { const w = fresh({ name: x.name, columns: x.columns, kept: x.keep }); await putTable(w.id, x.text, x.keep); setWorks((l) => [w, ...l]); move(`/work/${w.id}/map`); };
  const look = useCallback((x: object) => setSeen((s) => (JSON.stringify(s) === JSON.stringify(x) ? s : x)), []);

  // The companion comes and goes as grains of light.
  const [here, setHere] = useState(false), [leaving, setLeaving] = useState(false), [flight, setFlight] = useState<{ from: DOMRect; to: DOMRect } | null>(null), call = useRef<HTMLButtonElement>(null), chosen = useRef(false);
  const corner = () => new DOMRect(innerWidth - 84, innerHeight - 84, 60, 60), panel = () => document.querySelector('.companion .stage-top')?.getBoundingClientRect() ?? new DOMRect(innerWidth - 360, 80, 340, 210);
  const come = () => { chosen.current = true; const from = call.current?.getBoundingClientRect() ?? corner(); setHere(true); if (!calm()) requestAnimationFrame(() => setFlight({ from, to: panel() })); };
  const leave = () => { chosen.current = true; if (calm()) { setHere(false); return; } setLeaving(true); setFlight({ from: panel(), to: corner() }); setTimeout(() => { setHere(false); setLeaving(false); requestAnimationFrame(() => call.current?.focus({ preventScroll: true })); }, 430); };
  useEffect(() => { if (place.page === 'work' && wide() && !chosen.current) setHere(true); if (place.page !== 'work' && !chosen.current) setHere(false); if (place.page === 'work' && !wide()) setHere(false); }, [place.page, place.page === 'work' && place.view]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { const k = (e: KeyboardEvent) => { if (e.key === 'Escape' && here && !wide() && !document.querySelector('dialog[open]')) leave(); }; addEventListener('keydown', k); return () => removeEventListener('keydown', k); });
  useEffect(() => { document.title = work ? `${work.name}, ATLAS` : 'ATLAS'; }, [work?.name]); // eslint-disable-line react-hooks/exhaustive-deps

  const view = place.page === 'work' ? place.view : 'map', View = VIEWS[view], help = (p: string) => move(`/help/${p}`), home = () => move('/');
  const guide = here && <Companion place={place.page === 'work' ? view : 'home'} id={place.page === 'work' && view === 'problems' && o ? place.item ?? o.problems[0]?.id : undefined} seen={seen} tick={String(desk.version)} busy={place.page === 'work' && !!work && !o && !desk.error && !desk.lost} health={health} leaving={leaving} onGo={(v, item) => go(v as View, item)} onClose={leave} />;
  return <div className={`app ${dark ? 'dark' : 'light'}`} data-page={place.page} data-guide={here && !leaving}>
    <a className="skip" href="#main" onClick={(e) => { e.preventDefault(); document.getElementById('main')?.focus(); }}>Skip to content</a>
    {place.page === 'work' ? <>
      <header className="top"><Logo onClick={home} />{work && <Steps view={view} count={o?.problems.length ?? 0} go={go} />}<div className="top-end"><Theme dark={dark} flip={flip} /></div></header>
      <div className="desk"><main id="main" tabIndex={-1}>{!work ? <section className="panel nothing"><h1>This work is not in this browser</h1><p>It may have been deleted, or it was made on another device.</p><button type="button" className="btn solid" onClick={home}>Go home</button></section> : <>
        <div className="title"><input className="name" aria-label="Name of this work" value={work.name} onChange={(e) => change(work.id, { name: e.target.value })} /><h1 id="title" tabIndex={-1}>{TITLES[view]}</h1></div>
        {stage === 'failed' ? <section className="panel nothing"><h2>Python could not start</h2><p>{engineReason()} Reload the page, or try a current version of Chrome, Edge, Firefox or Safari.</p><button type="button" className="btn solid" onClick={() => location.reload()}>Reload</button></section>
          : desk.lost ? <section className="panel nothing"><h2>The table is not here any more</h2><p>You chose not to keep it in this browser, or the browser deleted it. Your settings are still saved. Open the same file again from the home page.</p><button type="button" className="btn solid" onClick={home}>Go home</button></section>
          : !o ? (desk.error ? <section className="panel nothing"><h2>This table could not be used</h2><p>{desk.error}</p><button type="button" className="btn solid" onClick={home}>Try another file</button></section> : <Loading text={LOADING[stage]} />)
          : <div className="page">{desk.error && <p className="alert" role="alert"><Icon name="warn" />{desk.error}</p>}<View key={view === 'map' || view === 'proof' ? `${view}${place.item ?? ''}` : view} desk={desk} o={o} work={work} item={place.item} health={health} change={(part) => change(work.id, part)} look={look} go={go} /></div>}</>}
        <Footer onPage={help} onHome={home} /></main>{guide}</div></>
    : place.page === 'help' ? <><header className="top"><Logo onClick={home} /><div className="top-end"><Theme dark={dark} flip={flip} /></div></header><main id="main" tabIndex={-1}><Info topic={place.topic} onPage={help} onSample={sample} health={health} /></main><Footer big onPage={help} onHome={home} /></>
    : <><Home dark={dark} flip={flip} work={works} onSample={sample} onStart={start} onReopen={(w) => move(`/work/${w.id}/map`)} onDelete={(id) => { void dropTable(id); setWorks((l) => l.filter((w) => w.id !== id)); }} onPage={help} /><Footer big onPage={help} onHome={home} />{here && <div className="floating">{guide}</div>}</>}
    {!here && place.page !== 'help' && <button type="button" className="call" ref={call} onClick={come} aria-label="Call the companion"><Orb n={26} /></button>}
    {flight && <Flight from={flight.from} to={flight.to} onDone={() => setFlight(null)} />}
  </div>;
}
