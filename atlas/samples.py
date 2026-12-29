"""Made-up companies to try ATLAS with. The problems are planted, so what ATLAS finds can be checked."""

from __future__ import annotations

import csv
import io
import random
from datetime import datetime, timedelta
from typing import Any

SAMPLES = {
    "bank": {"title": "Harborline Bank", "says": "26 weeks of calls, branch visits, website and app contacts. Several problems are hidden in it, and one repair is already being tried."},
    "union": {"title": "Small credit union", "says": "Six weeks and about 200 customers. See what ATLAS says when there is too little to go on."},
}
REGIONS = ("Northeast", "Southeast", "Midwest", "Southwest", "West")
START = datetime(2026, 6, 1)  # a Monday
WEEKS = 26
APP_RELEASE = 13  # the week in which the new app version came out
PILOT = 15  # the week in which the call-back trial started in the West. The new phone menu (week 13) changes nothing

# product -> (share of customers' needs, {reason: weight})
NEEDS: dict[str, tuple[float, dict[str, float]]] = {
    "Checking": (0.42, {"payment_failed": 20, "payment_late": 14, "unknown_charge": 17, "locked_out": 18, "fees": 13, "cash": 8, "account": 10}),
    "Credit card": (0.30, {"card_declined": 27, "unknown_charge": 20, "card_delivery": 20, "lost_card": 14, "fees": 11, "refund": 8}),
    "Savings": (0.12, {"add_money": 34, "question": 26, "account": 22, "locked_out": 18}),
    "Car loan": (0.10, {"loan": 100}),
    "Mortgage": (0.06, {"loan": 100}),
}
START_AT = {  # where people begin, by reason
    "payment_failed": (22, 6, 22, 50), "payment_late": (30, 6, 30, 34), "unknown_charge": (52, 12, 18, 18), "locked_out": (40, 6, 26, 28),
    "fees": (34, 20, 30, 16), "cash": (40, 40, 8, 12), "account": (24, 34, 26, 16), "card_declined": (54, 8, 14, 24), "card_delivery": (30, 12, 34, 24),
    "lost_card": (58, 8, 12, 22), "refund": (40, 8, 32, 20), "add_money": (18, 24, 24, 34), "question": (30, 24, 30, 16), "loan": (34, 38, 20, 8),
}
CHANNELS = ("phone", "branch", "website", "app")
SOLVE = {"phone": 0.80, "branch": 0.86, "website": 0.74, "app": 0.74}
SAID: dict[str, tuple[str, ...]] = {
    "payment_failed": ("My transfer was rejected and I do not know why", "I tried to pay a bill and it says the payment failed", "The transfer keeps failing, please help", "Why was my transfer declined? There is enough money", "Payment did not go through again", "I sent money to my landlord and it was refused"),
    "payment_late": ("My transfer has been pending since {day}", "The money I sent has not arrived yet", "How long until my transfer goes through?", "It still says pending and the person has not received it", "The payment is still pending after two days"),
    "unknown_charge": ("There is a payment on my account that I did not make", "I do not recognize a charge of ${sum}", "I was charged twice for the same purchase", "Someone used my card, this ${sum} is not mine", "What is this direct debit? I never set it up"),
    "locked_out": ("I am locked out and cannot reset my passcode", "My PIN is blocked", "I forgot my passcode and the reset does not work", "It says too many attempts and now I cannot log in with my passcode", "How do I unblock my PIN?"),
    "fees": ("Why was I charged a fee of ${sum}?", "There is an extra fee on my statement", "I was charged a fee for a transfer", "The exchange rate on my card payment looks wrong", "Can you explain the extra charge on my statement"),
    "cash": ("The ATM did not give me the full amount", "The machine kept my card", "My cash withdrawal was declined", "I got less cash than I asked for", "The ATM says my cash withdrawal is still pending"),
    "account": ("I moved and need to change my address", "How do I update my personal details?", "I want to close my account", "Please change my phone number on the account", "I got married and need to change my name"),
    "card_declined": ("My card was declined at the store", "My card payment was declined twice today", "The card is not working anywhere", "Why does my card keep getting declined?", "Contactless stopped working on my card"),
    "card_delivery": ("My new card has not arrived", "How long does the card take to be delivered?", "How do I activate my new card?", "Still waiting for my card, it was ordered two weeks ago", "Can I track my card?"),
    "lost_card": ("I lost my card, please block it", "My wallet was stolen with the card in it", "My card is lost, what should I do?", "I think I left my card in a taxi"),
    "refund": ("The store says they refunded me but I do not see it", "Where is my refund?", "My refund is not showing up on the statement", "I want a refund for a purchase"),
    "add_money": ("The money I deposited is not in my balance", "My top up failed", "I deposited a check and the balance did not change", "The automatic top up did not work", "Can I add money with a card?"),
    "question": ("Which currencies can I hold?", "Is there an age limit for an account?", "In which countries do you offer accounts?", "Do you support Apple Pay?"),
    "loan": ("I was asked for more documents for my loan", "Where is the title for my car loan?", "The loan officer needs another pay stub", "I submitted the loan paperwork already", "How much do I still owe on my loan?", "My loan application is still under review"),
}
NOTES = ("Customer says: {said}.", "{said}. Agent explained the next steps.", "{said}. Checked the account.", "Spoke with customer. {said}.")


