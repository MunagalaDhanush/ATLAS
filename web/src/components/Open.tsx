import { useRef, useState } from 'react';
import { download } from '../lib/download.ts';
import { ask } from '../lib/engine.ts';
import type { Look } from '../lib/types.ts';
import { whole } from '../lib/words.ts';
import { Icon } from './ui.tsx';

const EMPTY = 'customer_id,time,channel,product,reason,resolved,text,region,score\nC1001,2026-03-02 09:14,app,Checking,,no,My transfer was rejected,West,\nC1001,2026-03-03 11:40,phone,Checking,payment_failed,yes,Customer says the transfer failed. Sent it again.,West,\nC1001,2026-03-05 10:00,survey,Checking,,,,West,6\n';
/** Bring a table: drop it, check which column is which, and start. */
export function Open({ onStart }: { onStart(x: { name: string; text: string; columns: Record<string, string>; keep: boolean }): Promise<void> | void }) {
  const [over, setOver] = useState(false), [look, setLook] = useState<Look | null>(null), [text, setText] = useState(''), [name, setName] = useState(''), [cols, setCols] = useState<Record<string, string>>({}), [keep, setKeep] = useState(true), [busy, setBusy] = useState(false), [problem, setProblem] = useState(''), pick = useRef<HTMLInputElement>(null);
  async function take(files: FileList | null) {
    const f = files?.[0]; if (!f) return; setProblem(''); setLook(null);
    if (/\.(xlsx?|numbers|pdf)$/i.test(f.name)) { setProblem('This is not a CSV file. In Excel, choose File, Save as, and then CSV UTF-8.'); return; }
    if (f.size > 60e6) { setProblem('This file is larger than 60 MB. Use fewer months, or the command line tool.'); return; }
    setBusy(true); try { const t = await f.text(), l = await ask<Look>('look', { text: t }); setText(t); setLook(l); setCols(l.columns); setName(f.name.replace(/\.[^.]+$/, '').replace(/[_-]+/g, ' ')); } catch (e) { setProblem(e instanceof Error ? e.message : 'The file could not be read.'); } finally { setBusy(false); }
  }
  const missing = look?.fields.filter((f) => f.needed && !cols[f.id]) ?? [];
  if (look) return <div className="panel match"><header><div><h3>Is this right?</h3><p className="soft">{whole(look.rows)} rows. ATLAS guessed which column is which. Change what is wrong.</p></div><button type="button" className="round" aria-label="Choose another file" onClick={() => { setLook(null); setText(''); }}><Icon name="close" /></button></header>
    <ul>{look.fields.map((f) => { const i = look.header.indexOf(cols[f.id]); return <li key={f.id} data-missing={f.needed && !cols[f.id]}><label htmlFor={`col-${f.id}`}>{f.name}{f.needed && <span className="needed">needed</span>}</label><select id={`col-${f.id}`} value={cols[f.id] ?? ''} onChange={(e) => setCols(({ [f.id]: _, ...rest }) => (e.target.value ? { ...rest, [f.id]: e.target.value } : rest))}><option value="">Not in this file</option>{look.header.map((h) => <option key={h}>{h}</option>)}</select><p className="fine">{i >= 0 ? look.first.map((r) => r[i]).filter(Boolean).slice(0, 2).join(', ') || 'Empty in the first rows' : ''}</p></li>; })}</ul>
    <div className="match-end"><label className="field">Name of this work<input type="text" value={name} onChange={(e) => setName(e.target.value)} /></label><label className="tick"><input type="checkbox" checked={keep} onChange={(e) => setKeep(e.target.checked)} /><span>Keep the table in this browser, so that I can come back to it. Turn this off on a shared computer.</span></label>
      <button type="button" className="btn solid" disabled={missing.length > 0 || busy} onClick={() => void onStart({ name: name.trim() || 'My contacts', text, columns: cols, keep })}>Show me the journeys</button>{missing.length > 0 && <p className="fine">Still needed: {missing.map((f) => f.name.toLowerCase()).join(', ')}.</p>}</div></div>;
  return <div className={`drop${over ? ' over' : ''}`} onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)} onDrop={(e) => { e.preventDefault(); setOver(false); void take(e.dataTransfer.files); }}>
    <Icon name="file" size={34} /><div><p className="drop-say">{busy ? 'Reading the file' : 'Drop a CSV file here'}</p><p className="soft">One row per contact, with a customer number, a time and a channel. It is read inside your browser and not uploaded.</p></div>
    <div className="row"><button type="button" className="btn solid" disabled={busy} onClick={() => pick.current?.click()}>Choose a file</button><button type="button" className="btn quiet" onClick={() => download('atlas-example.csv', EMPTY, 'text/csv')}><Icon name="down" size={16} />Example file</button></div><input ref={pick} type="file" accept=".csv,.tsv,.txt,text/csv" hidden onChange={(e) => { void take(e.target.files); e.target.value = ''; }} />
    {problem && <p className="alert" role="alert"><Icon name="warn" />{problem}</p>}</div>;
}
