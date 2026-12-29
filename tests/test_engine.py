import json
import random
from statistics import fmean

import pytest

from atlas import journeys, plan, problems, proof, read, samples, stats, watch
from atlas.model import Contact, Problem, Settings, day, hours_of
from atlas.session import Session

HEAD = "customer_id,time,channel,product,reason,resolved,text,region,score\n"


def c(at, channel="phone", solved=False, reason="", product="Checking", who="A", region="West"):
    return Contact(who, at, channel, product, reason, solved, "", region)


@pytest.fixture(scope="module")
def bank():
    s = Session.of(samples.sample("bank"))
    s.changes = samples.CHANGES["bank"]
    return s


# ---- numbers ---------------------------------------------------------------------------


def test_statistics_match_published_values():
    assert stats.wilson(5, 10) == pytest.approx((0.2366, 0.7634), abs=1e-4)
    assert stats.t_value(0.95, 10) == pytest.approx(2.2281, abs=1e-3)
    assert stats.t_cdf(2.0, 5) == pytest.approx(0.94903, abs=1e-4)
    # Newcombe (1998), example (a): 56/70 against 48/80
    assert stats.newcombe(56, 70, 48, 80) == pytest.approx((0.0524, 0.3339), abs=1e-4)


def test_welch_agrees_with_scipy():
    gap, low, high, p = stats.welch([1, 2, 3, 4, 5], [2, 4, 6, 8, 10])
    assert gap == 3
    assert (low, high) == pytest.approx((-0.88774, 6.88774), abs=1e-4)
    assert p == pytest.approx(0.10753, abs=1e-4)


def test_benjamini_hochberg():
    assert stats.keep_true([0.01, 0.02, 0.03, 0.5], 0.05) == 0.03
    assert stats.keep_true([0.5, 0.9], 0.05) == 0


# ---- joining ---------------------------------------------------------------------------


def test_contacts_join_within_the_gap_and_not_after():
    js = journeys.join([c(0), c(100), c(100 + 7 * 24 + 1), c(2000)], Settings())
    assert [len(j.contacts) for j in js] == [2, 1, 1]
    assert journeys.join([c(0), c(7 * 24)], Settings())[0].came_back  # exactly 7 days still belongs


def test_a_solved_contact_and_a_new_reason_start_a_new_journey():
    assert len(journeys.join([c(0, solved=True, reason="fees"), c(24, reason="cash")], Settings())) == 2
    assert len(journeys.join([c(0, solved=True, reason="fees"), c(24, reason="fees")], Settings())) == 1
    assert len(journeys.join([c(0, solved=False, reason="fees"), c(24, reason="cash")], Settings())) == 1
    assert len(journeys.join([c(0, solved=True, reason="fees"), c(24)], Settings())) == 1


def test_other_products_and_customers_stay_apart():
    assert len(journeys.join([c(0), c(1, product="Savings"), c(2, who="B")], Settings())) == 3


def test_stuck_open_and_marked_solved_too_early():
    j, k, last = journeys.join([c(0, solved=True, reason="fees"), c(24, solved=True, reason="fees"), c(400, solved=True, who="B"), c(401, solved=True, who="C")], Settings())
    assert (j.stuck, j.false_solved, j.solved, j.open) == (True, 1, True, False)
    assert k.open and last.open
    assert not k.stuck


def test_a_survey_belongs_to_the_journey_before_it():
    survey = Contact("A", 60, "survey", "Checking", score=3.0)
    js = journeys.join([c(0), c(50), c(1000), survey], Settings())
    assert [j.score for j in js] == [3.0, None]


# ---- reading ---------------------------------------------------------------------------


def test_reads_other_column_names_and_formats():
    r = read.read("Client ID;Created At;Source;Status\n7;03/25/2026 2:30 PM;Call Center;Resolved\n7;03/26/2026 09:00;Mobile App;open\n")
    assert [(x.channel, x.solved) for x in r.contacts] == [("phone", True), ("app", False)]
    assert r.contacts[1].at - r.contacts[0].at == 18.5


def test_day_first_dates_are_learned_from_the_data():
    r = read.read("customer,date,channel\n1,25/03/2026,phone\n1,02/03/2026,phone\n")
    assert [day(x.at) for x in r.contacts] == ["2026-03-25", "2026-03-02"]
    assert any("month first" in n["text"] for n in read.read("customer,date,channel\n1,03/04/2026,phone\n").notes)


def test_bad_rows_and_doubles_are_counted_not_hidden():
    r = read.read(HEAD + "A,2026-01-05 10:00,phone,,,no,,,\nA,2026-01-05 10:00,phone,,,no,,,\n,2026-01-05,phone,,,no,,,\nA,soon,phone,,,no,,,\n")
    assert len(r.contacts) == 1
    assert {n["count"] for n in r.notes} >= {1, 2}