def trouble(reason: str, product: str, region: str, channel: str, week: int) -> tuple[float, float, str]:
    """The answer key. Returns: how much harder it is to solve, how often 'solved' is wrong, and the name of the planted problem."""
    if reason == "payment_failed" and channel == "app" and week >= APP_RELEASE:
        return 0.36, 0.05, "app_payments"
    if product == "Car loan" and region == "Southwest":
        return 0.42, 0.08, "car_loan_papers"
    if reason == "card_declined" and channel == "phone":
        return 0.92, 0.42, "card_not_really_fixed"
    if reason == "locked_out" and region != "West":
        return 0.55, 0.06, "locked_out"
    if reason == "locked_out" and region == "West":
        return (0.55, 0.06, "locked_out") if week < PILOT else (0.97, 0.05, "")
    return 1.0, 0.05, ""


def opening(t: datetime, before: datetime, channel: str, rng: random.Random) -> datetime:
    """Nobody visits a branch at night or on a Sunday."""
    first, last = (9, 16) if channel == "branch" else (8, 20) if channel == "phone" else (7, 23)
    if channel == "branch" and t.weekday() == 6:
        t += timedelta(days=1)
    if not first <= t.hour <= last:
        t = t.replace(hour=rng.randint(first, last))
    return t if t > before else t + timedelta(days=1)


