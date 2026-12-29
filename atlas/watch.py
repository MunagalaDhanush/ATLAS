"""Follow a few weekly measures, and only speak up when a change is more than the usual up and down."""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable
from statistics import fmean, stdev
from typing import Any

from .model import DAY, EPOCH, Journey, Settings, day

WEEK = 7 * DAY
MONDAY = (7 - EPOCH.weekday()) % 7 * DAY  # hours from 1970 to the first Monday
IN_A_ROW = 8

MEASURES: dict[str, tuple[str, str, bool, Callable[[Journey], float | None]]] = {
    "stuck": ("Customers who got stuck", "share", True, lambda j: float(j.stuck)),
    "never": ("Never solved", "share", True, lambda j: float(not j.solved)),
    "switched": ("Had to change channel", "share", True, lambda j: float(j.switches > 0)),
    "false_solved": ("Marked solved, but came back", "share", True, lambda j: float(j.false_solved > 0)),
    "contacts": ("Contacts per journey", "number", True, lambda j: float(len(j.contacts))),
    "score": ("Survey score", "number", False, lambda j: j.score),
}


def full_weeks(journeys: list[Journey], settings: Settings) -> tuple[float, int]:
    """Monday of the first full week, and how many weeks are complete.

    A week only counts when it is over and its customers have had the time to come back.
    """
    if not journeys:
        return 0.0, 0
    first, last = min(j.start for j in journeys), max(j.end for j in journeys)
    start = MONDAY + math.floor((first - MONDAY) / WEEK) * WEEK
    if first - start > 1.5 * DAY:
        start += WEEK
    end = last - settings.gap_days * DAY
    return start, max(0, int((end - start + 0.5 * DAY) // WEEK))


def follow(name: str, journeys: list[Journey], first: float, weeks: int) -> dict[str, Any]:
    title, kind, high_is_bad, value = MEASURES[name]
    groups: list[list[float]] = [[] for _ in range(weeks)]
    for j in journeys:
        i = int((j.start - first) // WEEK)
        if 0 <= i < weeks:
            v = value(j)
            if v is not None:
                groups[i].append(v)
    out: dict[str, Any] = {"id": name, "name": title, "kind": kind, "high_is_bad": high_is_bad, "weeks": [], "signals": [], "state": "few"}
    if weeks < 6 or any(len(g) < 5 for g in groups):
        out["weeks"] = [{"week": day(first + i * WEEK), "n": len(g), "value": fmean(g) if g else None} for i, g in enumerate(groups)]
        return out
    base = max(6, min(12, weeks // 2))
    pool = [v for g in groups[:base] for v in g]
    mid, sd = fmean(pool), stdev(pool)
    values = [fmean(g) for g in groups]
    unit = [sd / math.sqrt(len(g)) if sd else 1.0 for g in groups]
    # Real life moves more than pure chance. Widen the limits by how much it moved in the first weeks.
    z = [(v - mid) / u for v, u in zip(values, unit, strict=True)]
    moves = [abs(b - a) for a, b in itertools.pairwise(z)]
    widen = max(1.0, fmean(moves) / 1.128) if moves else 1.0
    out.update(mid=mid, base=base)
    for i, (v, u) in enumerate(zip(values, unit, strict=True)):
        low, high = mid - 3 * u * widen, mid + 3 * u * widen
        out["weeks"].append({"week": day(first + i * WEEK), "n": len(groups[i]), "value": v, "low": max(0.0, low), "high": min(1.0, high) if kind == "share" else high})
    out["signals"] = _signals(out["weeks"], mid, high_is_bad)
    recent = [s for s in out["signals"] if s["to"] >= weeks - 3]
    lasting = [s for s in recent if s["weeks"] > 1]  # one odd week is worth a look, but it is not a trend
    out["state"] = "steady" if not recent else "odd" if not lasting else "worse" if lasting[-1]["bad"] else "better"
    out["now"] = fmean(values[-4:])
    return out


def _signals(weeks: list[dict[str, Any]], mid: float, high_is_bad: bool) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    side = [1 if w["value"] > mid else -1 if w["value"] < mid else 0 for w in weeks]
    i = 0
    while i < len(side):
        k = i
        while k + 1 < len(side) and side[k + 1] == side[i]:
            k += 1
        outside = [m for m in range(i, k + 1) if not weeks[m]["low"] <= weeks[m]["value"] <= weeks[m]["high"]]
        if side[i] and (k - i + 1 >= IN_A_ROW or outside):
            long = k - i + 1 >= IN_A_ROW
            a, b = (i, k) if long else (outside[0], outside[-1])
            out.append({"from": a, "to": b, "week": weeks[a]["week"], "up": side[i] > 0, "bad": (side[i] > 0) == high_is_bad, "why": "row" if long else "limit", "weeks": b - a + 1})
        i = k + 1
    return out


def ahead(values: list[float], steps: int = 4, most: float = math.inf) -> dict[str, Any] | None:
    """A forecast that has to earn its place: three simple ones are tried on the past, and the best is used."""
    if len(values) < 14:
        return None

    def smooth(v: list[float]) -> float:
        level = v[0]
        for x in v[1:]:
            level = 0.35 * x + 0.65 * level
        return level

    ways: dict[str, Callable[[list[float]], float]] = {"the last week repeats": lambda v: v[-1], "the average of the last 8 weeks": lambda v: fmean(v[-8:]), "recent weeks count more": smooth}
    misses = {name: [abs(values[t + h] - f(values[:t])) for t in range(8, len(values) - 1) for h in range(steps) if t + h < len(values)] for name, f in ways.items()}
    best = min(misses, key=lambda k: fmean(misses[k]))
    m = sorted(misses[best])
    at, half = ways[best](values), m[min(len(m) - 1, math.ceil(0.9 * (len(m) + 1)) - 1)]
    if min(most, at + half) - max(0.0, at - half) > 0.4 * min(most, 3 * abs(at)):
        return None  # a range this wide says nothing
    return {"value": at, "low": max(0.0, at - half), "high": min(most, at + half), "way": best, "miss": fmean(misses[best]), "tests": len(m)}
