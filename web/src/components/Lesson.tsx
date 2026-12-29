import { useState } from 'react';
import { Channel, hue, Icon } from './ui.tsx';

const STOPS = [
  { id: 'app', name: 'App', day: 'Monday', report: '1 session, 4 minutes', state: 'No crash', truth: 'The payment fails. No reason is shown.' },
  { id: 'phone', name: 'Phone', day: 'Tuesday', report: '1 call, 6 minutes', state: 'Closed', truth: 'She is told to try again tomorrow.' },
  { id: 'website', name: 'Website', day: 'Wednesday', report: '1 visit, 3 pages', state: 'No errors', truth: 'It fails again. She looks for a number to call.' },
  { id: 'branch', name: 'Branch', day: 'Friday', report: '1 visit, 20 minutes', state: 'Helped', truth: 'A clerk makes the payment by hand. The rent is late.' },
];
/** The idea in one move: four good reports, one bad week. */
export function Lesson() {
  const [joined, setJoined] = useState(false);
  return <div className="lesson-card" data-joined={joined}>
    <ol>{STOPS.map((s, i) => <li key={s.id} style={{ ['--c' as string]: hue(s.id), ['--n' as string]: hue(STOPS[i + 1]?.id ?? s.id), ['--i' as string]: i }}><Channel id={s.id} name={s.name} /><span className="rail" aria-hidden="true" /><p className="day">{joined ? s.day : 'This week'}</p><p className="what">{joined ? s.truth : s.report}</p>{!joined && <p className="fine-state"><Icon name="check" size={15} />{s.state}</p>}</li>)}</ol>
    <div className="lesson-foot"><p role="status">{joined ? <><strong>One customer needed four tries in five days to pay her rent.</strong> No single report shows that.</> : <><strong>Four teams, four reports.</strong> Every one of them looks fine.</>}</p><button type="button" className={`btn${joined ? '' : ' solid'}`} onClick={() => setJoined(!joined)}>{joined ? 'Take them apart again' : 'Join them by customer'}</button></div></div>;
}
