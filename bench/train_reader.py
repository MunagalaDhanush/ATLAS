"""Train the message reader on Banking77 (Casanueva and others, 2020, CC BY 4.0) and test it on the authors' test set.

    python bench/train_reader.py
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from atlas import reasons  # noqa: E402

GROUPS = {
    "card_declined": "declined_card_payment card_not_working contactless_not_working virtual_card_not_working card_acceptance reverted_card_payment?",
    "payment_failed": "declined_transfer failed_transfer beneficiary_not_allowed cancel_transfer",
    "payment_late": "pending_card_payment pending_transfer transfer_not_received_by_recipient transfer_timing balance_not_updated_after_bank_transfer",
    "unknown_charge": "card_payment_not_recognised direct_debit_payment_not_recognised cash_withdrawal_not_recognised transaction_charged_twice compromised_card",
    "fees": "card_payment_fee_charged transfer_fee_charged cash_withdrawal_charge exchange_charge extra_charge_on_statement card_payment_wrong_exchange_rate wrong_exchange_rate_for_cash_withdrawal exchange_rate top_up_by_card_charge top_up_by_bank_transfer_charge",
    "card_delivery": "card_arrival card_delivery_estimate activate_my_card order_physical_card get_physical_card getting_spare_card card_about_to_expire card_linking getting_virtual_card get_disposable_virtual_card",
    "lost_card": "lost_or_stolen_card lost_or_stolen_phone",
    "locked_out": "pin_blocked passcode_forgotten change_pin",
    "identity": "verify_my_identity unable_to_verify_identity why_verify_identity verify_source_of_funds",
    "cash": "declined_cash_withdrawal pending_cash_withdrawal wrong_amount_of_cash_received card_swallowed atm_support",
    "refund": "request_refund Refund_not_showing_up",
    "add_money": "top_up_failed top_up_reverted pending_top_up verify_top_up top_up_limits topping_up_by_card top_up_by_cash_or_cheque automatic_top_up balance_not_updated_after_cheque_or_cash_deposit transfer_into_account",
    "account": "edit_personal_details terminate_account",
    "question": "age_limit country_support fiat_currency_support supported_cards_and_currencies visa_or_mastercard apple_pay_or_google_pay receiving_money exchange_via_app disposable_card_limits",
}
WHICH = {c: g for g, cs in GROUPS.items() for c in cs.split()}
NAMES = list(reasons.REASONS)


def load(name):
    with open(HERE / "data" / name, encoding="utf-8", newline="") as f:
        return [(r["text"], WHICH[r["category"]]) for r in csv.DictReader(f)]


def matrix(texts, index):
    rows, cols, vals = [], [], []
    for i, t in enumerate(texts):
        found = [index[x] for x in reasons.terms(t) if x in index]
        rows += [i] * len(found)
        cols += found
        vals += [1 / np.sqrt(len(found))] * len(found) if found else []
    return np.array(rows), np.array(cols), np.array(vals)


def train(data, most=5000, rounds=400, decay=2e-5):
    counts = Counter(t for text, _ in data for t in reasons.terms(text))
    index = {t: i for i, (t, n) in enumerate(counts.most_common(most)) if n >= 3}
    r, c, v = matrix([t for t, _ in data], index)
    y = np.array([NAMES.index(g) for _, g in data])
    n, k = len(data), len(NAMES)
    share = np.bincount(y, minlength=k)
    weight = np.sqrt(n / k / np.maximum(share, 1))[y]
    target = np.eye(k)[y]
    W, b = np.zeros((len(index), k)), np.zeros(k)
    mw = vw = np.zeros_like(W)
    mb = vb = np.zeros_like(b)
    for step in range(1, rounds + 1):
        logits = np.zeros((n, k))
        np.add.at(logits, r, W[c] * v[:, None])
        logits += b
        p = np.exp(logits - logits.max(1, keepdims=True))
        p /= p.sum(1, keepdims=True)
        e = (p - target) * weight[:, None] / n
        gw = np.zeros_like(W)
        np.add.at(gw, c, e[r] * v[:, None])
        gw += decay * W
        gb = e.sum(0)
        mw, vw = 0.9 * mw + 0.1 * gw, 0.999 * vw + 0.001 * gw**2
        mb, vb = 0.9 * mb + 0.1 * gb, 0.999 * vb + 0.001 * gb**2
        lr = 0.08 * (1 - step / rounds) + 0.002
        fix1, fix2 = 1 - 0.9**step, 1 - 0.999**step
        W = W - lr * (mw / fix1) / (np.sqrt(vw / fix2) + 1e-8)
        b = b - lr * (mb / fix1) / (np.sqrt(vb / fix2) + 1e-8)
    return index, W, b


def save(index, W, b):
    scale = np.abs(W).max() / 127
    q = np.round(W / scale).astype(int)
    keep = {t: q[i].tolist() for t, i in index.items() if np.abs(q[i]).max() >= 3}
    data = {"reasons": NAMES, "scale": float(scale), "start": [round(float(x), 4) for x in b], "terms": keep}
    (HERE.parent / "atlas" / "reader.json").write_text(json.dumps(data, separators=(",", ":")), "utf-8")
    reasons._weights.cache_clear()
    return len(keep)


def main():
    loans = [(t, "loan") for t in (HERE / "loans.txt").read_text("utf-8").splitlines() if t]
    data = load("train.csv") + loans * 3
    kept = save(*train(data))
    test = load("test.csv")
    said = [(g, reasons.read_reason(t)) for t, g in test]
    answered = [(g, s) for g, s in said if s]
    right = sum(g == s for g, s in answered)
    always = 0
    for t, g in test:
        s = reasons.scores(t)
        always += bool(s) and max(s, key=s.__getitem__) == g
    out = {"messages": len(test), "right_of_all": round(always / len(test), 4), "answered": round(len(answered) / len(test), 4), "right_when_answered": round(right / len(answered), 4), "terms": kept}
    (HERE / "reader-result.json").write_text(json.dumps(out, indent=1) + "\n", "utf-8")
    print(out)
    per = {}
    for g, s in said:
        per.setdefault(g, Counter())[s] += 1
    for g, c in per.items():
        print(f"{g:15} {c[g] / sum(c.values()):.2f} {[(k, v) for k, v in c.most_common(3) if k != g]}")


if __name__ == "__main__":
    main()
