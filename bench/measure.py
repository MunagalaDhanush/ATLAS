"""Check ATLAS against answers that are known.

    python bench/measure.py            planted problems, false alarms, joining, proof
    python bench/measure.py old.csv    also the data of the first version (see bench/old_data.py)
"""

import json
import random
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from atlas import journeys, problems, proof, read, samples  # noqa: E402
from atlas.model import Settings  # noqa: E402

S = Settings()
PLANTED = {
    "app_payments": {"reason": "payment_failed", "channel": "app"},
    "car_loan_papers": {"product": "Car loan", "region": "Southwest"},
    "card_not_really_fixed": {"reason": "card_declined", "channel": "phone"},
    "locked_out": {"reason": "locked_out"},
}


def load(rows):
    return journeys.join(read.read(samples.to_csv(rows)).contacts, S)


def names(group, wanted):
    """The finding names the planted problem when it says the same, or says more (Savings) without contradicting it."""
    extra = set(group) - set(wanted)
    return all(group.get(k) == v for k, v in wanted.items()) and not extra - {"product"}


def pairs(rows, made):
    """Of all pairs of contacts by one customer, which belong together? Compare with the truth."""
    need = {(r["customer_id"], r["time"].strftime("%Y-%m-%d %H:%M"), r["channel"], r["product"]): r["need"] for r in rows if r["channel"] != "survey"}
    truth, said, both = defaultdict(int), 0, 0
    for n in need.values():
        truth[n] += 1
    real = sum(n * (n - 1) // 2 for n in truth.values())
    from atlas.model import when

    for j in made:
        ids = [need[(c.customer, when(c.at + 1e-6).strftime("%Y-%m-%d %H:%M"), c.channel, c.product)] for c in j.contacts]
        for i, a in enumerate(ids):
            for b in ids[i + 1 :]:
                said += 1
                both += a == b
    return both, said, real


def main():
    out = {}
    hit = defaultdict(int)
    extra, runs, right, said, real = 0, 20, 0, 0, 0
    worked, menu = defaultdict(int), defaultdict(int)
    for seed in range(runs):
        rows, _ = samples.bank(seed=1000 + seed)
        made = load(rows)
        b, s, r = pairs(rows, made)
        right, said, real = right + b, said + s, real + r
        found = [p.group for p in problems.find(made, S)[0]]
        for name, want in PLANTED.items():
            hit[name] += any(names(g, want) for g in found)
        extra += sum(not any(names(g, w) for w in PLANTED.values()) for g in found)
        for c, tally in zip(samples.CHANGES["bank"], (worked, menu), strict=True):
            tally[proof.check(made, c)["verdict"]] += 1
    out["planted"] = {"banks": runs, "found": dict(hit), "other_findings": extra}
    out["joining"] = {"pairs_said": said, "right": round(right / said, 4), "found": round(right / real, 4)}
    out["proof"] = {"call_back_that_works": dict(worked), "menu_that_does_nothing": dict(menu)}
    # The same journeys with their outcomes dealt out at random: every finding here is a false alarm.
    rng, false, tests, false_proof = random.Random(5), 0, 1000, 0
    made = load(samples.bank()[0])
    outcomes = [j.contacts for j in made]
    for n in range(tests):
        first = [j.contacts[0] for j in made]
        rng.shuffle(outcomes)
        fake = []
        for j, f, o in zip(made, first, outcomes, strict=True):
            c = type(f)(f.customer, f.at, f.channel, f.product, f.reason, o[0].solved, "", f.region)
            rest = [type(f)(f.customer, f.at + (x.at - o[0].at), x.channel, f.product, f.reason, x.solved, "", f.region) for x in o[1:]]
            fake.append(journeys.Journey([c, *rest], j.open, j.reason, 0.0))
        if n < 100:  # the slower of the two checks
            false += bool(problems.find(fake, S)[0])
        false_proof += proof.check(fake, samples.CHANGES["bank"][0])["verdict"] in ("worked", "worse")
    out["shuffled"] = {"problem_tests": 100, "with_a_false_problem": false, "proof_tests": tests, "with_a_false_proof": false_proof}
    if len(sys.argv) > 1:
        made = journeys.join(read.read(Path(sys.argv[1]).read_text("utf-8")).contacts, S)
        found, _small, rest = problems.find(made, S)
        out["first_version_data"] = {"journeys": len(made), "problems": [problems.title(p.group) for p in found], "stuck": round(sum(j.stuck for j in made) / len(made), 3)}
    print(json.dumps(out, indent=1))
    (HERE / "result.json").write_text(json.dumps(out, indent=1) + "\n", "utf-8")


if __name__ == "__main__":
    main()