def bank(seed: int = 7, customers: int = 9000, weeks: int = WEEKS, planted: bool = True) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Rows for the table, and one line per real need (what truly belonged together, and why it went wrong)."""
    rng = random.Random(seed)
    rows: list[dict[str, Any]] = []
    truth: list[dict[str, Any]] = []
    products, shares = list(NEEDS), [s for s, _ in NEEDS.values()]
    end = START + timedelta(weeks=weeks)
    for n in range(customers):
        who, region = f"C{10000 + n * 7 % 90000}-{n % 10}", rng.choices(REGIONS, (24, 21, 19, 16, 20))[0]
        for _ in range(rng.choices((0, 1, 2, 3, 4), (22, 32, 25, 14, 7))[0]):
            product = rng.choices(products, shares)[0]
            table = NEEDS[product][1]
            reason = rng.choices(list(table), list(table.values()))[0]
            t = START + timedelta(days=rng.uniform(0, 7 * weeks))
            # People call and visit on workdays more than on weekends.
            if t.weekday() >= 5 and rng.random() < 0.6:
                t -= timedelta(days=rng.randint(1, 4))
            if t < START:
                t += timedelta(days=7)
            t = t.replace(hour=rng.choices(range(7, 22), (2, 5, 8, 9, 9, 8, 7, 7, 8, 8, 7, 5, 3, 2, 1))[0], minute=rng.randint(0, 59), second=0, microsecond=0)
            channel = rng.choices(CHANNELS, START_AT[reason])[0]
            t = opening(t, START, channel, rng)
            week = (t - START).days // 7
            ease, false, name = trouble(reason, product, region, channel, week) if planted else (1.0, 0.05, "")
            need, mine, step = len(truth), 0, 0
            while True:
                solved = rng.random() < SOLVE[channel] * ease * (1 if step == 0 else 0.94)
                wrong = solved and rng.random() < false
                said = rng.choice(SAID[reason]).format(day=t.strftime("%A"), sum=rng.randint(9, 480))
                agent = channel in ("phone", "branch")
                if agent:
                    said = rng.choice(NOTES).format(said=said)
                rows.append({"customer_id": who, "time": t, "channel": channel, "product": product, "reason": reason if agent and rng.random() < 0.93 else "", "resolved": "yes" if solved else "no", "text": said, "region": region, "score": "", "need": need})
                mine += 1
                step += 1
                if (solved and not wrong) or step >= 6 or rng.random() < 0.13 + 0.05 * step:
                    break
                before = t
                t += timedelta(hours=min(160.0, rng.lognormvariate(3.2, 0.9)))
                # After a failed try on a screen, most people move to a person.
                if channel in ("app", "website"):
                    channel = rng.choices(CHANNELS, (55, 16, 15, 14))[0]
                elif rng.random() < 0.45:
                    channel = rng.choices(CHANNELS, (30, 45, 13, 12))[0]
                t = opening(t, before, channel, rng)
                if t >= end:
                    break
            truth.append({"need": need, "problem": name, "contacts": mine, "week": week})
            if t < end - timedelta(days=4) and rng.random() < 0.26:
                mood = 8.7 - 1.75 * (mine - 1) - (0 if solved else 2.4) + rng.gauss(0, 1.5)
                rows.append({"customer_id": who, "time": t + timedelta(days=rng.uniform(0.5, 4)), "channel": "survey", "product": product, "reason": "", "resolved": "", "text": "", "region": region, "score": str(max(0, min(10, round(mood)))), "need": need})
    rows = [r for r in rows if r["time"] < end]
    if planted:
        _decoy(rows, truth, rng)
    rows.sort(key=lambda r: (r["time"], r["customer_id"]))
    return rows, truth


def _decoy(rows: list[dict[str, Any]], truth: list[dict[str, Any]], rng: random.Random) -> None:
    """Nine customers with a dreadful time in one corner. Too few to call it a problem."""
    for i in range(9):
        t = START + timedelta(days=60 + i * 3, hours=11)
        for k in range(4):
            rows.append({"customer_id": f"C99{i}", "time": t + timedelta(days=k), "channel": "email", "product": "Mortgage", "reason": "loan", "resolved": "no", "text": "I sent the documents again", "region": "Midwest", "score": "", "need": len(truth)})
        truth.append({"need": len(truth), "problem": "decoy", "contacts": 4, "week": 8})
    rng.random()


COLUMNS = ("customer_id", "time", "channel", "product", "reason", "resolved", "text", "region", "score")


def to_csv(rows: list[dict[str, Any]]) -> str:
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(COLUMNS)
    for r in rows:
        w.writerow([r["time"].strftime("%Y-%m-%d %H:%M") if c == "time" else r[c] for c in COLUMNS])
    return out.getvalue()


def sample(name: str) -> str:
    if name == "bank":
        return to_csv(bank()[0])
    if name == "union":
        return to_csv(bank(seed=21, customers=260, weeks=6, planted=False)[0])
    raise KeyError(name)


CHANGES = {
    "bank": [
        {"id": "callback", "name": "Call back locked-out customers within an hour", "date": "2026-09-14", "reason": "locked_out", "where": "region", "values": ["West"]},
        {"id": "menu", "name": "New phone menu", "date": "2026-08-31", "channel": "phone", "where": "region", "values": ["Northeast", "Southeast"]},
    ]
}
