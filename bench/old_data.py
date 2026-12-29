"""Write the first version's DuckDB data as one table, to run the new engine on it.

    python bench/old_data.py path/to/atlas.duckdb old.csv
"""

import sys

import duckdb

con = duckdb.connect(sys.argv[1], read_only=True)
con.execute("""
COPY (
  SELECT customer_id, event_timestamp AS time, channel, product_involved AS product, coalesce(issue_category, '') AS reason,
         resolved_flag AS resolved, '' AS text, region, NULL AS score
  FROM analytics.customer_event_log WHERE channel <> 'survey'
  UNION ALL
  SELECT customer_id, survey_timestamp, 'survey', product_involved, '', NULL, '', region, nps_score FROM raw.nps_surveys
) TO '{}' (HEADER)""".format(sys.argv[2].replace("'", "''")))
