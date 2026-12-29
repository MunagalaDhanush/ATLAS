import type { View } from './types.ts';
/** Who uses ATLAS at work. The home page and the "At work" page both read this. */
export type Role = { id: string; name: string; when: string; does: string; gets: string; go: string; view: View; item?: string };
export const ROLES: Role[] = [
  { id: 'service', name: 'Contact center leads', when: 'Call volume goes up, the team closes calls faster than ever, and customers are still unhappy.', does: 'Look at contacts that were marked solved, but came back.', gets: 'The topics where closing a call and solving the problem are two different things.', go: 'See cards that were not really fixed', view: 'problems', item: 'p3' },
  { id: 'product', name: 'App and website owners', when: 'A new version is out. The app looks fine, but the phone lines are busy.', does: 'Open the problem that starts in the app and follow it to the next channel.', gets: 'The week it began, where people went instead, and what it costs each month.', go: 'See an app problem with a start date', view: 'problems', item: 'p2' },
  { id: 'branch', name: 'Branch and regional managers', when: 'One region is always busier, and nobody can say why.', does: 'Filter the map to one region or one product.', gets: 'Whether the region is really worse, or just larger.', go: 'See a problem in one region', view: 'problems', item: 'p4' },
  { id: 'change', name: 'Project and change managers', when: 'You tried something new in one region, and people ask if it helped.', does: 'Enter the date and the place of the change.', gets: 'A clear answer: it worked, it did not, or it is too early to say.', go: 'See whether a trial worked', view: 'proof' },
  { id: 'quality', name: 'Complaints and quality teams', when: 'You read complaints one by one and need to know which are part of a pattern.', does: 'Read real journeys from start to end, in the customer’s own words.', gets: 'The customers who are still waiting, so that someone can call them today.', go: 'Read a few journeys', view: 'problems', item: 'p1' },
  { id: 'analyst', name: 'Data analysts', when: 'You have to defend every number in a meeting.', does: 'Check the method, then take the SQL and the files.', gets: 'One row per journey for Power BI, and SQL that gives the same results.', go: 'Look at the SQL and the files', view: 'share' },
];
export const FIELDS: [string, string, string][] = [
  ['Banking', 'Payments, cards, access, loans', 'A payment fails in the app, so the customer calls, then visits a branch'],
  ['Insurance', 'Claims, documents, policy changes', 'A claim form is sent back twice, each time for another missing page'],
  ['Telecom', 'Outages, bills, moving home', 'The line is “fixed” after each call, and drops again the same evening'],
  ['Energy and water', 'Meter readings, bills, payment plans', 'A reading entered online never reaches the team that writes the bill'],
  ['Online shops', 'Delivery, returns, refunds', 'The refund is promised in the chat and asked for again by email'],
  ['Health plans', 'Coverage, appointments, bills', 'The member hears three answers from three teams'],
];
