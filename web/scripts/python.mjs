/** Put Python and the engine where the browser can load them. Runs before every build. */
import { cpSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const web = fileURLToPath(new URL('..', import.meta.url));
const engine = join(web, '..', 'atlas');
const out = join(web, 'public', 'py');
rmSync(out, { recursive: true, force: true });
mkdirSync(out, { recursive: true });

for (const file of ['pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json']) cpSync(join(web, 'node_modules', 'pyodide', file), join(out, file));

const files = {};
const walk = (folder) => {
  for (const name of readdirSync(folder)) {
    const path = join(folder, name);
    if (statSync(path).isDirectory()) { if (name !== '__pycache__') walk(path); }
    else if (/\.(py|json)$/.test(name) && !['cli.py', '__main__.py'].includes(name)) files[`atlas/${relative(engine, path).replaceAll('\\', '/')}`] = readFileSync(path, 'utf8');
  }
};
walk(engine);
const text = JSON.stringify({ files });
writeFileSync(join(out, 'engine.json'), text);
writeFileSync(join(web, 'src', 'lib', 'engine-version.ts'), `// Written by scripts/python.mjs, so that a new engine is never hidden by an old cached one.\nexport const ENGINE = '${createHash('sha256').update(text).digest('hex').slice(0, 12)}';\n`);
console.log(`Engine ready: ${Object.keys(files).length} files`);
