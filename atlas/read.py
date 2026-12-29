"""Turn a table of contacts into contacts ATLAS can use, and say what was wrong with the table."""

from __future__ import annotations

import csv
import io
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from .model import EPOCH, Contact, Problem
from .reasons import REASONS, mask, read_reason

MOST_ROWS = 200_000
FIELDS = {
    "customer": ("Customer number", "customer_id customer client_id client member_id member account_id user_id contact_id caller_id"),
    "time": ("Date and time", "time timestamp date datetime created_at created contact_time event_timestamp started_at opened_at contact_date"),
    "channel": ("Channel", "channel source contact_channel medium touchpoint origin"),
    "product": ("Product", "product product_involved product_type service line_of_business account_type"),
    "reason": ("Reason", "reason issue_category issue category contact_reason topic case_type subject"),
    "solved": ("Solved or not", "solved resolved resolved_flag resolution resolution_status status outcome first_contact_resolution"),
    "text": ("What the customer said", "text text_content message description notes comment transcript feedback body details"),
    "region": ("Region or team", "region area state branch_region location market team country"),
    "score": ("Survey score", "score nps nps_score csat rating satisfaction survey_score"),
}
NEEDED = ("customer", "time", "channel")
WORDS = {
    "phone": "phone call calls call_center contact_center voice ivr telephone inbound",
    "branch": "branch store in_person walk_in office visit counter teller",
    "website": "website web online online_banking portal internet browser",
    "app": "app mobile mobile_app ios android application",
    "chat": "chat live_chat webchat messenger sms text_message whatsapp bot",
    "email": "email e_mail mail letter form",
    "survey": "survey nps feedback_survey questionnaire",
}
CHANNEL = {w: c for c, ws in WORDS.items() for w in ws.split()}
YES = {"yes", "y", "true", "t", "1", "resolved", "solved", "closed", "complete", "completed", "fixed", "done"}
NO = {"no", "n", "false", "f", "0", "unresolved", "unsolved", "open", "pending", "escalated", "not resolved", "in progress", "failed"}


def key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.strip().lower()).strip("_")


def table(text: str) -> tuple[list[str], list[list[str]]]:
    text = text.lstrip("\ufeff")
    if not text.strip():
        raise Problem("The file is empty.")
    first = text.split("\n", 1)[0]
    mark = max(",;\t|", key=first.count)
    if not first.count(mark):
        raise Problem("This does not look like a table. Save it as a CSV file with one row per contact.")
    csv.field_size_limit(1_000_000)
    try:
        rows = [r for r in csv.reader(io.StringIO(text), delimiter=mark) if any(x.strip() for x in r)]
    except csv.Error as e:
        raise Problem(f"The file could not be read: {e}.") from None
    if len(rows) < 2:
        raise Problem("The file has column names but no contacts.")
    if len(rows) - 1 > MOST_ROWS:
        raise Problem(f"This file has {len(rows) - 1:,} rows. ATLAS reads up to {MOST_ROWS:,} here. Use fewer months.")
    return [h.strip() for h in rows[0]], rows[1:]


def guess(header: list[str], rows: list[list[str]] | None = None) -> dict[str, str]:
    """Match the file's columns to the ones ATLAS needs: first by name, then by what is in them."""
    keys = {key(h): h for h in header}
    out: dict[str, str] = {}

    def free(h: str) -> bool:
        return h not in out.values()

    for f, (_, names) in FIELDS.items():
        hit = next((keys[n] for n in names.split() if n in keys and free(keys[n])), None)
        if hit is None:
            hit = next((h for k, h in keys.items() if free(h) and any(k.endswith("_" + n) or k.startswith(n + "_") for n in names.split()[:3])), None)
        if hit:
            out[f] = hit
    for h in header:
        if "customer" not in out and free(h) and re.match(r"(customer|client|member|account|user|caller|policy)(_?(no|nr|num|number|id|key|ref|code))?$", key(h)):
            out["customer"] = h
    if rows:
        dates = Dates()
        tests = {"time": lambda v: dates.read(v) is not None, "channel": lambda v: key(v) in CHANNEL, "solved": lambda v: _solved(v) is not None}
        for f, test in tests.items():
            best, most = "", 0.8
            for i, h in enumerate(header):
                values = [r[i].strip() for r in rows[:300] if i < len(r) and r[i].strip()]
                # The match by name must hold up: a "status" column full of dates is not a status.
                share = sum(map(test, values)) / len(values) if values else 0.0
                if out.get(f) == h and share >= 0.5:
                    best = h
                    break
                if share > most and (free(h) or out.get(f) == h):
                    best, most = h, share
            if best:
                out[f] = best
    return out


