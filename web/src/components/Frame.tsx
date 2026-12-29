import { OWNER, years } from '../lib/owner.ts';
import type { View } from '../lib/types.ts';
import { Icon, Mark } from './ui.tsx';

export const Logo = ({ onClick }: { onClick(): void }) => <button type="button" className="logo" onClick={onClick} aria-label="ATLAS, home"><Mark /><span>ATLAS</span></button>;
export const Theme = ({ dark, flip }: { dark: boolean; flip(): void }) => <button type="button" className="round glow" onClick={flip} aria-label={dark ? 'Switch to light mode' : 'Switch to dark mode'}><Icon name={dark ? 'moon' : 'sun'} size={20} /></button>;
const STEPS: [View, string][] = [['map', 'Map'], ['problems', 'Problems'], ['plan', 'Plan'], ['proof', 'Proof'], ['watch', 'Watch'], ['share', 'Share']];
/** The pages as stops on a line. */
export function Steps({ view, count, go }: { view: View; count: number; go(v: View): void }) {
  const at = STEPS.findIndex(([id]) => id === view);
  return <nav className="steps" aria-label="Pages"><ol>{STEPS.map(([id, name], i) => <li key={id} data-past={i < at}><button type="button" aria-current={i === at ? 'page' : undefined} onClick={() => go(id)}><i aria-hidden="true" /><span>{name}{id === 'problems' && count > 0 && <em>{count}</em>}</span></button></li>)}</ol></nav>;
}
export const PAGES = [['guide', 'How to use it'], ['work', 'At work'], ['faq', 'Questions and answers'], ['accuracy', 'Accuracy and limits'], ['privacy', 'Privacy'], ['terms', 'Terms'], ['notices', 'Open-source notices']] as const;
export function Footer({ big, onPage, onHome }: { big?: boolean; onPage(p: string): void; onHome(): void }) {
  const links = PAGES.map(([id, name]) => <li key={id}><button type="button" onClick={() => onPage(id)}>{name}</button></li>), mine = <><p>© {years()} {OWNER.name}. All rights reserved.</p><p>Designed by {OWNER.name}</p></>;
  if (!big) return <footer className="foot"><div className="foot-end">{mine}<ul>{links}</ul></div></footer>;
  return <footer className="foot big"><div className="foot-top"><div><Logo onClick={onHome} /><p>One customer, one journey, all channels.</p></div><div><h2>ATLAS</h2><ul>{links}</ul></div><div><h2>Contact</h2><ul><li><a href={`mailto:${OWNER.email}?subject=ATLAS`}>{OWNER.email}</a></li><li><a href={OWNER.linkedin} target="_blank" rel="noreferrer">LinkedIn</a></li><li><a href={OWNER.source} target="_blank" rel="noreferrer">Source on GitHub</a></li><li><a href={OWNER.website} target="_blank" rel="noreferrer">Portfolio</a></li></ul></div></div><div className="foot-end">{mine}</div></footer>;
}
