/** The open piece of work: it loads the table into the engine and lets every page ask questions about it. */
import { useCallback, useEffect, useRef, useState } from 'react';
import { ask } from './engine.ts';
import { getTable } from './store.ts';
import type { Overview, Settings, Work } from './types.ts';

export type Desk = { view: Overview | null; error: string; lost: boolean; busy: boolean; version: number; set(s: Settings): Promise<void> };
let open = '';
export function useDesk(work: Work | null, change: (id: string, part: Partial<Work>) => void): Desk {
  const [view, setView] = useState<Overview | null>(null), [error, setError] = useState(''), [lost, setLost] = useState(false), [busy, setBusy] = useState(false), [version, setVersion] = useState(0), now = useRef(work); now.current = work;
  useEffect(() => {
    setView(null); setError(''); setLost(false); if (!work) return; let on = true; open = '';
    void (async () => {
      const w = now.current!, text = w.sample ? undefined : await getTable(w.id); if (!on) return;
      if (!w.sample && !text) { setLost(true); return; }
      try { const o = await ask<Overview>('open', { sample: w.sample, text, columns: w.columns, settings: w.settings }); if (!on) return; open = w.id; setView(o); setVersion((v) => v + 1); } catch (e) { if (on) setError(e instanceof Error ? e.message : 'The table could not be read.'); }
    })();
    return () => { on = false; };
  }, [work?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  const set = useCallback(async (settings: Settings) => { const w = now.current; if (!w) return; setBusy(true); try { const o = await ask<Overview>('set', { settings }); setView((v) => ({ ...o, changes: v?.changes ?? o.changes })); change(w.id, { settings: o.settings }); setVersion((v) => v + 1); setError(''); } catch (e) { setError(e instanceof Error ? e.message : 'That did not work.'); } finally { setBusy(false); } }, [change]);
  return { view, error, lost, busy, version, set };
}
/** Ask the engine again whenever the question or the work changes. The last answer stays until the new one is there. */
export function useAnswer<T>(desk: Desk, method: string, payload: object | null): { data: T | null; error: string; stale: boolean } {
  const key = payload && desk.version ? `${desk.version}|${JSON.stringify(payload)}` : '', [got, setGot] = useState<{ key: string; data: T | null; error: string }>({ key: '', data: null, error: '' });
  useEffect(() => { if (!key || !open) return; let on = true; void ask<T>(method, payload!).then((data) => { if (on) setGot({ key, data, error: '' }); }, (e: Error) => { if (on) setGot({ key, data: null, error: e.message }); }); return () => { on = false; }; }, [key, method]); // eslint-disable-line react-hooks/exhaustive-deps
  return { data: key ? got.data : null, error: got.error, stale: got.key !== key };
}