@dataclass
class Dates:
    """Work out once whether 03/04 means March or April, and remember it."""

    day_first: bool = False
    unclear: bool = False

    @classmethod
    def learn(cls, samples: list[str]) -> Dates:
        pairs = [(int(m[1]), int(m[2])) for s in samples if (m := re.match(r"\s*(\d{1,2})[/.-](\d{1,2})[/.-]\d{2,4}", s))]
        if not pairs:
            return cls()
        if any(a > 12 for a, _ in pairs):
            return cls(day_first=True)
        return cls(unclear=not any(b > 12 for _, b in pairs))

    def read(self, text: str) -> float | None:
        s = text.strip().replace("Z", "+00:00")
        try:
            d = datetime.fromisoformat(s)
        except ValueError:
            m = re.match(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})(?:[ ,T]+(\d{1,2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?\s*([AaPp][Mm])?)?$", s)
            if not m:
                return None
            a, b, y = int(m[1]), int(m[2]), int(m[3])
            day, month = (a, b) if self.day_first else (b, a)
            hour = int(m[4] or 0)
            if m[7]:
                hour = hour % 12 + (12 if m[7].lower() == "pm" else 0)
            try:
                d = datetime(y + 2000 if y < 100 else y, month, day, hour, int(m[5] or 0), int(m[6] or 0))
            except ValueError:
                return None
        d = d.astimezone(UTC) if d.tzinfo else d.replace(tzinfo=UTC)
        return (d - EPOCH).total_seconds() / 3600 if 1990 <= d.year <= 2100 else None


@dataclass
class Reading:
    contacts: list[Contact]
    notes: list[dict[str, Any]] = field(default_factory=list)
    rows: int = 0
    guessed: int = 0

    def note(self, count: int, text: str, bad: bool = False) -> None:
        if count:
            self.notes.append({"count": count, "text": text, "bad": bad})


def _solved(text: str) -> bool | None:
    t = re.sub(r"[\s_-]+", " ", text.strip().lower())
    return True if t in YES else False if t in NO else None


def _reason(text: str) -> str:
    k = key(text)
    if k in REASONS:
        return k
    by_name = {key(v): r for r, v in REASONS.items()}
    return by_name.get(k, text.strip()[:60])


def read(text: str, columns: dict[str, str] | None = None) -> Reading:
    header, rows = table(text)
    cols = {f: c for f, c in (columns or guess(header, rows)).items() if c in header and f in FIELDS}
    missing = [FIELDS[f][0].lower() for f in NEEDED if f not in cols]
    if missing:
        raise Problem(f"Choose the column for: {', '.join(missing)}.")
    at = {f: header.index(c) for f, c in cols.items()}

    def cell(r: list[str], f: str) -> str:
        i = at.get(f, -1)
        return r[i].strip() if 0 <= i < len(r) else ""

    dates = Dates.learn([cell(r, "time") for r in rows[:2000]])
    out, seen, bad, twice, odd = Reading([], rows=len(rows)), set(), 0, 0, Counter[str]()
    texts: dict[str, str] = {}
    for r in rows:
        who, t = cell(r, "customer"), dates.read(cell(r, "time"))
        if not who or t is None:
            bad += 1
            continue
        raw = cell(r, "channel")
        channel = CHANNEL.get(key(raw)) or key(raw)[:20]
        if not channel:
            bad += 1
            continue
        if channel not in WORDS:
            odd[raw] += 1
        try:
            score: float | None = float(cell(r, "score"))
        except ValueError:
            score = None
        told, words = cell(r, "reason"), mask(cell(r, "text"))[:600]
        c = Contact(who, t, channel, cell(r, "product")[:60], _reason(told) if told else "", _solved(cell(r, "solved")), words, cell(r, "region")[:60], score)
        mark = (who, t, channel, c.product, words)
        if mark in seen:
            twice += 1
            continue
        seen.add(mark)
        if not c.reason and words and channel != "survey":
            if words not in texts:
                texts[words] = read_reason(words)
            c.reason, c.guessed = texts[words], bool(texts[words])
            out.guessed += c.guessed
        out.contacts.append(c)
    real = [c for c in out.contacts if c.channel != "survey"]
    if not real:
        raise Problem("No usable contacts were found. Check that the date and customer columns are the right ones.")
    names = {c.channel for c in real}
    if len(names) > 8:
        raise Problem(f"The channel column has {len(names)} different values. Choose the column that says phone, branch, website or app.")
    out.note(bad, "rows were left out, because the customer, the date or the channel is missing or unreadable", True)
    out.note(twice, "rows were there twice and are counted once")
    out.note(int(dates.unclear), "Dates like 03/04 were read as month first. If that is wrong, use dates like 2026-04-03.", True)
    out.note(out.guessed, "contacts had no reason, so it was read from the text")
    out.note(sum(not c.reason for c in real), "contacts have no clear reason. They stay in every total")
    out.note(sum(c.solved is None for c in real), "contacts do not say whether they were solved. They count as not solved", True)
    out.note(sum(odd.values()), f"contacts use a channel name ATLAS does not know ({', '.join(list(odd)[:3])}). They are kept under that name")
    return out
