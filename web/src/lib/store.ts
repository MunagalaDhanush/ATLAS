/** Work is kept in this browser only: settings in localStorage, tables in IndexedDB because they are large. */
import type { Work } from './types.ts';

const KEY = 'atlas-work';
export const newId = () => crypto.randomUUID().slice(0, 8);
export function load(): Work[] { try { const x = JSON.parse(localStorage.getItem(KEY) ?? '[]'); return Array.isArray(x) ? x : []; } catch { return []; } }
export function keep(list: Work[]) { try { localStorage.setItem(KEY, JSON.stringify([...list].sort((a, b) => b.changed - a.changed).slice(0, 12))); } catch { /* not allowed here */ } }

const session = new Map<string, string>();
const open = () => new Promise<IDBDatabase>((yes, no) => { const r = indexedDB.open('atlas', 1); r.onupgradeneeded = () => r.result.createObjectStore('tables'); r.onsuccess = () => yes(r.result); r.onerror = () => no(r.error); });
async function table<T>(mode: IDBTransactionMode, f: (s: IDBObjectStore) => IDBRequest<T>): Promise<T | undefined> {
  try { const db = await open(); return await new Promise((yes, no) => { const t = db.transaction('tables', mode), r = f(t.objectStore('tables')); t.oncomplete = () => { db.close(); yes(r.result); }; t.onerror = () => { db.close(); no(t.error); }; }); } catch { return undefined; }
}
/** Always there until the tab is closed. In the browser's storage only when the person wants that. */
export async function putTable(id: string, text: string, stay: boolean) { session.set(id, text); if (stay) await table('readwrite', (s) => s.put(text, id)); }
export const getTable = async (id: string) => session.get(id) ?? (await table<string>('readonly', (s) => s.get(id)));
export async function dropTable(id: string) { session.delete(id); await table('readwrite', (s) => s.delete(id)); }
