"""How the website talks to the engine: one function that takes and returns JSON."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from .advise import advise, facts, reply
from .help import HELP
from .model import Problem, Settings
from .read import FIELDS, NEEDED, guess, table
from .report import report
from .samples import CHANGES, SAMPLES, sample
from .session import Session

_open: dict[str, Session | None] = {"session": None}


def _session() -> Session:
    s = _open["session"]
    if s is None:
        raise Problem("Nothing is open.")
    return s


def _start(p: dict[str, Any]) -> Any:
    _open["session"] = None
    text = sample(p["sample"]) if p.get("sample") else p["text"]
    s = Session.of(text, p.get("columns"), Settings.of(p.get("settings")))
    s.changes = CHANGES.get(p.get("sample") or "", [])
    _open["session"] = s
    return s.overview()


def _look(p: dict[str, Any]) -> Any:
    """Read only the column names and a few rows, so that a person can check the match."""
    header, rows = table(p["text"])
    return {"header": header, "rows": len(rows), "first": [[c[:80] for c in r] for r in rows[:4]], "columns": guess(header, rows), "fields": [{"id": f, "name": n, "needed": f in NEEDED} for f, (n, _) in FIELDS.items()]}


def _set(p: dict[str, Any]) -> Any:
    _session().set(Settings.of(p["settings"]))
    return _session().overview()


METHODS: dict[str, Callable[[dict[str, Any]], Any]] = {
    "samples": lambda p: [{"id": k, **v} for k, v in SAMPLES.items()],
    "sample": lambda p: sample(p["name"]),
    "help": lambda p: [{"topic": t, "question": q, "answer": a} for t, q, a in HELP],
    "look": _look,
    "open": _start,
    "set": _set,
    "map": lambda p: _session().map(p.get("group")),
    "problem": lambda p: _session().problem(p["id"]),
    "customer": lambda p: _session().customer(p["who"]),
    "longest": lambda p: _session().longest(p.get("group")),
    "plan": lambda p: _session().plan(p.get("choices") or {}, float(p.get("budget") or 0), int(p.get("months") or 12)),
    "check": lambda p: _session().check(p["change"]),
    "trial": lambda p: _session().trial(p["change"], float(p["effect"])),
    "watch": lambda p: _session().watch(p.get("group")),
    "windows": lambda p: _session().windows(),
    "report": lambda p: report(_session(), p.get("name") or "Customer journeys", p.get("plan"), p.get("checks")),
    "contacts": lambda p: _session().contacts_csv(),
    "journeys": lambda p: _session().journeys_csv(),
    "sql": lambda p: _session().sql(p.get("id")),
    "facts": lambda p: facts(_session(), p.get("id")),
    "advise": lambda p: advise(_open["session"], p["place"], p.get("id"), p.get("seen")),
    "reply": lambda p: reply(_open["session"], p["question"], p["place"], p.get("id")),
}


def call(method: str, payload: str) -> str:
    try:
        return json.dumps({"ok": METHODS[method](json.loads(payload))})
    except Problem as e:
        return json.dumps({"error": str(e)})
    except Exception as e:
        return json.dumps({"error": f"ATLAS could not do that. ({type(e).__name__}: {e})"})
