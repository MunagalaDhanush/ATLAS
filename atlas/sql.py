"""The same results as SQL, so that analysts can check them or run them in their own warehouse."""

from __future__ import annotations

from collections.abc import Mapping

from .model import CHANNELS, COSTS, Settings


def _text(v: str) -> str:
    return "'" + v.replace("'", "''") + "'"


def queries(settings: Settings, group: Mapping[str, str] | None = None) -> list[dict[str, str]]:
    """Written for DuckDB and tested with it. PostgreSQL and Snowflake need small changes to the date arithmetic."""
    gap = f"{settings.gap_days:g}"
    costs = "\n        ".join(f"WHEN {_text(c)} THEN {settings.costs.get(c, 0.0):g}" for c in CHANNELS if settings.costs.get(c, COSTS.get(c, 0)))
    where = " AND ".join(f"{d} = {_text(v)}" for d, v in (group or {}).items()) or "TRUE"
    steps = f"""CREATE OR REPLACE VIEW steps AS
WITH ordered AS (
    SELECT *, lag(happened) OVER w AS before_time, lag(solved) OVER w AS before_solved, lag(reason) OVER w AS before_reason
    FROM contacts
    WHERE channel <> 'survey'
    WINDOW w AS (PARTITION BY customer, product ORDER BY happened, nr)
), marked AS (
    SELECT *, CASE
        WHEN before_time IS NULL THEN 1
        WHEN epoch(happened) - epoch(before_time) > {gap} * 86400 THEN 1
        WHEN coalesce(before_solved, FALSE) AND before_reason <> '' AND reason <> '' AND before_reason <> reason THEN 1
        ELSE 0 END AS is_new
    FROM ordered
)
SELECT *, sum(is_new) OVER (PARTITION BY customer, product ORDER BY happened, nr) AS journey
FROM marked;"""
    journeys = f"""CREATE OR REPLACE VIEW journeys AS
WITH numbered AS (
    SELECT *, row_number() OVER (PARTITION BY customer, product, journey ORDER BY happened, nr) AS step,
        CASE channel
        {costs}
        ELSE 0 END AS cost
    FROM steps
), totals AS (
    SELECT customer, product, journey,
        min(happened) AS started, max(happened) AS ended, count(*) AS contacts,
        arg_min(channel, nr_in) AS channel, arg_min(region, nr_in) AS region,
        coalesce(arg_max(solved, nr_in), FALSE) AS solved,
        sum(cost) FILTER (WHERE step > 1) AS extra_cost
    FROM (SELECT *, step AS nr_in FROM numbered) GROUP BY ALL
), named AS (
    -- The reason a person recorded counts before one that was read from the text.
    SELECT customer, product, journey, reason,
        row_number() OVER (PARTITION BY customer, product, journey ORDER BY reason_from_text, count(*) DESC, min(step)) AS place
    FROM numbered WHERE reason <> '' GROUP BY customer, product, journey, reason, reason_from_text
)
SELECT t.* REPLACE (coalesce(t.extra_cost, 0) AS extra_cost), coalesce(n.reason, '') AS reason,
    t.contacts > 1 OR NOT t.solved AS stuck,
    epoch(max(t.ended) OVER ()) - epoch(t.ended) < {gap} * 86400 AS still_open
FROM totals t LEFT JOIN named n ON n.place = 1 AND n.customer = t.customer AND n.product = t.product AND n.journey = t.journey;"""
    out = [
        {"id": "steps", "name": "1. Number the journeys", "about": "Joins contacts of one customer about one product.", "sql": steps},
        {"id": "journeys", "name": "2. One row per journey", "about": "Where it started, how many contacts it took and how it ended.", "sql": journeys},
        {"id": "overview", "name": "3. The headline numbers", "about": "Journeys that are still open are left out.", "sql": """SELECT count(*) AS journeys, avg(stuck::INT) AS stuck, avg((contacts > 1)::INT) AS came_back,
    avg((NOT solved)::INT) AS never_solved, sum(extra_cost) AS cost_of_repeat_contacts
FROM journeys WHERE NOT still_open;"""},
        {"id": "weeks", "name": "4. Week by week", "about": "The first and last weeks may be incomplete.", "sql": f"""SELECT date_trunc('week', started) AS week, count(*) AS journeys, avg(stuck::INT) AS stuck
FROM journeys WHERE NOT still_open AND {where}
GROUP BY week ORDER BY week;"""},
        {"id": "groups", "name": "5. Compare the groups", "about": "Small groups can look terrible by chance, so they are left out.", "sql": f"""SELECT reason, channel, count(*) AS journeys, avg(stuck::INT) AS stuck, sum(extra_cost) AS cost_of_repeat_contacts
FROM journeys WHERE NOT still_open AND reason <> ''
GROUP BY reason, channel HAVING count(*) >= {settings.fewest}
ORDER BY stuck DESC;"""},
    ]
    if group:
        out.append({"id": "problem", "name": "6. This problem against the rest", "about": "The rest here includes the other problems, so its share is a little higher than on the page.", "sql": f"""SELECT {where} AS in_problem, count(*) AS journeys, avg(stuck::INT) AS stuck, avg(contacts) AS contacts
FROM journeys WHERE NOT still_open GROUP BY in_problem;"""})
    return out


LOAD = """CREATE OR REPLACE TABLE contacts AS
SELECT nr, customer, time AS happened, channel, coalesce(product, '') AS product, coalesce(reason, '') AS reason, reason_from_text, solved, coalesce(region, '') AS region, score
FROM read_csv('atlas-contacts.csv', header = true, types = {'customer': 'VARCHAR', 'time': 'TIMESTAMP', 'solved': 'BOOLEAN', 'reason_from_text': 'BOOLEAN', 'product': 'VARCHAR', 'region': 'VARCHAR', 'reason': 'VARCHAR', 'score': 'DOUBLE'});"""


def script(settings: Settings, group: Mapping[str, str] | None = None) -> str:
    parts = ["-- ATLAS: the same numbers as SQL. Written for DuckDB.\n-- Save atlas-contacts.csv from the same page next to this file, then run: duckdb < atlas.sql\n", LOAD]
    parts += [f"-- {q['name']}: {q['about']}\n{q['sql']}" for q in queries(settings, group)]
    return "\n\n".join(parts) + "\n"
