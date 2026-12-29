"""The things ATLAS talks about: a contact, a journey, and the choices a person can change."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any

DAY = 24.0
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
CHANNELS = {"phone": "Phone", "branch": "Branch", "website": "Website", "app": "App", "chat": "Chat", "email": "Email"}
# What one contact costs the company. These are examples to start from, and every one can be changed on the page.
COSTS = {"phone": 8.0, "branch": 14.0, "website": 0.5, "app": 0.5, "chat": 5.0, "email": 5.0}


class Problem(ValueError):
    """Something a person can put right. The text is shown to them."""


def when(hours: float) -> datetime:
    return EPOCH + timedelta(hours=hours)


def day(hours: float) -> str:
    return when(hours).date().isoformat()


def hours_of(text: str) -> float:
    d = date.fromisoformat(text)
    return (datetime(d.year, d.month, d.day, tzinfo=UTC) - EPOCH).total_seconds() / 3600


@dataclass(slots=True)
class Contact:
    customer: str
    at: float  # hours since 1970
    channel: str
    product: str = ""
    reason: str = ""
    solved: bool | None = None
    text: str = ""
    region: str = ""
    score: float | None = None
    guessed: bool = False  # the reason was read from the text


@dataclass(slots=True)
class Journey:
    contacts: list[Contact]
    open: bool  # the data ends before we can know how this one went
    reason: str
    cost: float
    score: float | None = None

    @property
    def customer(self) -> str:
        return self.contacts[0].customer

    @property
    def start(self) -> float:
        return self.contacts[0].at

    @property
    def end(self) -> float:
        return self.contacts[-1].at

    @property
    def product(self) -> str:
        return self.contacts[0].product

    @property
    def region(self) -> str:
        return self.contacts[0].region

    @property
    def channel(self) -> str:
        return self.contacts[0].channel

    @property
    def came_back(self) -> bool:
        return len(self.contacts) > 1

    @property
    def solved(self) -> bool:
        return self.contacts[-1].solved is True

    @property
    def stuck(self) -> bool:
        """The customer had to come back, or left without an answer."""
        return self.came_back or not self.solved

    @property
    def switches(self) -> int:
        return sum(a.channel != b.channel for a, b in zip(self.contacts, self.contacts[1:], strict=False))

    @property
    def false_solved(self) -> int:
        """Contacts that were closed as solved, although the customer came back about the same thing."""
        return sum(c.solved is True for c in self.contacts[:-1])


@dataclass(slots=True)
class Settings:
    gap_days: float = 7.0
    costs: dict[str, float] = field(default_factory=lambda: dict(COSTS))
    fewest: int = 60  # a group with fewer journeys is never called a problem

    @classmethod
    def of(cls, data: dict[str, Any] | None) -> Settings:
        s = cls()
        if data:
            s.gap_days = min(60.0, max(0.5, float(data.get("gap_days", s.gap_days))))
            s.fewest = min(1000, max(20, int(data.get("fewest", s.fewest))))
            for k, v in (data.get("costs") or {}).items():
                s.costs[str(k)] = min(10_000.0, max(0.0, float(v)))
        return s

    def json(self) -> dict[str, Any]:
        return asdict(self)
