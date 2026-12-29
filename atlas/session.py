"""One open table of contacts, and every question the pages ask about it."""

from __future__ import annotations

import csv
import io
from collections import Counter, defaultdict
from collections.abc import Mapping
from statistics import fmean
from typing import Any

from . import plan as planning
from . import proof, sql, watch
from .journeys import join
from .model import CHANNELS, COSTS, DAY, Contact, Journey, Problem, Settings, day, when
from .problems import DIMS, MONTH, Found, describe, find, finished, label, matches, title, why
from .read import Reading, read
from .reasons import REASONS
from .stats import welch, wilson

STEPS = 4  # the map shows contacts 1, 2, 3, and 4 or more


def stamp(hours: float) -> str:
    return when(hours + 1e-6).strftime("%Y-%m-%d %H:%M")


class Session:
    def __init__(self, reading: Reading, settings: Settings | None = None, changes: list[dict[str, Any]] | None = None) -> None:
        self.reading, self.settings = reading, settings or Settings()
        self.changes = changes or []
        self._work()

    @classmethod
    def of(cls, text: str, columns: dict[str, str] | None = None, settings: Settings | None = None) -> Session:
        return cls(read(text, columns), settings)

    def _work(self) -> None:
        s = self.settings
        for c in {x.channel for x in self.reading.contacts}:
            s.costs.setdefault(c, COSTS.get(c, 0.0))
        self.journeys: list[Journey] = join(self.reading.contacts, s)
        self.done = finished(self.journeys)
        if not self.done:
            raise Problem(f"All journeys are still open, because the data covers less than {s.gap_days:g} days. Use a longer period.")
        self.first, self.weeks = watch.full_weeks(self.journeys, s)
        self.found: list[Found]
        self.found, self.small, self.rest = find(self.journeys, s)
        self._others = self._traits([j for j in self.done if not any(matches(j, f.group) for f in self.found)] or self.done)
        self.problems: list[dict[str, Any]] = []
        for i, f in enumerate(self.found):
            p = describe(i, f, self.first, max(1, self.weeks), s)
            p["why"] = why(p, self._others)
            self.problems.append(p)
        self.problems.sort(key=lambda p: -p["month"]["contacts"])
        for i, p in enumerate(self.problems):
            p["id"] = f"p{i + 1}"

    def set(self, settings: Settings) -> None:
        self.settings = settings
        self._work()

    @staticmethod
    def _traits(js: list[Journey]) -> dict[str, float]:
        first = sum(j.contacts[0].solved is True for j in js)
        return {
            "false_solved": sum(j.contacts[0].solved is True and j.came_back for j in js) / first if first else 0.0,
            "not_first": 1 - first / len(js),
            "never": sum(not j.solved for j in js) / len(js),
        }

    # ---- what each page needs -------------------------------------------------------------

    def _span(self) -> float:
        """How many weeks the finished journeys cover."""
        return max(1.0, (max(j.start for j in self.done) - min(j.start for j in self.done)) / (7 * DAY))

    def overview(self) -> dict[str, Any]:
        d, s = self.done, self.settings
        n = len(d)
        stuck = sum(j.stuck for j in d)
        month = MONTH / self._span()
        extra = sum(sum(s.costs.get(c.channel, 0) for c in j.contacts[1:]) for j in d)
        scored = [[j.score for j in d if j.score is not None and j.came_back == b] for b in (False, True)]
        mood = None
        if min(len(x) for x in scored) >= 20:
            gap, low, high, _ = welch(scored[0], scored[1])
            mood = {"once": fmean(scored[0]), "back": fmean(scored[1]), "gap": gap, "low": low, "high": high, "answers": sum(map(len, scored))}
        low, high = wilson(stuck, n)
        real = [c for c in self.reading.contacts if c.channel != "survey"]
        return {
            "contacts": len(real), "customers": len({j.customer for j in self.journeys}), "journeys": n, "open": len(self.journeys) - n,
            "from": day(min(j.start for j in self.journeys)), "to": day(max(j.end for j in self.journeys)), "weeks": self.weeks,
            "stuck": {"count": stuck, "rate": stuck / n, "low": low, "high": high}, "back": sum(j.came_back for j in d) / n, "never": sum(not j.solved for j in d) / n,
            "false_solved": self._traits(d)["false_solved"], "contacts_each": sum(len(j.contacts) for j in d) / n,
            "extra": {"contacts": sum(len(j.contacts) - 1 for j in d) * month, "cost": extra * month}, "mood": mood,
            "problems": self.problems, "explained": sum(p["journeys"] * (p["rate"] - p["usual"]) for p in self.problems) / stuck if stuck else 0.0, "small": self.small,
            "notes": self.reading.notes, "settings": s.json(), "changes": self.changes, "names": self.names(),
        }

    def names(self) -> dict[str, Any]:
        """Every value a person can choose from, with its label."""
        out: dict[str, Any] = {}
        for d in DIMS:
            count = Counter(getattr(j, d) for j in self.done if getattr(j, d))
            out[d] = [{"id": v, "name": label(d, v), "count": n} for v, n in count.most_common(40)]
        return out

    def _group(self, group: Mapping[str, str] | None) -> list[Journey]:
        return [j for j in self.done if matches(j, group)] if group else self.done

    def map(self, group: Mapping[str, str] | None = None) -> dict[str, Any]:
        """How customers travel: one station for each channel and step, and the lines between them."""
        js = self._group(group)
        at: Counter[tuple[int, str]] = Counter()
        ends: dict[tuple[int, str], list[int]] = defaultdict(lambda: [0, 0])
        moves: Counter[tuple[int, str, str]] = Counter()
        for j in js:
            cs = j.contacts
            for i, c in enumerate(cs[:STEPS]):
                at[i, c.channel] += 1
                if i < STEPS - 1 and i + 1 < len(cs):
                    moves[i, c.channel, cs[i + 1].channel] += 1
            k = min(len(cs), STEPS) - 1
            ends[k, cs[k].channel][0 if j.solved else 1] += 1
        order = {c: i for i, c in enumerate([*CHANNELS, *sorted({c for _, c in at} - set(CHANNELS))])}
        channels = sorted({c for _, c in at}, key=lambda c: order[c])
        return {
            "journeys": len(js), "channels": [{"id": c, "name": label("channel", c)} for c in channels],
            "stations": [{"step": i, "channel": c, "count": n, "solved": ends[i, c][0], "gave_up": ends[i, c][1]} for (i, c), n in sorted(at.items())],
            "lines": [{"step": i, "from": a, "to": b, "count": n} for (i, a, b), n in moves.most_common()],
            "stuck": sum(j.stuck for j in js), "solved": sum(j.solved for j in js), "steps": [sum(n for (i, _), n in at.items() if i == k) for k in range(STEPS)],
        }

    def problem(self, pid: str) -> dict[str, Any]:
        p = next((p for p in self.problems if p["id"] == pid), None)
        if p is None:
            raise Problem("This problem is no longer in the list.")
        f = next(f for f in self.found if f.group == p["group"])
        # The journeys most like the typical one: stuck, with words to read, and near the usual length.
        stuck = [j for j in f.journeys if j.stuck]
        length = fmean(len(j.contacts) for j in stuck) if stuck else 1
        told = sorted(stuck, key=lambda j: (-min(2, sum(bool(c.text) for c in j.contacts)), abs(len(j.contacts) - length - 0.5), -j.start))
        words: list[str] = []
        for j in reversed(f.journeys):
            for c in j.contacts:
                if c.text and c.text not in words and len(words) < 40:
                    words.append(c.text)
        return {**p, "from": day(self.first), "examples": [self.show(j) for j in told[:3]], "words": words, "others": self._others}

    @staticmethod
    def show(j: Journey) -> dict[str, Any]:
        return {"customer": j.customer, "product": j.product, "region": j.region, "reason": label("reason", j.reason), "stuck": j.stuck, "solved": j.solved, "open": j.open, "score": j.score, "cost": j.cost,
                "contacts": [{"time": stamp(c.at), "channel": c.channel, "name": label("channel", c.channel), "solved": c.solved, "text": c.text} for c in j.contacts]}

    def customer(self, who: str) -> list[dict[str, Any]]:
        mine = [j for j in self.journeys if j.customer.lower() == who.strip().lower()]
        return [self.show(j) for j in reversed(mine)][:20]

    def longest(self, group: Mapping[str, str] | None = None, most: int = 8) -> list[dict[str, Any]]:
        """Journeys that took the most contacts and are not solved. Someone should call these people."""
        js = [j for j in self.journeys if (not group or matches(j, group)) and not j.solved and j.came_back]
        return [self.show(j) for j in sorted(js, key=lambda j: (-len(j.contacts), -j.end))[:most]]

    def plan(self, choices: Mapping[str, Mapping[str, float]], budget: float, months: int = 12) -> dict[str, Any]:
        return planning.choose(self.problems, choices, budget, months)

    def check(self, change: Mapping[str, Any]) -> dict[str, Any]:
        return proof.check(self.journeys, change)

    def trial(self, change: Mapping[str, Any], effect: float) -> dict[str, Any]:
        return proof.trial(self.journeys, change, effect)

    def watch(self, group: Mapping[str, str] | None = None) -> dict[str, Any]:
        js = self._group(group)
        rows = [watch.follow(m, js, self.first, self.weeks) for m in watch.MEASURES]
        for r in rows:
            r["next"] = watch.ahead([w["value"] for w in r["weeks"]], most=1.0 if r["kind"] == "share" else 10.0 if r["id"] == "score" else 99.0) if r["state"] != "few" else None
        return {"measures": rows, "weeks": self.weeks, "journeys": len(js)}

    def windows(self) -> list[dict[str, Any]]:
        """Does the choice of days change the story? Join again with a shorter and a longer wait."""
        out = []
        for days in sorted({3.0, self.settings.gap_days, 14.0}):
            s = Settings.of({**self.settings.json(), "gap_days": days})
            js = join(self.reading.contacts, s) if days != self.settings.gap_days else self.journeys
            d = finished(js)
            if d:
                out.append({"days": days, "rate": sum(j.stuck for j in d) / len(d), "problems": [title(f.group) for f in (find(js, s)[0] if days != self.settings.gap_days else self.found)]})
        return out

    # ---- files to take away ---------------------------------------------------------------

    def contacts_csv(self) -> str:
        """The cleaned contacts: one row each, reasons filled in, personal details hidden, no message text."""
        out = io.StringIO()
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["nr", "customer", "time", "channel", "product", "reason", "reason_from_text", "solved", "region", "score"])
        for i, c in enumerate(self.reading.contacts):
            w.writerow([i, _safe(c.customer), when(c.at + 1e-7).strftime("%Y-%m-%d %H:%M:%S"), c.channel, _safe(c.product), _safe(c.reason), str(c.guessed).lower(), "" if c.solved is None else str(c.solved).lower(), _safe(c.region), "" if c.score is None else c.score])
        return out.getvalue()

    def journeys_csv(self) -> str:
        """One row per journey, ready for Power BI, Tableau or Excel."""
        out = io.StringIO()
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["Customer", "Product", "Region", "Reason", "Started", "Ended", "Contacts", "Path", "First channel", "Solved", "Stuck", "Marked solved too early", "Still open", "Cost", "Survey score", "Problem"])
        for j in self.journeys:
            p = next((p["title"] for p in self.problems if matches(j, p["group"])), "")
            w.writerow([_safe(j.customer), _safe(j.product), _safe(j.region), _safe(label("reason", j.reason)), stamp(j.start), stamp(j.end), len(j.contacts), " > ".join(label("channel", c.channel) for c in j.contacts), label("channel", j.channel),
                        *("Yes" if x else "No" for x in (j.solved, j.stuck, j.false_solved, j.open)), round(j.cost, 2), "" if j.score is None else j.score, _safe(p)])
        return out.getvalue()

    def sql(self, pid: str | None = None) -> dict[str, Any]:
        group = next((p["group"] for p in self.problems if p["id"] == pid), None)
        return {"queries": sql.queries(self.settings, group), "script": sql.script(self.settings, group)}


def _safe(text: str) -> str:
    """A cell that starts like a formula would run in Excel."""
    return "'" + text if text[:1] in "=+-@\t\r" and text else text


__all__ = ["REASONS", "Contact", "Session"]
