"""Read why a customer got in touch from their own words, and hide personal details first."""

from __future__ import annotations

import itertools
import json
import math
import re
from functools import cache
from pathlib import Path

REASONS = {
    "card_declined": "Card declined",
    "payment_failed": "Payment failed",
    "payment_late": "Payment still pending",
    "unknown_charge": "Charge not recognized",
    "fees": "Fees and exchange rates",
    "card_delivery": "New card and delivery",
    "lost_card": "Lost or stolen card",
    "locked_out": "Locked out",
    "identity": "Identity check",
    "cash": "Cash withdrawal",
    "refund": "Refunds",
    "add_money": "Adding money",
    "account": "Account details and closing",
    "loan": "Loan or mortgage",
    "question": "General question",
}
UNSURE = 0.45  # below this the reason stays empty, because a wrong reason is worse than none

WORD = re.compile(r"[a-z]+(?:'[a-z]+)?")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
LONG_NUMBER = re.compile(r"(?<![\w$€£.])\+?\d(?:[\s().-]?\d){6,18}(?!\w)")
TITLED = re.compile(r"\b(Mr|Mrs|Ms|Miss|Dr)\.?\s+[A-Z][\w'-]+(?:\s+[A-Z][\w'-]+)?")
INTRODUCED = re.compile(r"\b((?i:my name is|this is|i am|i'm|customer|agent|spoke to|spoke with)\s+)([A-Z][a-z'-]+(?:\s+[A-Z][a-z'-]+)?)(?=[\s,.;!?]|$)")


def mask(text: str) -> str:
    """Hide email addresses, long numbers and names that are easy to recognize. It cannot catch every name."""
    text = EMAIL.sub("[email]", text)
    text = LONG_NUMBER.sub("[number]", text)
    text = TITLED.sub("[name]", text)
    return INTRODUCED.sub(lambda m: m.group(1) + "[name]", text)


def terms(text: str) -> set[str]:
    words = WORD.findall(text.lower().replace("’", "'"))
    return set(words) | {f"{a} {b}" for a, b in itertools.pairwise(words)}


@cache
def _weights() -> tuple[list[str], float, list[float], dict[str, list[int]]]:
    d = json.loads((Path(__file__).parent / "reader.json").read_text("utf-8"))
    return d["reasons"], d["scale"], d["start"], d["terms"]


def scores(text: str) -> dict[str, float]:
    names, scale, start, weights = _weights()
    found = [weights[t] for t in terms(text) if t in weights]
    if not found:
        return {}
    size = scale / math.sqrt(len(found))
    raw = [s + size * sum(w[i] for w in found) for i, s in enumerate(start)]
    top = max(raw)
    e = [math.exp(r - top) for r in raw]
    total = sum(e)
    return {n: x / total for n, x in zip(names, e, strict=True)}


def read_reason(text: str) -> str:
    """The most likely reason, or nothing when the text does not say enough."""
    s = scores(text)
    if not s:
        return ""
    best = max(s, key=lambda k: s[k])
    return best if s[best] >= UNSURE else ""