@pytest.mark.parametrize("text", ["", "just words", "a,b\n1,2\n", HEAD, "customer,time,channel\n1,never,phone\n"])
def test_unusable_files_say_what_to_do(text):
    with pytest.raises(Problem):
        read.read(text)


def test_reasons_are_read_from_messages_and_unclear_ones_stay_empty():
    r = read.read(HEAD + 'A,2026-01-05,app,,,no,"My card was declined at the shop",,\nB,2026-01-05,app,,,no,"hello there",,\n')
    assert [x.reason for x in r.contacts] == ["card_declined", ""]


def test_personal_details_are_hidden():
    r = read.read(HEAD + 'A,2026-01-05,app,,,no,"I am Maria Lopez, mail maria@x.com or 713-555-0123, card 4111 1111 1111 1111, paid $1200",,\n')
    t = r.contacts[0].text
    assert not any(x in t for x in ("Maria", "Lopez", "maria@", "0123", "4111"))
    assert "$1200" in t


# ---- finding ---------------------------------------------------------------------------


def test_finds_every_planted_problem(bank):
    groups = [p["group"] for p in bank.problems]
    assert {"reason": "locked_out"} in groups
    assert {"reason": "payment_failed", "channel": "app"} in groups
    assert {"product": "Car loan", "region": "Southwest"} in groups
    assert {"reason": "card_declined", "channel": "phone"} in groups
    assert len(groups) == 4


def test_knows_when_the_app_problem_began(bank):
    p = next(p for p in bank.problems if p["group"].get("channel") == "app")
    assert p["began"]["week"] == "2026-08-31"
    assert sum(bool(p["began"]) for p in bank.problems) == 1


def test_the_reason_why_is_the_planted_one(bank):
    cards = next(p for p in bank.problems if p["group"].get("reason") == "card_declined")
    assert cards["why"][0].startswith("Closed too early")


def test_nothing_is_found_in_shuffled_results(bank):
    rng, false = random.Random(3), 0
    for _ in range(12):
        order = list(range(len(bank.done)))
        rng.shuffle(order)
        fake = []
        for j, k in zip(bank.done, order, strict=True):
            f, o = j.contacts[0], bank.done[k].contacts
            fake.append(journeys.Journey([Contact(f.customer, f.at + x.at - o[0].at, f.channel if i == 0 else x.channel, f.product, f.reason, x.solved, "", f.region) for i, x in enumerate(o)], False, j.reason, 0.0))
        false += bool(problems.find(fake, Settings())[0])
    assert false <= 2


def test_a_tiny_dreadful_group_is_named_but_not_called_a_problem():
    s = Session.of(samples.sample("union"))
    assert s.problems == []
    assert all(x["journeys"] < s.settings.fewest and x["low"] < x["rate"] < x["high"] for x in s.small)


def test_the_choice_of_days_is_checked(bank):
    rows = bank.windows()
    assert [r["days"] for r in rows] == [3.0, 7.0, 14.0]


# ---- map -------------------------------------------------------------------------------


def test_the_map_loses_nobody(bank):
    m = bank.map()
    assert m["steps"][0] == m["journeys"] == len(bank.done)
    for step in range(3):
        arrive = sum(x["count"] for x in m["lines"] if x["step"] == step)
        here = [x for x in m["stations"] if x["step"] == step]
        assert arrive == m["steps"][step + 1] == sum(x["count"] - x["solved"] - x["gave_up"] for x in here)
    assert sum(x["solved"] + x["gave_up"] for x in m["stations"]) == m["journeys"]


# ---- plan ------------------------------------------------------------------------------


def test_the_plan_beats_every_other_choice():
    ps = [{"id": f"p{i}", "month": {"cost": k, "low": k / 2, "high": k * 2, "contacts": k, "stuck": 1}} for i, k in enumerate((100, 90, 80, 10))]
    r = plan.choose(ps, {"p0": {"closes": 1, "price": 600}, "p1": {"closes": 1, "price": 300}, "p2": {"closes": 1, "price": 300}, "p3": {"closes": 1, "price": 500}}, 650)
    assert r["chosen"] == ["p1", "p2"]
    assert r["gain"] == 170 * 12 - 600
    assert plan.choose(ps, {"p3": {"closes": 1, "price": 5000}}, 0)["chosen"] == ["p0", "p1", "p2"]


# ---- proof -----------------------------------------------------------------------------


def test_a_repair_that_works_and_one_that_does_nothing(bank):
    good, idle = (bank.check(x) for x in bank.changes)
    assert good["verdict"] == "worked"
    assert good["effect"]["high"] < 0
    assert idle["verdict"] == "nothing"
    assert idle["effect"]["low"] < 0 < idle["effect"]["high"]


