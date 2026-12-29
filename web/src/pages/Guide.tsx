import { Icon } from '../components/ui.tsx';
import { FIELDS, ROLES } from '../lib/roles.ts';
import type { View } from '../lib/types.ts';

type Go = (id: string, view?: View, item?: string) => void;
const Shot = ({ name, alt }: { name: string; alt: string }) => <img className="shot" src={`/guide/${name}.webp`} alt={alt} width={1040} height={640} loading="lazy" />;
const WORDS: [string, string][] = [
  ['Contact', 'One call, one branch visit, one time in the app, or one message.'],
  ['Channel', 'The way a customer gets in touch: phone, branch, website, app, chat or email.'],
  ['Journey', 'All contacts of one customer about one thing, from the first try to the last.'],
  ['Stuck', 'The customer had to come back, or left without a solution.'],
  ['Usual', 'How often customers outside the listed problems get stuck. Every problem is compared with this.'],
  ['Gap', 'The difference between a problem and what is usual. A repair closes part of it.'],
];
export const HowTo = ({ onSample }: { onSample: Go }) => <>
  <p>You do not need any data to follow along. Read it once, then try the same steps in the sample bank. The bank is made up, and so are its customers.</p>
  <button type="button" className="btn solid" onClick={() => onSample('bank')}>Open the sample bank</button>
  <ol className="lesson">
    <li><h2>Read the map</h2><p>Every channel is a line. Customers start on the left. Each time they have to try again, they move one stop to the right. The wider a line, the more people had to travel on. Use the filters to look at one product, reason or region.</p><Shot name="map" alt="The map, with four channel lines and stations for the first to the fourth contact" /></li>
    <li><h2>Open a problem</h2><p>ATLAS lists the groups that get stuck far more often than everyone else. For each one you see how sure that is, what is different, what it costs, and three real journeys to read.</p><Shot name="problem" alt="The problem of failed payments in the app, with its start date" /></li>
    <li><h2>Plan the repairs</h2><p>Type a rough price for each repair and say how much of the gap it would close. ATLAS tries every combination and picks the set that brings the most within your budget.</p><Shot name="plan" alt="The plan, with a slider and a price for each repair" /></li>
    <li><h2>Prove that it works</h2><p>Try the repair in one region first. Then enter the date and the place. ATLAS compares it with the places that did not get it, so a good month for everyone does not count as success.</p><Shot name="proof" alt="Two lines that run together until the change, and then part" /></li>
    <li><h2>Keep watching</h2><p>The weekly chart has a band for the usual ups and downs. Inside the band, nothing has happened. ATLAS only speaks up when a week leaves it, or when many weeks lean to one side.</p><Shot name="watch" alt="A weekly chart with a band of usual values" /></li>
    <li><h2>Share the result</h2><p>Send the report to people who decide. Give the files and the SQL to the analysts who want to check it.</p></li>
  </ol>
  <h2>Words you will meet</h2><dl className="words">{WORDS.map(([w, t]) => <div key={w}><dt>{w}</dt><dd>{t}</dd></div>)}</dl></>;

export const AtWork = ({ onSample, onPage }: { onSample: Go; onPage(p: string): void }) => <>
  <p>Large companies measure each channel on its own. The phone team counts closed calls, the app team counts crashes, the branches count visits. A customer who fails in the app, calls twice and then drives to a branch counts as four separate successes. ATLAS puts the four back together.</p>
  <h2>Who uses it, and for what</h2>
  <ul className="who">{ROLES.map((r) => <li key={r.id}><h3>{r.name}</h3><p>{r.when}</p><p><strong>You get:</strong> {r.gets.charAt(0).toLowerCase() + r.gets.slice(1)}</p><button type="button" className="link" onClick={() => onSample('bank', r.view, r.item)}>{r.go}<Icon name="next" size={16} /></button></li>)}</ul>
  <h2>How a team uses it in a month</h2>
  <ol className="week"><li>An analyst exports last quarter’s contacts from four systems into one table and opens it.</li><li>The map shows that failed payments in the app send people to the phone. It began in the week of a new app version.</li><li>The app owner reads three of these journeys and finds the missing error message.</li><li>The team fixes it for one region first. The proof page says how many weeks that trial needs.</li><li>It worked, so everyone gets it. The weekly chart is checked on Mondays.</li></ol>
  <h2>Where the same thing happens</h2><p className="fine">These are made-up examples of common situations, not stories from customers.</p>
  <div className="table-wrap" tabIndex={0} role="region" aria-label="Typical journeys in each field"><table className="fields"><thead><tr><th scope="col">Field</th><th scope="col">Topics</th><th scope="col">A journey that no single report shows</th></tr></thead><tbody>{FIELDS.map(([a, b, c]) => <tr key={a}><th scope="row">{a}</th><td>{b}</td><td>{c}</td></tr>)}</tbody></table></div>
  <h2>What you need from your company</h2>
  <ul><li>An export from at least two channels, with the same customer number in each</li><li>Eight weeks or more. The proof and watch pages need about three months to be useful</li><li>Permission to use the data. ATLAS reads it inside your browser, but your company may still have a rule about it</li></ul>
  <h2>Where it is not the right tool</h2>
  <ul><li>Live alerts while a customer is on the phone</li><li>Channels where customers stay anonymous</li><li>Judging single employees. The numbers are about processes, not people</li><li>Proof for a regulator. It is an analysis tool, not a certified system</li></ul>
  <button type="button" className="btn" onClick={() => onPage('guide')}>Learn how to use it, step by step</button></>;
