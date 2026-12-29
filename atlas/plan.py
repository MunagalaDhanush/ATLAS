"""Choose what to fix first: what each repair would save, and which ones fit the budget."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any


def worth(problem: Mapping[str, Any], closes: float, price: float) -> dict[str, Any]:
    """What a repair brings per month if it closes this share of the gap to the usual level."""
    m = problem["month"]
    save, low, high = (m[k] * closes for k in ("cost", "low", "high"))
    return {"id": problem["id"], "save": save, "low": low, "high": high, "contacts": m["contacts"] * closes, "customers": m["stuck"] * closes, "price": price,
            "months": price / save if save > 0 else None, "months_low": price / high if high > 0 else None, "months_high": price / low if low > 0 else None}


def choose(problems: Sequence[Mapping[str, Any]], choices: Mapping[str, Mapping[str, float]], budget: float, months: int = 12) -> dict[str, Any]:
    """The set of repairs that brings most in this time without going over the budget. With at most 8, all sets are tried."""
    rows = [worth(p, float(choices.get(p["id"], {}).get("closes", 0.5)), float(choices.get(p["id"], {}).get("price", 0.0))) for p in problems]
    best: tuple[float, float, int] = (0.0, 0.0, 0)
    for pick in range(1 << len(rows)):
        mine = [r for i, r in enumerate(rows) if pick >> i & 1]
        price = sum(r["price"] for r in mine)
        if price > budget:
            continue
        gain = sum(r["save"] * months - r["price"] for r in mine)
        if (gain, -price) > (best[0], best[1]):
            best = (gain, -price, pick)
    chosen = [r["id"] for i, r in enumerate(rows) if best[2] >> i & 1]
    mine = [r for r in rows if r["id"] in chosen]
    return {"rows": rows, "chosen": chosen, "price": sum(r["price"] for r in mine), "save": sum(r["save"] for r in mine), "low": sum(r["low"] for r in mine), "high": sum(r["high"] for r in mine),
            "contacts": sum(r["contacts"] for r in mine), "customers": sum(r["customers"] for r in mine), "gain": best[0], "months": months}