def test_a_change_that_everyone_shares_gets_no_credit():
    rng, rows = random.Random(1), []
    for n in range(4000):
        t = rng.uniform(0, 24 * 7 * 20)
        rows.append(c(t, solved=rng.random() < (0.5 if t < 24 * 7 * 10 else 0.8), who=str(n), region=rng.choice(("West", "East"))))
    r = proof.check(journeys.join(rows, Settings()), {"date": day(24 * 7 * 10), "where": "region", "values": ["West"]})
    assert r["verdict"] in ("nothing", "unclear")


def test_no_point_mixes_before_and_after(bank):
    r = bank.check({"date": "2026-09-16", "where": "region", "values": ["West"]})
    for p in r["points"]:
        ends = hours_of(p["week"]) + p["weeks"] * 7 * 24
        assert (ends <= hours_of("2026-09-16")) != p["after"]


def test_too_little_data_is_said(bank):
    r = bank.check({"date": "2026-11-20", "reason": "refund", "where": "region", "values": ["West"]})
    assert r["verdict"] == "few"


# ---- watch -----------------------------------------------------------------------------


def test_unfinished_weeks_are_left_out(bank):
    assert (day(bank.first), bank.weeks) == ("2026-06-01", 25)
    w = bank.watch()["measures"][0]
    assert w["weeks"][-1]["week"] < bank.overview()["to"]


def test_the_total_is_calm_while_the_app_problem_is_not(bank):
    p = next(p for p in bank.problems if p["group"].get("channel") == "app")
    total, app = bank.watch()["measures"][0], bank.watch(p["group"])["measures"][0]
    assert total["state"] == "steady"
    assert app["state"] in ("worse", "few")


def test_eight_in_a_row_is_a_signal():
    weeks = [{"week": str(i), "value": v, "low": 0, "high": 9} for i, v in enumerate([1, 3, 1, 3, *[3] * 7])]
    s = watch._signals(weeks, 2, True)
    assert [(x["from"], x["to"], x["why"], x["bad"]) for x in s] == [(3, 10, "row", True)]


def test_the_forecast_uses_the_best_of_three_simple_ways():
    rng = random.Random(2)
    f = watch.ahead([0.3 + rng.gauss(0, 0.01) for _ in range(25)])
    assert f["low"] < 0.3 < f["high"]
    assert f["way"] == "the average of the last 8 weeks"
    assert watch.ahead([0.3] * 9) is None


# ---- files -----------------------------------------------------------------------------


def test_the_sql_gives_the_same_numbers(bank, tmp_path, monkeypatch):
    duckdb = pytest.importorskip("duckdb")
    from atlas import sql

    monkeypatch.chdir(tmp_path)
    (tmp_path / "atlas-contacts.csv").write_text(bank.contacts_csv(), "utf-8")
    db = duckdb.connect()
    db.execute(sql.LOAD)
    for days in (7, 3):
        bank_ = Session(bank.reading, Settings.of({"gap_days": days}))
        q = {x["id"]: x["sql"] for x in bank_.sql("p1")["queries"]}
        db.execute(q["steps"])
        db.execute(q["journeys"])
        n, stuck, back, never, cost = db.execute(q["overview"]).fetchone()
        o = bank_.overview()
        assert (n, stuck, back, never) == pytest.approx((o["journeys"], o["stuck"]["rate"], o["back"], o["never"]))
        assert float(cost) == pytest.approx(sum(sum(bank_.settings.costs[x.channel] for x in j.contacts[1:]) for j in bank_.done))
        mine = {(r[0], r[1]): r[2:4] for r in db.execute(q["groups"]).fetchall()}
        for (reason, channel), (k, share) in mine.items():
            js = [j for j in bank_.done if (j.reason, j.channel) == (reason, channel)]
            assert (k, share) == pytest.approx((len(js), fmean(j.stuck for j in js)))
        inside = {r[0]: r[1] for r in db.execute(q["problem"]).fetchall()}
        assert inside[True] == bank_.problems[0]["journeys"]
        assert len(db.execute(q["weeks"]).fetchall()) >= 24


def test_exports_do_not_run_as_formulas():
    s = Session.of(HEAD + "=cmd(),2026-01-05,phone,+x,,no,,,\nB,2026-03-05,phone,,,no,,,\n")
    assert "\n'=cmd()" in s.journeys_csv()
    assert ",'+x," in s.contacts_csv()


