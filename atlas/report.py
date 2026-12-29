"""The report for people who will never open the site: one page, plain words, no customer numbers."""

from __future__ import annotations

from html import escape
from typing import Any

from .advise import long_day, money, pct
from .session import Session

STYLE = """
:root{--ink:#14171f;--soft:#565d6d;--hair:#d9dde6}*{box-sizing:border-box}body{margin:0 auto;max-width:820px;padding:44px 28px 60px;font:16px/1.6 Cabin,"Segoe UI",system-ui,sans-serif;color:var(--ink);background:#fff}
h1{font-size:31px;line-height:1.2;margin:0 0 6px}h2{font-size:21px;margin:38px 0 10px}h3{font-size:17px;margin:0 0 4px}p{margin:0 0 10px}.soft{color:var(--soft)}
.top{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:18px;margin:26px 0;padding:18px 0;border:solid var(--hair);border-width:1px 0}.top b{display:block;font-size:26px;line-height:1.2}
section.p{padding:18px 0;border-bottom:1px solid var(--hair);break-inside:avoid}.bar{position:relative;height:12px;margin:12px 0 4px;background:#eceff4;border-radius:6px}.bar i{position:absolute;inset:0 auto 0 0;background:#c2281f;border-radius:6px}.bar u{position:absolute;top:-4px;bottom:-4px;width:2px;background:var(--ink)}
table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:8px 10px 8px 0;border-bottom:1px solid var(--hair);vertical-align:top}th{color:var(--soft);font-weight:400}ul{padding-left:20px;margin:8px 0}footer{margin-top:44px;color:var(--soft);font-size:14px}
@media print{body{padding:0}}"""


def report(s: Session, name: str, plan: dict[str, Any] | None = None, checks: list[dict[str, Any]] | None = None) -> str:
    o, e = s.overview(), escape
    out = [f"<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width'><title>{e(name)}</title><style>{STYLE}</style>",
           f"<h1>Where customers get stuck</h1><p class='soft'>{e(name)}, {long_day(o['from'])} to {long_day(o['to'])}</p>",
           f"<div class='top'><div><b>{pct(o['stuck']['rate'])}</b>journeys got stuck</div><div><b>{o['extra']['contacts']:,.0f}</b>repeat contacts a month</div><div><b>{money(o['extra']['cost'])}</b>their cost a month</div>"
           + (f"<div><b>{o['mood']['once']:.1f} or {o['mood']['back']:.1f}</b>survey score, solved at once or not</div>" if o["mood"] else "") + "</div>",
           "<p>A journey is everything one customer did about one thing, in all channels. It got stuck when the customer had to come back, or left without a solution.</p>"]
    out.append("<h2>What stands out</h2>")
    if not s.problems:
        out.append("<p>No group of customers stands out from the rest. Either customers get stuck everywhere alike, or there are too few journeys to tell.</p>")
    for i, p in enumerate(s.problems, 1):
        m = p["month"]
        out.append(f"<section class='p'><h3>{i}. {e(p['title'])}</h3><div class='bar'><i style='width:{p['rate'] * 100:.0f}%'></i><u style='left:{p['usual'] * 100:.0f}%'></u></div>"
                   f"<p class='soft'>{pct(p['rate'])} get stuck. The line marks the usual {pct(p['usual'])}. Based on {p['journeys']:,} journeys.</p><ul>" + "".join(f"<li>{e(w)}</li>" for w in p["why"])
                   + f"</ul><p>It causes about {m['contacts']:,.0f} extra contacts a month, worth {money(m['cost'])} ({money(m['low'])} to {money(m['high'])}).</p></section>")
    if plan and plan.get("chosen"):
        by = {p["id"]: p["title"] for p in s.problems}
        rows = "".join(f"<tr><td>{e(by[r['id']])}</td><td>{money(r['price'])}</td><td>{money(r['save'])} ({money(r['low'])} to {money(r['high'])})</td></tr>" for r in plan["rows"] if r["id"] in plan["chosen"])
        out.append(f"<h2>What to fix first</h2><table><tr><th>Repair</th><th>Price</th><th>Saves a month</th></tr>{rows}</table><p>Together: {money(plan['price'])} once, and about {money(plan['save'])} saved each month if the repairs work as assumed.</p>")
    told = [c for c in checks or [] if c.get("verdict") and c["verdict"] != "few"]
    if told:
        out.append("<h2>Did our changes work?</h2>" + "".join(f"<p><strong>{e(str(c['name']))}</strong><br>{e(str(c['say']))}</p>" for c in told))
    if s.small:
        out.append("<h2>Too few to say</h2><p>These groups look bad, but they are small. Keep an eye on them.</p><ul>" + "".join(f"<li>{e(x['title'])}: {x['journeys']} journeys</li>" for x in s.small) + "</ul>")
    prices = ", ".join(f"{e(c)} ${v:g}" for c, v in s.settings.costs.items() if v and any(x["id"] == c for x in o["names"]["channel"]))
    out.append(f"<h2>How this was worked out</h2><p>{o['contacts']:,} contacts from {o['customers']:,} customers were joined into {o['journeys']:,} finished journeys. A journey ends after {s.settings.gap_days:g} days without contact. {o['open']:,} journeys were still open and are not counted. Prices per contact: {prices}.</p>"
               "<p>The report shows where customers get stuck. It does not prove the cause. Lost customers and lost sales are not in the costs.</p><footer>Made with ATLAS. No customer numbers or messages are in this report.</footer></html>")
    return "\n".join(out)
