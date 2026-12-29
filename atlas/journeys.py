"""Join single contacts into journeys."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable
from statistics import fmean

from .model import DAY, Contact, Journey, Settings


def same_journey(a: Contact, b: Contact, gap_days: float) -> bool:
    """Is contact b about the same thing as contact a, just before it (same customer, same product)?

    It is when it follows soon enough, unless the first one was solved and the second gives another reason.
    """
    if b.at - a.at > gap_days * DAY:
        return False
    return not (a.solved is True and a.reason and b.reason and a.reason != b.reason)


def main_reason(contacts: list[Contact]) -> str:
    """The reason a person recorded counts before one that was read from the text."""
    told = [c.reason for c in contacts if c.reason and not c.guessed] or [c.reason for c in contacts if c.reason]
    return Counter(told).most_common(1)[0][0] if told else ""


def join(contacts: Iterable[Contact], settings: Settings) -> list[Journey]:
    """Every contact belongs to exactly one journey. Survey rows only carry a score."""
    rows = sorted((c for c in contacts if c.channel != "survey"), key=lambda c: (c.customer, c.product, c.at))
    if not rows:
        return []
    last = max(c.at for c in rows)
    groups: list[list[Contact]] = []
    for c in rows:
        before = groups[-1][-1] if groups else None
        if before and before.customer == c.customer and before.product == c.product and same_journey(before, c, settings.gap_days):
            groups[-1].append(c)
        else:
            groups.append([c])
    journeys = [
        Journey(g, last - g[-1].at < settings.gap_days * DAY, main_reason(g), sum(settings.costs.get(c.channel, 0.0) for c in g))
        for g in groups
    ]
    _scores(journeys, contacts, settings)
    journeys.sort(key=lambda j: j.start)
    return journeys


def _scores(journeys: list[Journey], contacts: Iterable[Contact], settings: Settings) -> None:
    """A survey answer belongs to the customer's last journey before it, if that ended in the 14 days before."""
    mine: dict[str, list[Journey]] = defaultdict(list)
    for j in journeys:
        mine[j.customer].append(j)
        told = [c.score for c in j.contacts if c.score is not None]
        if told:
            j.score = fmean(told)
    for c in contacts:
        if c.channel != "survey" or c.score is None:
            continue
        ended = [j for j in mine.get(c.customer, ()) if 0 <= c.at - j.end <= 14 * DAY and (not c.product or j.product == c.product)]
        if ended:
            max(ended, key=lambda j: j.end).score = c.score