def test_the_report_holds_no_customers_and_no_markup_from_the_data(bank):
    from atlas.report import report

    page = report(bank, "<b>Q3</b>", bank.plan({p["id"]: {"closes": 0.5, "price": 500} for p in bank.problems}, 2000), [{"name": "<i>x", **bank.check(bank.changes[0])}])
    assert "<b>Q3" not in page
    assert "<i>x" not in page
    assert not any(j.customer in page for j in bank.done[:500])
    assert "It worked" in page


# ---- companion -------------------------------------------------------------------------


@pytest.mark.parametrize("place", ["home", "map", "problems", "plan", "proof", "watch", "share"])
def test_the_companion_can_answer_everything_it_suggests(bank, place):
    from atlas.advise import advise, reply

    for item in (None, "p1", "p2"):
        a = advise(bank, place, item, {})
        assert a["say"]
        assert len(a["asks"]) >= 3
        for q in a["asks"]:
            assert reply(bank, q, place, item)["sure"], q


def test_the_companion_does_not_guess(bank):
    from atlas.advise import reply

    assert not reply(bank, "Who will win the football game?", "map")["sure"]


def test_facts_name_no_customer(bank):
    from atlas.advise import facts

    text = " ".join(facts(bank, "p1"))
    assert "locked out" in text.lower()
    assert not any(j.customer in text for j in bank.done[:2000])


def test_the_bridge_answers_every_method_with_json(bank):
    from atlas.bridge import METHODS, call

    assert json.loads(call("open", json.dumps({"sample": "bank"})))["ok"]["journeys"] == len(bank.done)
    given = {"sample": {"name": "union"}, "look": {"text": HEAD + "A,2026-01-05,phone,,,no,,,\n"}, "set": {"settings": {"gap_days": 7}}, "problem": {"id": "p1"}, "customer": {"who": bank.done[0].customer}, "check": {"change": bank.changes[0]},
             "trial": {"change": bank.changes[0], "effect": 0.15}, "advise": {"place": "map"}, "reply": {"question": "What should I fix first?", "place": "map"}, "open": {"sample": "bank"}}
    for m in METHODS:
        out = json.loads(call(m, json.dumps(given.get(m, {}))))
        assert "ok" in out, (m, out)
    assert json.loads(call("problem", '{"id": "p99"}'))["error"].startswith("This problem")


def test_command_line(tmp_path, capsys):
    from atlas.cli import main

    f = tmp_path / "bank.csv"
    f.write_text(samples.sample("bank"), "utf-8")
    assert main(["check", str(f), "--report", str(tmp_path / "r.html"), "--journeys", str(tmp_path / "j.csv")]) == 0
    assert "Locked out" in capsys.readouterr().out
    assert (tmp_path / "r.html").read_text("utf-8").startswith("<!doctype html>")
    assert main(["check", str(tmp_path / "none.csv")]) == 2


def test_the_numbers_on_the_site_are_the_measured_ones(bank):
    from pathlib import Path

    root = Path(__file__).parent.parent
    home, info = ((root / f"web/src/pages/{x}.tsx").read_text("utf-8") for x in ("Home", "Info"))
    locked, app = bank.problems[0], bank.problems[1]
    b, a = (round(app["began"][k] * 100) for k in ("before", "after"))
    for text in (f"{locked['rate'] * 100:.0f} in 100", f"Usually it is {locked['usual'] * 100:.0f}.", f"from {b} to {a} in 100", f"${locked['month']['cost']:,.0f}", f"{-bank.check(bank.changes[0])['effect']['value'] * 100:.0f} fewer", f"{bank.overview()['contacts']:,} contacts"):
        assert text in home, text
    r, m = (json.loads((root / f"bench/{x}.json").read_text("utf-8")) for x in ("result", "reader-result"))
    assert f"{sum(r['planted']['found'].values())} of 80" in home
    assert r["shuffled"]["with_a_false_problem"] == 0
    for text in (f"{r['joining']['right']:.0%}", f"{r['joining']['found']:.0%}", f"{r['proof']['call_back_that_works']['worked']} of 20", f"{r['shuffled']['with_a_false_proof']} of 1,000", f"{m['right_of_all']:.0%}", f"{m['right_when_answered']:.0%}", f"{m['messages']:,}"):
        assert f"<td>{text}</td>" in info, text
    assert r["first_version_data"]["problems"] == []


def test_columns_are_recognized_by_what_is_in_them():
    header, rows = read.table("Client No;Logged;Via;Line of business;Notes;Done?;State\n7;03/25/2026 2:30 PM;Call Center;Checking;hello;Closed;TX\n8;03/26/2026 9:00 AM;Mobile App;Savings;bye;Open;CA\n")
    g = read.guess(header, rows)
    assert (g["customer"], g["time"], g["channel"], g["text"], g["solved"], g["region"]) == ("Client No", "Logged", "Via", "Notes", "Done?", "State")
