"""Find the groups of customers who get stuck far more often than the rest, without raising false alarms."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from itertools import combinations
from statistics import median
from typing import Any

from .model import CHANNELS, DAY, Journey, Settings, day
from .reasons import REASONS
from .stats import Z, higher, keep_true, newcombe, wilson

DIMS = ("reason", "channel", "product", "region")
MOST = 8
FALSE_ALARMS = 0.01  # the share of false alarms we accept among everything that looks high
LEAST_GAP = 0.10  # a difference smaller than 10 in 100 is not worth anyone's time
WEEK = 7 * DAY
MONTH = 365.25 / 12 / 7  # weeks in a month


def label(dim: str, value: str) -> str:
    return REASONS.get(value, value) if dim == "reason" else CHANNELS.get(value, value.replace("_", " ").capitalize()) if dim == "channel" else value


def matches(j: Journey, group: Mapping[str, str]) -> bool:
    return all(getattr(j, d) == v for d, v in group.items())


def title(group: Mapping[str, str]) -> str:
    """The group in words: 'Payment failed, starting in the app, Checking'."""
    parts = []
    if "reason" in group:
        parts.append(label("reason", group["reason"]))
    if "product" in group:
        parts.append(group["product"])
    if "channel" in group:
        name = label("channel", group["channel"])
        parts.append(f"first contact: {name.lower()}" if parts else f"First contact: {name.lower()}")
    if "region" in group:
        parts.append(f"{group['region']} only")
    return ", ".join(parts)


@dataclass(slots=True)
class Tally:
    n: int = 0
    stuck: int = 0
    extra: int = 0  # contacts after the first one
    cost: float = 0.0  # what those cost
    square: float = 0.0

    def add(self, j: Journey, costs: Mapping[str, float]) -> None:
        c = sum(costs.get(x.channel, 0.0) for x in j.contacts[1:])
        self.n += 1
        self.stuck += j.stuck
        self.extra += len(j.contacts) - 1
        self.cost += c
        self.square += c * c

    def merge(self, o: Tally, sign: int = 1) -> None:
        self.n += sign * o.n
        self.stuck += sign * o.stuck
        self.extra += sign * o.extra
        self.cost += sign * o.cost
        self.square += sign * o.square

    @property
    def rate(self) -> float:
        return self.stuck / self.n if self.n else 0.0

    @property
    def spread(self) -> float:
        """The variance of the average cost."""
        return max(0.0, self.square / self.n - (self.cost / self.n) ** 2) / self.n if self.n else 0.0


@dataclass(slots=True)
class Found:
    group: dict[str, str]
    own: Tally
    rest: Tally
    journeys: list[Journey] = field(default_factory=list)
    chance: float = 1.0


def _evidence(a: Tally, b: Tally) -> float:
    """How much better 'two different shares' explains the numbers than 'one share for all'."""

    def fit(s: int, n: int) -> float:
        return s * math.log(s / n) + (n - s) * math.log(1 - s / n) if 0 < s < n else 0.0

    return fit(a.stuck, a.n) + fit(b.stuck, b.n) - fit(a.stuck + b.stuck, a.n + b.n)


def finished(journeys: Iterable[Journey]) -> list[Journey]:
    return [j for j in journeys if not j.open]


def dims_in_use(journeys: list[Journey]) -> list[str]:
    """A column with one value, or with nearly as many values as journeys, cannot split customers into groups."""
    out = []
    for d in DIMS:
        values = {getattr(j, d) for j in journeys}
        if 1 < len(values - {""}) <= max(40, len(journeys) // 200):
            out.append(d)
    return out


def find(journeys: list[Journey], settings: Settings) -> tuple[list[Found], list[dict[str, Any]], Tally]:
    """Take the clearest problem, set its journeys aside, and look again. Stop when nothing stands out."""
    done = finished(journeys)
    dims = dims_in_use(done)
    cells: dict[tuple[str, ...], Tally] = defaultdict(Tally)
    for j in done:
        cells[tuple(getattr(j, d) for d in dims)].add(j, settings.costs)
    total = Tally()
    for t in cells.values():
        total.merge(t)
    subsets = [s for k in range(1, len(dims) + 1) for s in combinations(range(len(dims)), k)]
    problems: list[Found] = []
    small: list[dict[str, Any]] = []
    while len(problems) < MOST and cells:
        groups: dict[Key, Tally] = defaultdict(Tally)
        for key, t in cells.items():
            for s in subsets:
                if all(key[i] for i in s):  # a group is never "reason unknown"
                    groups[tuple((i, key[i]) for i in s)].merge(t)
        # Kept from the last look, when the real problems have been set aside.
        small = _too_small(groups, dims, total, settings)
        chances: list[float] = []
        looked: list[tuple[float, Any, Tally, Tally, float]] = []
        for g, t in groups.items():
            if t.n < settings.fewest or total.n - t.n < settings.fewest:
                continue
            rest = Tally(total.n, total.stuck, total.extra, total.cost, total.square)
            rest.merge(t, -1)
            p = higher(t.stuck, t.n, rest.stuck, rest.n)
            chances.append(p)
            if t.rate - rest.rate >= LEAST_GAP:
                looked.append((_evidence(t, rest), g, t, rest, p))
        limit = keep_true(chances, FALSE_ALARMS)
        good = [x for x in looked if x[4] <= limit]
        if not good:
            break
        _, g, own, rest, p = max(good, key=lambda x: (x[0], -len(x[1])))
        g, own = _simplest(g, groups)
        rest = Tally(total.n, total.stuck, total.extra, total.cost, total.square)
        rest.merge(own, -1)
        if own.rate - rest.rate < LEAST_GAP or rest.n < settings.fewest:
            break
        problems.append(Found({dims[i]: v for i, v in g}, own, rest, chance=p))
        for key in [k for k in cells if all(k[i] == v for i, v in g)]:
            total.merge(cells.pop(key), -1)
    left = done
    for f in problems:
        f.journeys = [j for j in left if matches(j, f.group)]
        left = [j for j in left if not matches(j, f.group)]
        f.rest = total  # compare every problem with what is left when all problems are set aside
    return problems, small, total


Key = tuple[tuple[int, str], ...]


def _simplest(g: Key, groups: Mapping[Key, Tally]) -> tuple[Key, Tally]:
    """Drop every detail that does not matter: 'app, West only' becomes 'app' unless the West really is worse than the rest of the app."""
    while len(g) > 1:
        weakest: tuple[float, Key] | None = None
        for skip in g:
            wider = tuple(x for x in g if x != skip)
            others = Tally()
            others.merge(groups[wider])
            others.merge(groups[g], -1)
            # Nothing else is in the wider group: the detail adds no information, so leave it out.
            p = higher(groups[g].stuck, groups[g].n, others.stuck, others.n) if others.n else 1.0
            if weakest is None or p > weakest[0]:
                weakest = (p, wider)
        if weakest is None or weakest[0] < 0.0001:
            break
        g = weakest[1]
    return g, groups[g]


def _too_small(groups: Mapping[Any, Tally], dims: list[str], total: Tally, settings: Settings) -> list[dict[str, Any]]:
    """Groups that look terrible but hold too few journeys to say so."""
    rows = [(t.rate, t.n, g) for g, t in groups.items() if 5 <= t.n < settings.fewest and t.rate >= max(0.6, total.rate + 0.25)]
    out: list[dict[str, Any]] = []
    taken: set[tuple[int, int]] = set()
    for rate, n, g in sorted(rows, key=lambda r: (-r[0] * math.sqrt(r[1]), len(r[2]))):
        if (n, round(rate * n)) in taken:
            continue
        taken.add((n, round(rate * n)))
        low, high = wilson(rate * n, n)
        group = {dims[i]: v for i, v in g}
        out.append({"title": title(group), "journeys": n, "rate": rate, "low": low, "high": high})
        if len(out) == 3:
            break
    return out


def weekly(journeys: Iterable[Journey], first: float, weeks: int) -> list[list[int]]:
    """For each week: journeys, and how many of them got stuck."""
    out = [[0, 0] for _ in range(weeks)]
    for j in journeys:
        i = int((j.start - first) // WEEK)
        if 0 <= i < weeks:
            out[i][0] += 1
            out[i][1] += j.stuck
    return out


def began(series: list[list[int]]) -> int | None:
    """The week in which a problem clearly began, if there is one."""
    best: tuple[float, int] | None = None
    tried = 0
    for i in range(3, len(series) - 2):
        a, b = Tally(sum(n for n, _ in series[:i]), sum(s for _, s in series[:i])), Tally(sum(n for n, _ in series[i:]), sum(s for _, s in series[i:]))
        if a.n < 20 or b.n < 20:
            continue
        tried += 1
        if b.rate - a.rate >= 0.12:
            e = _evidence(a, b)
            if best is None or e > best[0]:
                best = (e, i)
    if best is None:
        return None
    chance = 2 * (1 - Z.cdf(math.sqrt(2 * best[0])))
    return best[1] if chance * tried < 0.001 else None


def describe(i: int, f: Found, first: float, weeks: int, settings: Settings) -> dict[str, Any]:
    """Everything the page says about one problem, as numbers."""
    own, rest = f.own, f.rest
    series = weekly(f.journeys, first, weeks)
    start = began(series)
    before = None
    now = f.journeys
    span = weeks
    if start is not None:
        a, b = series[:start], series[start:]
        before = {"week": day(first + start * WEEK), "before": sum(s for _, s in a) / sum(n for n, _ in a), "after": sum(s for _, s in b) / sum(n for n, _ in b)}
        now, span = [j for j in f.journeys if j.start >= first + start * WEEK], weeks - start
    t = Tally()
    for j in now:
        t.add(j, settings.costs)
    per_month = MONTH / max(1, span)
    usual = rest.cost / rest.n if rest.n else 0.0
    more = t.cost / t.n - usual
    half = 1.96 * math.sqrt(t.spread + rest.spread)
    low, high = wilson(own.stuck, own.n)
    gap = newcombe(own.stuck, own.n, rest.stuck, rest.n) if rest.n else (0.0, 0.0)
    back = [j for j in f.journeys if j.came_back]
    first_solved = sum(j.contacts[0].solved is True for j in f.journeys)
    wrong = sum(j.contacts[0].solved is True and j.came_back for j in f.journeys)
    then = Counter(j.contacts[1].channel for j in back)
    return {
        "id": f"p{i + 1}", "title": title(f.group), "group": f.group, "journeys": own.n, "customers": len({j.customer for j in f.journeys}), "stuck": own.stuck,
        "rate": own.rate, "low": low, "high": high, "usual": rest.rate, "gap": [own.rate - rest.rate, *gap], "began": before,
        "never": sum(not j.solved for j in f.journeys) / own.n, "back": len(back) / own.n,
        "false_solved": {"count": wrong, "of": first_solved, "rate": wrong / first_solved if first_solved else 0.0},
        "contacts": sum(len(j.contacts) for j in f.journeys) / own.n, "days": median((j.end - j.start) / DAY for j in back) if back else 0.0,
        "then": [[c, n / len(back)] for c, n in then.most_common(3)] if back else [],
        "month": {"journeys": t.n * per_month, "stuck": max(0.0, t.stuck - t.n * rest.rate) * per_month, "contacts": max(0.0, t.extra - t.n * (rest.extra / rest.n if rest.n else 0)) * per_month, "cost": max(0.0, more) * t.n * per_month, "low": max(0.0, more - half) * t.n * per_month, "high": max(0.0, more + half) * t.n * per_month},
        "weeks": [[n, s] for n, s in series],
    }


def why(p: Mapping[str, Any], others: Mapping[str, float]) -> list[str]:
    """What sets this group apart, in sentences. Only differences that are large."""
    out = []
    f = p["false_solved"]
    if f["of"] >= 30 and f["rate"] >= others["false_solved"] + 0.12:
        out.append(f"Closed too early. {f['rate']:.0%} of the contacts that were marked solved the first time were not: the customer came back. Elsewhere it is {others['false_solved']:.0%}.")
    first_try = 1 - (f["of"] / p["journeys"])
    if first_try >= others["not_first"] + 0.10:
        out.append(f"The first contact often cannot solve it. {first_try:.0%} of first contacts ended without a solution. Elsewhere it is {others['not_first']:.0%}.")
    if p["then"] and "channel" in p["group"] and p["then"][0][0] != p["group"]["channel"] and p["then"][0][1] >= 0.4:
        out.append(f"Customers give up on this channel. {p['then'][0][1]:.0%} of those who came back went to: {label('channel', p['then'][0][0]).lower()}.")
    if p["began"]:
        b = p["began"]
        out.append(f"It has a start date. The share jumped from {b['before']:.0%} to {b['after']:.0%} in the week of {b['week']}. Ask what changed then.")
    if p["never"] >= others["never"] + 0.10:
        out.append(f"Many never get an answer. {p['never']:.0%} of these journeys ended unsolved. Elsewhere it is {others['never']:.0%}.")
    if not out:
        out.append("No single step stands out. Read a few journeys below to see what they have in common.")
    return out
