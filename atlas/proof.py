"""Did a change work? Compare the customers who got it with similar customers who did not, before and after."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from statistics import fmean, stdev
from typing import Any

from .model import DAY, Journey, day, hours_of
from .problems import finished, label, matches
from .stats import slope, welch

WEEK = 7 * DAY
ENOUGH = 8  # journeys on each side of one point


def split(journeys: Sequence[Journey], change: Mapping[str, Any]) -> tuple[list[Journey], list[Journey]]:
    """Journeys that got the change, and similar ones that did not."""
    where, values = str(change.get("where") or "region"), set(change.get("values") or ())
    group = {d: str(change[d]) for d in ("reason", "product", "channel", "region") if d != where and change.get(d)}
    mine = [j for j in finished(journeys) if matches(j, group)]
    return [j for j in mine if getattr(j, where) in values], [j for j in mine if getattr(j, where) and getattr(j, where) not in values]


def points(got: Sequence[Journey], others: Sequence[Journey], start: float, first: float, last: float) -> list[dict[str, Any]]:
    """Weeks, counted outward from the change so that none contains both 'before' and 'after'. Thin weeks are joined."""

    def rows(low: int, high: int) -> list[dict[str, Any]]:
        out, a = [], low
        while a < high:
            b = a + 1
            while True:
                s, e = start + a * WEEK, start + b * WEEK
                x, y = [j for j in got if s <= j.start < e], [j for j in others if s <= j.start < e]
                if (len(x) >= ENOUGH and len(y) >= ENOUGH) or b >= high:
                    break
                b += 1
            if len(x) >= ENOUGH and len(y) >= ENOUGH:
                out.append({"week": day(s), "weeks": b - a, "after": a >= 0, "got": sum(j.stuck for j in x) / len(x), "others": sum(j.stuck for j in y) / len(y), "n": len(x), "m": len(y)})
            a = b
        return out

    return rows(math.ceil((first - start) / WEEK - 0.2), 0) + rows(0, math.floor((last - start) / WEEK + 0.2))


def check(journeys: Sequence[Journey], change: Mapping[str, Any]) -> dict[str, Any]:
    start = hours_of(str(change["date"]))
    got, others = split(journeys, change)
    done = finished(journeys)
    first, last = min(j.start for j in done), max(j.start for j in done)
    pts = points(got, others, start, first, last)
    before = [p["got"] - p["others"] for p in pts if not p["after"]]
    after = [p["got"] - p["others"] for p in pts if p["after"]]
    where = str(change.get("where") or "region")
    out: dict[str, Any] = {"points": pts, "got": len(got), "others": len(others), "who": " and ".join(label(where, v) for v in change.get("values") or ()), "warnings": [], "verdict": "few", "effect": None}
    if len(before) < 3 or len(after) < 3:
        out["say"] = "There is not enough data on both sides of the date to judge this yet. At least three points before and three after are needed."
        return out
    effect, low, high, chance = welch(before, after)
    drift, luck = slope(before)
    if luck < 0.05 and abs(drift) * len(after) > 0.05:
        out["warnings"].append("The two groups were already drifting apart before the change. Part of the difference may come from that.")
    if len(before) >= 2 and abs(fmean(before)) > 0.15:
        out["warnings"].append("The two groups were not alike to begin with. The comparison is weaker than it looks.")
    sd = math.sqrt((stdev(before) ** 2 + stdev(after) ** 2) / 2)
    seen = 2.8 * sd * math.sqrt(1 / len(before) + 1 / len(after))  # the smallest effect this data would usually show
    n = [j for j in got if j.start >= start]
    out.update(effect={"value": effect, "low": low, "high": high, "chance": chance}, smallest=seen, spared=max(0.0, -effect) * len(n), after=len(n))
    pp = abs(effect) * 100
    if high < 0:
        out["verdict"] = "worked"
        out["say"] = f"It worked. {pp:.0f} fewer customers in every 100 got stuck than would have without it."
    elif low > 0:
        out["verdict"] = "worse"
        out["say"] = f"It made things worse. {pp:.0f} more customers in every 100 got stuck than would have without it."
    elif seen <= 0.12:
        out["verdict"] = "nothing"
        out["say"] = f"No difference that we can see. A change of {seen * 100:.0f} in every 100 or more would normally have shown up."
    else:
        out["verdict"] = "unclear"
        more = weeks_needed(sd, len(before), 0.10)
        have = sum(p["weeks"] for p in pts if p["after"])
        each = have / len(after)
        out["say"] = f"Too early to say. This data could only show a change of {seen * 100:.0f} in every 100 or more." + (f" About {max(1, math.ceil(more * each - have))} more weeks would be enough to see a change of 10 in 100." if more and more * each > have else "")
    return out


def weeks_needed(sd: float, before: int, effect: float) -> float | None:
    """Points needed after the change to see this effect four times out of five."""
    room = (effect / 2.8 / sd) ** 2 - 1 / before if sd > 0 else math.inf
    return None if room <= 0 else max(3.0, 1 / room)


def trial(journeys: Sequence[Journey], change: Mapping[str, Any], effect: float) -> dict[str, Any]:
    """Before starting: how long must a trial run in these places?"""
    got, others = split(journeys, change)
    done = finished(journeys)
    if not done:
        return {"weeks": None, "why": "There are no finished journeys yet."}
    first, last = min(j.start for j in done), max(j.start for j in done)
    pts = points(got, others, last + 1 / 60, first, last)
    gaps = [p["got"] - p["others"] for p in pts]
    if len(gaps) < 4:
        return {"weeks": None, "journeys": len(got), "why": "Too few journeys of this kind. Try more places, or drop the product."}
    each = fmean(p["weeks"] for p in pts)
    need = weeks_needed(stdev(gaps), len(gaps), effect)
    if need is None:
        return {"weeks": None, "journeys": len(got), "why": "The past is too short or too uneven to ever see an effect this small. Aim for a larger effect, or include more places."}
    return {"weeks": math.ceil(need * each), "journeys": len(got), "why": ""}
