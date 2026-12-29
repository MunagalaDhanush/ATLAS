import type { Journey } from '../lib/types.ts';
import { clock, daysBetween, many, money, shortDay, wait } from '../lib/words.ts';
import { Channel, hue, Icon } from './ui.tsx';

/** One customer's journey, stop by stop. */
export function Strip({ j, plain }: { j: Journey; plain?: boolean }) {
  return <article className="strip" aria-label={`Journey of customer ${j.customer}`}>
    {!plain && <header><strong>{j.reason || 'Reason not clear'}</strong><span>{[j.product, j.region].filter(Boolean).join(', ')}</span><span className="who">Customer {j.customer}</span></header>}
    <ol>{j.contacts.map((c, i) => <li key={i} style={{ ['--c' as string]: hue(c.channel), ['--n' as string]: hue(j.contacts[i + 1]?.channel ?? c.channel) }} data-last={i === j.contacts.length - 1}>
      <span className="dot" /><div><p className="when"><Channel id={c.channel} name={c.name} small /><time>{shortDay(c.time)}, {clock(c.time)}</time>{i > 0 && <em>{wait(daysBetween(j.contacts[i - 1].time, c.time))}</em>}</p>{c.text && <p className="said">{c.text}</p>}
        <p className="end" data-ok={c.solved === true && i === j.contacts.length - 1}><Icon name={c.solved && i === j.contacts.length - 1 ? 'check' : c.solved ? 'warn' : 'close'} size={14} />{c.solved ? (i === j.contacts.length - 1 ? 'Solved' : 'Marked solved, but the customer came back') : c.solved === null ? 'No result recorded' : 'Not solved'}</p></div></li>)}</ol>
    <footer>{many(j.contacts.length, 'contact')}{j.contacts.length > 1 && <> in {many(Math.max(1, Math.round(daysBetween(j.contacts[0].time, j.contacts.at(-1)!.time))), 'day')}</>}, about {money(j.cost)}{j.score !== null && <>. Survey score: {j.score} of 10</>}{j.open && <>. Still open</>}</footer></article>;
}
