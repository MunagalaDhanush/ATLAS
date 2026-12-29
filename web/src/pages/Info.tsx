import { useEffect, useState } from 'react';
import type { Health } from '../lib/api.ts';
import { AtWork, HowTo } from './Guide.tsx';
import { PAGES as TOPICS } from '../components/Frame.tsx';
import { ask } from '../lib/engine.ts';
import { OWNER } from '../lib/owner.ts';
import type { View } from '../lib/types.ts';

type Help = { topic: string; question: string; answer: string }[];

const GROUPS: Record<string, string> = { start: 'Getting started', work: 'At work', data: 'Your data', results: 'Reading the results', privacy: 'Privacy', ai: 'AI', limits: 'Limits' };

export function Info({ topic, onPage, onSample, health }: { topic: string; onPage(p: string): void; onSample(id: string, view?: View, item?: string): void; health: Health }) {
  const now = TOPICS.find(([id]) => id === topic) ?? TOPICS[2];
  return <div className="info"><nav aria-label="Help pages">{TOPICS.map(([id, name]) => <button key={id} type="button" aria-current={id === now[0] ? 'page' : undefined} onClick={() => onPage(id)}>{name}</button>)}</nav><article><h1>{now[1]}</h1>{now[0] === 'guide' ? <HowTo onSample={onSample} /> : now[0] === 'work' ? <AtWork onSample={onSample} onPage={onPage} /> : now[0] === 'faq' ? <Faq /> : now[0] === 'accuracy' ? <Accuracy /> : now[0] === 'privacy' ? <Privacy health={health} /> : now[0] === 'terms' ? <Terms /> : <Notices />}</article></div>;
}
function Faq() {
  const [rows, setRows] = useState<Help | null>(null), [problem, setProblem] = useState('');
  useEffect(() => { void ask<Help>('help').then(setRows, (e: Error) => setProblem(e.message)); }, []);
  if (problem) return <p>{problem}</p>;
  if (!rows) return <div className="loading" role="status"><i />Opening the answers</div>;
  return <>{Object.entries(GROUPS).map(([id, name]) => <section key={id} className="faq"><h2>{name}</h2>{rows.filter((r) => r.topic === id).map((r) => <details key={r.question}><summary>{r.question}</summary><p>{r.answer}</p></details>)}</section>)}</>;
}
const Accuracy = () => <>
  <p>ATLAS shows where and since when customers get stuck. Why it happens is for the people who know the process.</p>
  <h2>What we tested</h2>
  <p>Nobody can check a result against real customers without knowing the truth. So we made banks where the truth is known, and hid problems in them.</p>
  <table><tbody><tr><th scope="row">Hidden problems found, in 20 made-up banks with 4 each</th><td>80 of 80</td></tr><tr><th scope="row">Other findings in those banks</th><td>1</td></tr><tr><th scope="row">Shuffled banks with a false problem</th><td>0 of 100</td></tr><tr><th scope="row">Pairs of contacts joined correctly</th><td>97%</td></tr><tr><th scope="row">Pairs that belong together and were found</th><td>98%</td></tr><tr><th scope="row">Trials that work, recognized as working</th><td>20 of 20</td></tr><tr><th scope="row">Shuffled banks with a false “it worked” or “it made things worse”</th><td>50 of 1,000</td></tr></tbody></table>
  <p>Shuffled means that the results were dealt out again at random, so nothing was left to find. Made-up banks are tidier than real ones. Expect weaker results on real data.</p>
  <h2>Reading the reason from a message</h2>
  <table><tbody><tr><th scope="row">Test messages the reader had never seen</th><td>3,080</td></tr><tr><th scope="row">Sorted into the right one of 14 topics</th><td>94%</td></tr><tr><th scope="row">Messages where it was sure enough to answer</th><td>94%</td></tr><tr><th scope="row">Right when it answered</th><td>97%</td></tr></tbody></table>
  <p>The messages are the public Banking77 questions, written in English by customers of one kind of bank. We combined its 77 topics into 14. A 15th topic, loans, rests on 40 sentences we wrote ourselves and was not tested.</p>
  <h2>What the first version got wrong</h2>
  <p>The first ATLAS listed 75 hot spots. The highest one stood on two customers. Its weekly numbers also contained a trend that the code itself had added. We ran this version on the same data, where no product or region had been made worse than another. It finds no problems.</p>
  <h2>What it cannot do</h2>
  <ul><li>It cannot join contacts if the customer number differs between systems.</li><li>It cannot see customers who gave up without a contact.</li><li>It does not prove a cause. A comparison between regions is good evidence, but not an experiment with drawn lots.</li><li>The costs use the prices you type in. Lost customers are not in them.</li><li>Trends are simple. The next week is a careful guess, not a promise.</li></ul>
  <p>You can repeat all of this with the programs in the bench folder of the source.</p></>;
