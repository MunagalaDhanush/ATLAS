# ATLAS

**Find where your customers get stuck.** ATLAS joins calls, branch visits, website and app contacts into one journey per customer. It shows where people get stuck, what that costs, what to fix first, and whether a fix worked.

**Try it: [atlas-customer-journeys.vercel.app](https://atlas-customer-journeys.vercel.app)**. Open the sample bank. There is nothing to install, and data you open stays in your browser.

![The home page: four metro lines over a small paper city](docs/images/home.webp)

## Why

Every channel reports on its own. The phone team counts closed calls, the app team counts crashes, the branches count visits. A customer who fails in the app, calls twice and then drives to a branch counts as four separate successes. Only the joined journey shows one person who needed four tries.

| Page | The question it answers |
| --- | --- |
| **Map** | How do customers travel between channels, and how many tries does it take? |
| **Problems** | Which groups get stuck far more often than everyone else, since when, and what is different about them? |
| **Plan** | Which repairs bring the most within a budget? |
| **Proof** | Did a change work, compared with similar customers who did not get it? How long must a trial run? |
| **Watch** | Is a week really unusual, or just the normal ups and downs? |
| **Share** | A one-page report in plain words, files for Power BI, and the same results as SQL |

![A problem that began with a new app version](web/public/guide/problem.webp)

## How well does it work?

Tested where the truth is known. The programs are in [`bench`](bench).

| Test | Result |
| --- | --- |
| Hidden problems found, in 20 made-up banks with 4 each | 80 of 80, with 1 other finding |
| Shuffled banks, where nothing is left to find | 0 false problems in 100 |
| False "it worked" or "it got worse" on shuffled banks | 50 in 1,000 |
| Pairs of contacts joined correctly, and found | 97% and 98% |
| Banking messages sorted into 14 topics ([Banking77](https://github.com/PolyAI-LDN/task-specific-datasets) test set, 3,080 messages) | 94% |

Made-up banks are tidier than real ones, so expect weaker results on real data. ATLAS shows where and since when customers get stuck. It does not prove why.

## How it is built

- **`atlas/`** is the engine, in Python with no dependencies. Journeys, Wilson and Newcombe intervals, false-discovery control, control charts with limits widened for real-life variation, a before-and-after comparison with a control group, and a small word model that reads the reason from a message.
- **`web/`** holds the screens, in React, TypeScript and Three.js. The same Python engine runs in the visitor's browser through Pyodide.
- **`server/`** is a small FastAPI service for the optional AI features (Google Gemini). Every AI statement must quote its source, and every number in it must be in that source. Anything else is removed.
- **SQL**: the journeys are also written as DuckDB SQL. A test checks that both give exactly the same numbers.

## Use it from the command line

```bash
pip install git+https://github.com/MunagalaDhanush/ATLAS.git
atlas sample bank > bank.csv
atlas check bank.csv --report report.html --journeys journeys.csv
```

Your own table needs one row per contact, with a customer number, a time and a channel. Product, reason, solved or not, message, region and survey score make the results better. Column names are recognized, or set with `--column customer="Client No"`.

## Work on it

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e .[server] pytest ruff mypy duckdb numpy uvicorn
pytest && ruff check . && mypy
uvicorn api.index:app --port 8000        # optional, for the AI features
cd web && npm install && npm run dev
```

Set `GEMINI_API_KEY` to switch the AI on. See [`.env.example`](.env.example). Everything else works without it.

## What changed since the first version

The first ATLAS was a set of scripts with a Streamlit dashboard. It is kept on the branch [`v1-original`](https://github.com/MunagalaDhanush/ATLAS/tree/v1-original). Rebuilding it meant correcting it:

- The weekly numbers contained noise and a trend that the code had added before forecasting. They are gone.
- The highest "hot spot" stood on two customers. A group now needs at least 60 journeys and must pass a test that limits false alarms.
- Alerts fired on an unfinished week. Unfinished weeks and open journeys are now left out.
- The priority formula rewarded strong feelings, good or bad. There is no hidden score any more, only shares, contacts and costs.

On the first version's own data, where no product or region had been made worse than another, the old code listed 75 hot spots. The new engine finds no problem.

## Rights

© 2026 Dhanush Munagala. All rights reserved. See [LICENSE](LICENSE). Harborline Bank and its customers are invented. The message reader was trained on Banking77 by PolyAI, licensed under CC BY 4.0.

Designed by Dhanush Munagala · [LinkedIn](https://www.linkedin.com/in/dhanushmunagala/) · [Email](mailto:dhanushmunagala1612@gmail.com)
