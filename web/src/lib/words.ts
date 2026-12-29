/** How numbers and dates are written, the same everywhere. */
export const whole = (n: number) => Math.round(n).toLocaleString('en-US');
export const money = (n: number) => `$${Math.abs(n) < 10 && n % 1 ? n.toFixed(2) : whole(n)}`;
export const in100 = (x: number) => `${Math.round(x * 100)} in 100`;
export const percent = (x: number) => `${Math.round(x * 100)}%`;
export const many = (n: number, one: string, more = `${one}s`) => `${whole(n)} ${n === 1 ? one : more}`;
const at = (iso: string) => new Date(`${iso.replace(' ', 'T')}${iso.length > 10 ? ':00' : 'T00:00:00'}Z`);
export const shortDay = (iso: string) => at(iso).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' });
export const longDay = (iso: string) => at(iso).toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric', timeZone: 'UTC' });
export const clock = (iso: string) => at(iso).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZone: 'UTC' });
export const addDays = (iso: string, n: number) => new Date(at(iso).getTime() + n * 864e5).toISOString().slice(0, 10);
export const daysBetween = (a: string, b: string) => (at(b).getTime() - at(a).getTime()) / 864e5;
export const wait = (days: number) => (days < 1 / 24 ? 'minutes later' : days < 1 ? `${many(Math.round(days * 24) || 1, 'hour')} later` : `${many(Math.round(days), 'day')} later`);
