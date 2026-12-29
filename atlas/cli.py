"""The command line: the same engine, for files that should not leave a server.

    atlas check contacts.csv --report report.html --journeys journeys.csv
    atlas sample bank > bank.csv
    atlas sql --days 7 > atlas.sql
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from pathlib import Path

from . import __version__
from .advise import money, pct
from .model import Problem, Settings
from .report import report
from .samples import SAMPLES, sample
from .session import Session
from .sql import script


def main(argv: list[str] | None = None) -> int:
    top = argparse.ArgumentParser(prog="atlas", description="Shows where customers get stuck across channels.")
    top.add_argument("--version", action="version", version=__version__)
    sub = top.add_subparsers(dest="what", required=True)
    c = sub.add_parser("check", help="read a CSV file with one row per contact")
    c.add_argument("file", type=Path)
    c.add_argument("--days", type=float, default=7, help="days without contact that end a journey")
    c.add_argument("--column", action="append", default=[], metavar="FIELD=NAME", help="for example customer=client_no")
    for name in ("report", "journeys", "contacts", "sql"):
        c.add_argument(f"--{name}", type=Path, metavar="FILE")
    m = sub.add_parser("sample", help="write a made-up table")
    m.add_argument("name", choices=list(SAMPLES))
    q = sub.add_parser("sql", help="write the SQL")
    q.add_argument("--days", type=float, default=7)
    a = top.parse_args(argv)
    if a.what == "sample":
        sys.stdout.write(sample(a.name))
        return 0
    settings = Settings.of({"gap_days": a.days})
    if a.what == "sql":
        sys.stdout.write(script(settings))
        return 0
    try:
        text = a.file.read_text("utf-8-sig")
        columns = None
        if a.column:
            from .read import guess, table

            columns = {**guess(*table(text)), **dict(x.split("=", 1) for x in a.column)}
        s = Session.of(text, columns, settings)
    except (OSError, UnicodeDecodeError, Problem, ValueError) as e:
        print(f"Could not read {a.file}: {e}", file=sys.stderr)
        return 2
    o = s.overview()
    print(f"{o['contacts']:,} contacts, {o['customers']:,} customers, {o['journeys']:,} finished journeys")
    print(f"{pct(o['stuck']['rate'])} got stuck. Repeat contacts cost about {money(o['extra']['cost'])} a month.\n")
    for i, p in enumerate(s.problems, 1):
        print(f"{i}. {p['title']}\n   {pct(p['rate'])} stuck, usually {pct(p['usual'])}. About {money(p['month']['cost'])} a month.")
        for w in p["why"]:
            print(f"   - {w}")
    if not s.problems:
        print("No group of customers stands out from the rest.")
    for n in o["notes"]:
        print(f"Note: {n['count']} {n['text']}" if n["count"] > 1 else f"Note: {n['text']}")
    files: list[tuple[Path | None, Callable[[], str]]] = [(a.report, lambda: report(s, a.file.stem)), (a.journeys, s.journeys_csv), (a.contacts, s.contacts_csv), (a.sql, lambda: script(settings))]
    for path, make in files:
        if path:
            path.write_text(make(), "utf-8")
            print(f"Saved {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
