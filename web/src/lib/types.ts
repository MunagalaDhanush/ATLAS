export type View = 'map' | 'problems' | 'plan' | 'proof' | 'watch' | 'share';
export type Dim = 'reason' | 'channel' | 'product' | 'region';
export type Group = Partial<Record<Dim, string>>;
export type Settings = { gap_days: number; costs: Record<string, number>; fewest: number };
export type Problem = {
  id: string; title: string; group: Group; journeys: number; customers: number; stuck: number; rate: number; low: number; high: number; usual: number; gap: number[];
  began: { week: string; before: number; after: number } | null; never: number; back: number; false_solved: { count: number; of: number; rate: number }; contacts: number; days: number;
  then: [string, number][]; month: { journeys: number; stuck: number; contacts: number; cost: number; low: number; high: number }; weeks: [number, number][]; why: string[];
};
export type Small = { title: string; journeys: number; rate: number; low: number; high: number };
export type Choice = { id: string; name: string; count: number };
export type Overview = {
  contacts: number; customers: number; journeys: number; open: number; from: string; to: string; weeks: number; stuck: { count: number; rate: number; low: number; high: number };
  back: number; never: number; false_solved: number; contacts_each: number; extra: { contacts: number; cost: number }; mood: { once: number; back: number; gap: number; low: number; high: number; answers: number } | null;
  problems: Problem[]; explained: number; small: Small[]; notes: { count: number; text: string; bad: boolean }[]; settings: Settings; changes: Change[]; names: Record<Dim, Choice[]>;
};
export type Journey = { customer: string; product: string; region: string; reason: string; stuck: boolean; solved: boolean; open: boolean; score: number | null; cost: number; contacts: { time: string; channel: string; name: string; solved: boolean | null; text: string }[] };
export type MapData = { journeys: number; channels: { id: string; name: string }[]; stations: { step: number; channel: string; count: number; solved: number; gave_up: number }[]; lines: { step: number; from: string; to: string; count: number }[]; stuck: number; solved: number; steps: number[] };
export type Detail = Problem & { from: string; examples: Journey[]; words: string[] };
export type PlanRow = { id: string; save: number; low: number; high: number; contacts: number; customers: number; price: number; months: number | null; months_low: number | null; months_high: number | null };
export type Plan = { rows: PlanRow[]; chosen: string[]; price: number; save: number; low: number; high: number; contacts: number; customers: number; gain: number; months: number };
export type Change = { id: string; name: string; date: string; where: 'region' | 'channel'; values: string[]; reason?: string; product?: string; channel?: string };
export type Check = { points: { week: string; weeks: number; after: boolean; got: number; others: number; n: number; m: number }[]; got: number; others: number; who: string; warnings: string[]; verdict: 'worked' | 'worse' | 'nothing' | 'unclear' | 'few'; say: string; effect: { value: number; low: number; high: number; chance: number } | null; smallest?: number; spared?: number; after?: number };
export type Trial = { weeks: number | null; journeys?: number; why: string };
export type Measure = { id: string; name: string; kind: 'share' | 'number'; high_is_bad: boolean; weeks: { week: string; n: number; value: number | null; low?: number; high?: number }[]; signals: { from: number; to: number; week: string; up: boolean; bad: boolean; why: 'row' | 'limit'; weeks: number }[]; state: 'few' | 'steady' | 'odd' | 'worse' | 'better'; mid?: number; now?: number; next: { value: number; low: number; high: number; way: string; miss: number; tests: number } | null };
export type Watch = { measures: Measure[]; weeks: number; journeys: number };
export type Sql = { queries: { id: string; name: string; about: string; sql: string }[]; script: string };
export type Look = { header: string[]; rows: number; first: string[][]; columns: Record<string, string>; fields: { id: string; name: string; needed: boolean }[] };
export type Tip = { text: string; why: string; button: string; go: string; item: string };
export type Advice = { mood: string; say: string; tips: Tip[]; asks: string[] };
/** What this browser remembers about one piece of work. The table itself is kept apart. */
export type Work = {
  id: string; name: string; changed: number; sample?: string; kept?: boolean; columns?: Record<string, string>; settings?: Settings;
  choices: Record<string, { closes: number; price: number }>; budget: number; months: number; changes?: Change[];
};
