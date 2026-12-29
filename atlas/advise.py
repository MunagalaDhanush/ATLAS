"""What the companion says. It reads the results and follows fixed rules, so it needs no AI."""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from .help import HELP
from .problems import label
from .session import Session


def pct(x: float) -> str:
    return f"{x * 100:.0f} in 100"


def money(x: float) -> str:
    return f"${x:,.0f}"


def long_day(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def _tip(text: str, why: str = "", button: str = "", go: str = "", item: str = "") -> dict[str, str]:
    return {"text": text, "why": why, "button": button, "go": go, "item": item}


def advise(s: Session | None, place: str, item: str | None = None, seen: dict[str, Any] | None = None) -> dict[str, Any]:
    """`place` is home, map, problems, plan, proof, watch or share. `seen` is what the page itself worked out."""
    seen = seen or {}
    if s is None or place == "home":
        return {"mood": "idle", "say": "I join every contact a customer made into one journey, and show you where people get stuck.", "tips": [], "asks": ["What does ATLAS do?", "Who is it for at work?", "What data do I need?", "Is my data uploaded?"]}
    ps, tips, mood = s.problems, [], "idle"
    top = ps[0] if ps else None
    n = len(s.done)
    rate = sum(j.stuck for j in s.done) / n
    if place == "map":
        g = seen.get("group")
        if g:
            js = s._group(g)
            r = sum(j.stuck for j in js) / len(js) if js else 0
            say = f"This map now shows {len(js):,} journeys. {pct(r)} got stuck." + (" That is too few to say much." if len(js) < s.settings.fewest else f" For everyone it is {pct(rate)}.")
        else:
            say = f"{pct(rate)} customers had to come back or left without an answer. The further right a line runs, the more tries it took."
        if top:
            tips.append(_tip(f"Start with: {top['title']}.", f"{pct(top['rate'])} get stuck there.", "Open this problem", "problems", top["id"]))
        asks = ["When is a customer stuck?", "Where do most people go next?", "How are contacts joined into a journey?", "Why are the last days left out?"]
    elif place == "problems":
        p = next((p for p in ps if p["id"] == item), None)
        if p:
            mood = "review"
            say = p["why"][0]
            if p["began"]:
                tips.append(_tip(f"Look for a change around {long_day(p['began']['week'])}.", "A new version, a new rule or a new team is a likely place to start."))
            if p["false_solved"]["rate"] >= 0.2:
                tips.append(_tip("Listen to five closed contacts.", "Check what the team told the customer before closing."))
            tips.append(_tip("See what a repair would save.", f"At most {money(p['month']['cost'])} a month, and {p['month']['contacts']:,.0f} fewer contacts.", "Open the plan", "plan"))
            asks = ["What makes this group different?", "How sure is this?", "What does this cost?", "What should I check first?"]
        elif top:
            say = f"{len(ps)} {'problem stands' if len(ps) == 1 else 'problems stand'} out. The first one causes the most extra contacts."
            asks = ["How does ATLAS find a problem?", "What should I fix first?", "What does too few to say mean?", "Does it matter that I chose 7 days?"]
        else:
            say = "No group stands out from the rest. Either customers get stuck everywhere alike, or there are too few journeys to tell."
            asks = ["How does ATLAS find a problem?", "What does too few to say mean?", "What data do I need?"]
    elif place == "plan":
        chosen = seen.get("chosen") or []
        if not ps:
            say = "There is nothing to plan yet, because no problem stands out."
        elif not seen.get("priced"):
            say = "Fill in what each repair would cost. A rough number is enough to compare them."
        elif chosen:
            names = [p["title"].split(",")[0].lower() for p in ps if p["id"] in chosen]
            say = f"With this budget I would do: {'; '.join(names)}. It saves about {money(seen.get('save', 0))} a month."
        else:
            say = "None of these repairs earns its price back in this time. A lower price or a longer time would change that."
        tips.append(_tip("Check the price per contact.", "The prices are examples until you put in your own."))
        asks = ["Where do the costs come from?", "What should I fix first?", "What if the repair only works halfway?"]
    elif place == "proof":
        v = seen.get("verdict")
        say = {"worked": "This is good evidence. The other customers did not improve in the same way.", "worse": "Stop and look. The customers who got this change are worse off than the others.", "nothing": "Honest results save money too. You can stop paying for this one.",
               "unclear": "Do not decide yet. The usual ups and downs are still larger than any effect.", "few": "There is not enough on both sides of the date yet."}.get(str(v), "Tell me what you changed, where and when. I compare it with customers who did not get the change.")
        asks = ["How does ATLAS know that a fix worked?", "Why does it say too early to say?", "Does ATLAS prove what causes a problem?"]
    elif place == "watch":
        bad = seen.get("worse") or []
        say = f"Look at: {', '.join(x.lower() for x in bad)}. This is more than the usual up and down." if bad else "Nothing has moved more than usual in the last weeks. A calm chart is a result too."
        hidden = next((p for p in ps if p["began"]), None)
        if hidden and not seen.get("group"):
            tips.append(_tip("A total can hide a problem.", f"{hidden['title']} got much worse, and the total hardly moved.", "Watch that group", "watch", hidden["id"]))
        asks = ["What are the limits in the weekly chart?", "Why are the last days left out?", "What will next week look like?"]
    else:
        say = "The report is for people who will not open this site. The files are for analysts who want to check it."
        asks = ["How do I share the results?", "Does it replace Power BI or our warehouse?", "What happens to names in messages?"]
    return {"mood": mood, "say": say, "tips": tips, "asks": asks}


def facts(s: Session, item: str | None = None) -> list[str]:
    """Short statements the AI may quote. No customer numbers and no messages."""
    o = s.overview()
    out = [
        f"The data covers {long_day(o['from'])} to {long_day(o['to'])}: {o['contacts']:,} contacts, {o['customers']:,} customers, {o['journeys']:,} finished journeys.",
        f"{o['stuck']['rate']:.1%} of journeys got stuck. {o['back']:.1%} came back at least once. {o['never']:.1%} were never solved.",
        f"The average journey takes {o['contacts_each']:.2f} contacts. Repeat contacts cost about {money(o['extra']['cost'])} a month at the prices in the settings.",
        f"{o['false_solved']:.1%} of first contacts that were marked solved were followed by the same customer coming back.",
        f"A journey ends after {s.settings.gap_days:g} days without contact. A group needs at least {s.settings.fewest} journeys to be called a problem.",
    ]
    if o["mood"]:
        m = o["mood"]
        out.append(f"Survey score: {m['once']:.1f} when it was solved in one contact, {m['back']:.1f} when the customer came back.")
    for i, p in enumerate(s.problems, 1):
        m = p["month"]
        out.append(f"Problem {i}: {p['title']}. {p['rate']:.0%} of {p['journeys']:,} journeys got stuck, against {p['usual']:.0%} usually. It causes about {m['contacts']:,.0f} extra contacts and {money(m['cost'])} a month (range {money(m['low'])} to {money(m['high'])}). " + " ".join(p["why"]))
        if p["then"]:
            out.append(f"In problem {i}, customers who came back went next to: " + ", ".join(f"{label('channel', c)} {x:.0%}" for c, x in p["then"]) + ".")
    if not s.problems:
        out.append("No group of customers stands out as a problem.")
    for x in s.small:
        out.append(f"Too few to say: {x['title']}, {x['journeys']} journeys, {x['rate']:.0%} stuck, could really be {x['low']:.0%} to {x['high']:.0%}.")
    for d in ("reason", "channel", "product", "region"):
        rows = []
        for v in o["names"][d][:12]:
            js = [j for j in s.done if getattr(j, d) == v["id"]]
            rows.append(f"{v['name']} {sum(j.stuck for j in js) / len(js):.0%} of {len(js):,}")
        if rows:
            out.append(f"Stuck by {'first channel' if d == 'channel' else d}: " + ", ".join(rows) + ".")
    if item and any(p["id"] == item for p in s.problems):
        i = next(k for k, p in enumerate(s.problems, 1) if p["id"] == item)
        out.insert(0, f"The person is looking at problem {i}: {s.problems[i - 1]['title']}.")
    return out


STOP = {"a", "an", "the", "is", "are", "was", "were", "do", "does", "did", "i", "my", "me", "we", "our", "you", "your", "it", "its", "this", "that", "these", "those", "of", "to", "in", "on", "at", "for", "from", "with", "and", "or", "be", "been", "can", "could", "should", "would", "will", "what", "how", "why", "when", "which", "who", "there", "have", "has", "had", "not"}


def _words(text: str) -> set[str]:
    return {re.sub(r"(ies|es|s|ed|ing)$", "", w) for w in re.findall(r"[a-z]+|\d+", text.lower()) if w not in STOP}


def reply(s: Session | None, question: str, place: str, item: str | None = None) -> dict[str, Any]:
    q = question.lower()
    p = next((p for p in s.problems if p["id"] == item), None) if s else None
    top = p or (s.problems[0] if s and s.problems else None)

    def sure(*text: str) -> dict[str, Any]:
        return {"text": [t for t in text if t], "sure": True}

    if s:
        if re.search(r"fix first|start with|most important|biggest problem|worst", q):
            if not top:
                return sure("No problem stands out, so there is nothing to put first.")
            a = s.problems[0]
            return sure(f"{a['title']}. It causes the most extra contacts: about {a['month']['contacts']:,.0f} a month.", "The plan page can also weigh what each repair costs.")
        if re.search(r"check first|look at first|where do i start", q) and p:
            first = f"Find out what changed around {long_day(p['began']['week'])}." if p["began"] else "Read the three journeys below, and ask the team that handles the first contact what they can and cannot do."
            return sure(first, p["why"][0])
        if re.search(r"(makes|is) this (group )?(so )?different|why (is|are) (this|they)", q) and p:
            return sure(*p["why"])
        if re.search(r"how sure|certain|confiden|by chance|luck", q) and p:
            return sure(f"Quite sure that this group is worse. {pct(p['rate'])} got stuck, and with {p['journeys']:,} journeys the true share is between {pct(p['low'])} and {pct(p['high'])}. For the rest it is {pct(p['usual'])}.", "What causes it is another question. The data shows where, not why.")
        if re.search(r"(this|it) cost|how much money|what does .*cost", q) and p:
            m = p["month"]
            return sure(f"About {money(m['cost'])} a month more than if these customers were like the rest. The range is {money(m['low'])} to {money(m['high'])}.", "It uses the price per contact from the plan page. Lost customers are not counted.")
        if re.search(r"go next|where do .*(people|customers) go", q):
            js = [j for j in s._group(p["group"] if p else None) if j.came_back]
            if js:
                count: dict[str, int] = {}
                for j in js:
                    count[j.contacts[1].channel] = count.get(j.contacts[1].channel, 0) + 1
                rows = sorted(count.items(), key=lambda x: -x[1])[:3]
                return sure("Of the customers who came back, the second contact was: " + ", ".join(f"{label('channel', c).lower()} {n / len(js):.0%}" for c, n in rows) + ".")
        if re.search(r"next week|forecast|predict", q):
            w = s.watch(p["group"] if p else None)["measures"][0]["next"]
            if w:
                return sure(f"About {pct(w['value'])} getting stuck, most likely between {pct(w['low'])} and {pct(w['high'])}.", f"The method is simple ({w['way']}). In {w['tests']} tests on past weeks it was off by {w['miss'] * 100:.1f} in 100 on average.")
            return sure("The weeks here are too few, or go up and down too much, to look ahead honestly.")
        if re.search(r"halfway|partly|only works", q):
            return sure("Move the slider of that repair. It sets how much of the gap to the usual level the repair closes. 50% is a careful guess for a first try.")
        if re.search(r"7 days|matter that i chose|other number of days", q):
            tried = s.windows()
            return sure(" ".join(f"With {r['days']:g} days: {pct(r['rate'])} stuck and {len(r['problems'])} {'problem' if len(r['problems']) == 1 else 'problems'}." for r in tried), "The list of problems stays the same, so the choice does not matter much." if len({tuple(sorted(r["problems"])) for r in tried}) == 1 else "The list changes, so choose the number of days with care.")
    mine = _words(question)
    best, score = "", 0.0
    for _, h, answer in HELP:
        theirs = _words(h)
        both = len(mine & theirs)
        x = both / max(1, len(mine | theirs)) + 0.02 * len(mine & _words(answer))
        if x > score:
            best, score = answer, x
    if best and score >= 0.42:
        return {"text": [best], "sure": True}
    if best and score >= 0.2:
        return {"text": [best], "sure": False}
    return {"text": ["I do not have an answer to that. I can explain what is on this page, or how ATLAS works."], "sure": False}
