import { lazy, Suspense } from 'react';
import { Logo, Theme } from '../components/Frame.tsx';
import { Lesson } from '../components/Lesson.tsx';
import { Open } from '../components/Open.tsx';
import { Roles } from '../components/Roles.tsx';
import { Channel, Icon, Mark, Sure } from '../components/ui.tsx';
import { draws } from '../lib/draws.ts';
import type { View, Work } from '../lib/types.ts';

const Network = lazy(() => import('../three/Network.tsx').then((m) => ({ default: m.Network })));
const LINES = [['phone', 'Phone'], ['branch', 'Branch'], ['website', 'Website'], ['app', 'App']];
const ASKS: { view: View; item?: string; ask: string; answer: string; from: string }[] = [
  { view: 'problems', item: 'p1', ask: 'Where do customers get stuck?', answer: '57 in 100', from: 'customers who are locked out get stuck. Usually it is 25.' },
  { view: 'problems', item: 'p2', ask: 'Since when?', answer: 'August 31', from: 'is when payments in the app went from 34 to 86 in 100 stuck.' },
  { view: 'plan', ask: 'What should we fix first?', answer: '$850', from: 'a month goes into extra contacts for one problem alone.' },
  { view: 'proof', ask: 'Did it work?', answer: '33 fewer', from: 'in 100 got stuck where a trial ran, compared with everyone else.' },
];
export function Home({ dark, flip, work, onSample, onStart, onReopen, onDelete, onPage }: { dark: boolean; flip(): void; work: Work[]; onSample(id: string, view?: View, item?: string): void; onStart(x: { name: string; text: string; columns: Record<string, string>; keep: boolean }): Promise<void>; onReopen(w: Work): void; onDelete(id: string): void; onPage(p: string): void }) {
  const jump = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  return <><section className="hero" aria-label="Introduction"><header className="top on-hero"><Logo onClick={() => scrollTo({ top: 0 })} /><nav aria-label="Page"><button type="button" onClick={() => jump('open')}>Open data</button><button type="button" onClick={() => onPage('guide')}>How to use it</button><button type="button" onClick={() => onPage('work')}>At work</button><button type="button" onClick={() => onPage('accuracy')}>Accuracy</button><button type="button" onClick={() => onPage('faq')}>Questions</button></nav><div className="top-end"><Theme dark={dark} flip={flip} /></div></header>
    {draws ? <Suspense fallback={null}><Network dark={dark} /></Suspense> : <span className="flat-mark" aria-hidden="true"><Mark size={440} /></span>}
    <div className="hero-words"><h1>Find where your customers get stuck</h1><p>ATLAS joins calls, branch visits, website and app contacts into one journey per customer. It shows what to fix first, and whether the fix worked.</p><div className="row"><button type="button" className="btn solid big" onClick={() => onSample('bank')}>Open a sample bank</button><button type="button" className="btn big" onClick={() => jump('open')}>Use my own data</button></div></div>
    <div className="hero-key">{LINES.map(([id, name]) => <Channel key={id} id={id} name={name} />)}{draws && <span className="guest"><i />One customer, four tries</span>}</div></section>
    <main id="main" tabIndex={-1} className="home">
      <section className="lesson-part"><h2>Four good reports can hide one bad week</h2><Lesson /></section>
      <section><h2>Four questions, answered from your own data</h2><p className="under">These answers come from the sample bank. Select one to see where it comes from.</p><ol className="asks">{ASKS.map((a) => <li key={a.ask}><button type="button" onClick={() => onSample('bank', a.view, a.item)}><span className="ask-q">{a.ask}</span><strong>{a.answer}</strong><span>{a.from}</span></button></li>)}</ol></section>
      <section id="open"><h2>Bring your own data</h2><p className="under">An export from your call center, branches, website or app is enough to start.</p><Open onStart={onStart} /></section>
      {work.length > 0 && <section><h2>Your work</h2><ul className="works">{work.map((w) => <li key={w.id} className="panel"><button type="button" className="open" onClick={() => onReopen(w)}><strong>{w.name}</strong><span>{w.sample ? 'Sample data' : w.kept ? 'Kept in this browser' : 'Open until you close this tab'}</span></button><Sure className="round" label={`Delete ${w.name}`} onYes={() => onDelete(w.id)}><Icon name="trash" /></Sure></li>)}</ul></section>}
      <section><h2>What is your job?</h2><p className="under">Pick one to see how it helps, then try it with the sample bank.</p><Roles onSample={onSample} /><button type="button" className="link more" onClick={() => onPage('work')}>More about using it at a company</button></section>
      <section className="tested"><div><h2>Tested against answers we knew</h2><p>We built 20 made-up banks and hid four problems in each. Then we shuffled all results, so that nothing was left to find.</p><button type="button" className="link" onClick={() => onPage('accuracy')}>How we tested, and where it falls short</button></div><dl><div><dt>hidden problems found</dt><dd>80 of 80</dd></div><div><dt>false alarms on 100 shuffled banks</dt><dd>None</dd></div><div><dt>of 3,080 banking questions sorted correctly</dt><dd>94%</dd></div></dl></section>
      <section className="last"><h2>No data at hand? Start with one of these</h2><ul className="samples"><li><button type="button" className="panel" onClick={() => onSample('bank')}><strong>Harborline Bank</strong><span>26 weeks, 18,884 contacts. Four problems are hidden in it, and one repair is already being tried.</span><em>Open it<Icon name="next" size={17} /></em></button></li><li><button type="button" className="panel" onClick={() => onSample('union')}><strong>Small credit union</strong><span>Six weeks and 211 customers. See what ATLAS says when there is too little to go on.</span><em>Open it<Icon name="next" size={17} /></em></button></li></ul></section>
    </main></>;
}