const Privacy = ({ health }: { health: Health }) => <>
  <p>Last changed on {OWNER.updated}.</p>
  <h2>Your data stays in your browser</h2><p>Python is downloaded to your browser and runs there. The table you open is not sent to our server. Settings and plans are saved in this browser’s own storage. The table is saved there too, unless you turn that off when you open it. Deleting the work on the home page removes both.</p>
  <h2>Personal details</h2><p>Before a message is used, ATLAS hides email addresses, long numbers and names that are easy to recognize. It cannot catch all of them. Leave out names and account numbers when you export the data.</p>
  <h2>What leaves with you</h2><p>The report has no customer numbers and no messages. The two CSV files do have customer numbers, because analysts need them.</p>
  <h2>When you use AI</h2><p>{health.ai ? `“Sum up with AI” sends up to 40 messages of one problem to ${health.model}. Open questions to the companion send your totals, but no messages and no customer numbers. ${health.free ? 'This site uses the free plan. Google may use what is sent to improve its products, and people may read it. Do not use the AI with real customer messages.' : 'This site uses a paid plan, where Google does not use what is sent to improve its products.'}` : 'AI is switched off on this site, so nothing is sent.'} We do not store your questions or your messages.</p>
  <h2>What our server notes</h2><p>To keep the AI available for everyone, the server counts requests per network address for ten minutes, in memory. Our host, Vercel, keeps its usual technical logs. There are no cookies, no ads and no tracking.</p>
  <h2>Contact</h2><p><a href={`mailto:${OWNER.email}?subject=ATLAS%20privacy`}>{OWNER.email}</a></p></>;
const Terms = () => <>
  <p>Last changed on {OWNER.updated}. This is a plain summary, not reviewed by a lawyer.</p>
  <h2>Using ATLAS</h2><p>You may use this website for free, for your own work and for your company’s. Only open data that you are allowed to use.</p>
  <h2>What you get out</h2><p>The reports, files and queries made from your data are yours.</p>
  <h2>No promises</h2><p>ATLAS is provided as it is. It can miss problems and it can point at groups that are fine. Check important decisions with someone who knows the process. It gives no financial or legal advice.</p>
  <h2>The project itself</h2><p>© {OWNER.since} {OWNER.name}. All rights reserved. You may read the source and run it to try it out. Ask before you copy it, change it or sell it.</p>
  <h2>Names</h2><p>Harborline Bank, its customers and its numbers are invented. Any likeness to a real bank is chance. ATLAS is not related to other products with the same name.</p></>;
function Notices() {
  const [text, setText] = useState('');
  useEffect(() => { void fetch('/THIRD_PARTY_NOTICES.txt').then((r) => (r.ok ? r.text() : 'The list could not be loaded.')).then(setText, () => setText('The list could not be loaded.')); }, []);
  return <><p>ATLAS is built with the open-source software below. Each part keeps its own license.</p><pre className="notices" tabIndex={0} aria-label="Licenses">{text || 'Opening the list'}</pre></>;
}
