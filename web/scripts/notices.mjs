/** Collect the licenses of every package that ships with the app. Run `npm run notices` after changing dependencies. */
import { existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';

const lock = JSON.parse(readFileSync('package-lock.json', 'utf8')).packages;
const rows = [];
for (const [path, info] of Object.entries(lock)) {
  if (!path.includes('node_modules/') || info.dev || info.link || info.optional || !existsSync(path)) continue;
  const pkg = JSON.parse(readFileSync(`${path}/package.json`, 'utf8'));
  const file = readdirSync(path).find((f) => /^licen[sc]e/i.test(f));
  rows.push({ name: pkg.name, version: pkg.version, license: typeof pkg.license === 'string' ? pkg.license : 'See text', text: file ? readFileSync(`${path}/${file}`, 'utf8').trim() : '' });
}
// Python itself and its standard library travel with the site too.
rows.push({ name: 'CPython, inside Pyodide', version: '3.14.2', license: 'PSF-2.0', text: 'Copyright (c) 2001 Python Software Foundation. All rights reserved. The full license is at https://docs.python.org/3/license.html' });
rows.push({ name: 'Banking77 questions, used to train the message reader', version: '2020', license: 'CC-BY-4.0', text: 'Inigo Casanueva, Tadas Temcinas, Daniela Gerz, Matthew Henderson and Ivan Vulic: Efficient Intent Detection with Dual Sentence Encoders. Copyright PolyAI Limited. Source: https://github.com/PolyAI-LDN/task-specific-datasets. License: https://creativecommons.org/licenses/by/4.0/. ATLAS holds word weights learned from these questions, not the questions themselves. The 77 topics were combined into 14.' });
rows.push({ name: 'Particle Agent', version: 'copy in web/src/vendor/particle-agent', license: 'MIT', text: readFileSync('src/vendor/particle-agent/LICENSE', 'utf8').trim() });
rows.sort((a, b) => a.name.localeCompare(b.name));
// Packages often share one license text, so each text appears once.
const groups = new Map();
for (const r of rows) { const key = r.text || `${r.license}. The package has no license file.`; groups.set(key, [...(groups.get(key) ?? []), r]); }
const body = [...groups].map(([text, list]) => `${list.map((r) => `${r.name} ${r.version} (${r.license})`).join('\n')}\n\n${text}`).join(`\n\n${'-'.repeat(72)}\n\n`);
writeFileSync('public/THIRD_PARTY_NOTICES.txt', `ATLAS includes the open-source software below. Each part keeps its own license.\n\n${'-'.repeat(72)}\n\n${body}\n`);
console.log(`${rows.length} packages. Licenses: ${[...new Set(rows.map((r) => r.license))].join(', ')}`);
