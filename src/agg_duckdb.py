"""5-ci addım (b) — eyni aqreqasiya DuckDB ilə.

İstifadə:  python src/agg_duckdb.py
"""
from __future__ import annotations

import json
import sys
import time
import tracemalloc

import duckdb

from config import csv_path, out_path, sid_str

SQL = """
SELECT
    category,
    store,
    SUM(CAST(replace(amount, ',', '.') AS DOUBLE)) AS total_amount
FROM read_csv('{path}', header = true,
              columns = {{'id': 'BIGINT', 'category': 'VARCHAR',
                         'store': 'VARCHAR', 'amount': 'VARCHAR',
                         'sold_at': 'VARCHAR'}},
              delim = ',', quote = '"', escape = '"')
GROUP BY category, store
ORDER BY category, store
"""

COUNT_SQL = """
SELECT count(*) AS n,
       count(*) FILTER (WHERE strpos(amount, ',') > 0) AS bad
FROM read_csv('{path}', header = true,
              columns = {{'id': 'BIGINT', 'category': 'VARCHAR',
                         'store': 'VARCHAR', 'amount': 'VARCHAR',
                         'sold_at': 'VARCHAR'}},
              delim = ',', quote = '"', escape = '"')
"""


def main() -> int:
    path = csv_path()
    if not path.exists():
        print(f"XƏTA: {path} yoxdur")
        return 1

    con = duckdb.connect()
    con.execute("PRAGMA threads = 4")

    tracemalloc.start()
    t0 = time.perf_counter()
    df = con.execute(SQL.format(path=path.as_posix())).fetchdf()
    elapsed = time.perf_counter() - t0
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    n, bad = con.execute(COUNT_SQL.format(path=path.as_posix())).fetchone()

    result = {
        "student_id": sid_str(),
        "method": "duckdb read_csv + GROUP BY",
        "rows_read": int(n),
        "bad_amount_rows": int(bad),
        "groups": int(len(df)),
        "grand_total": round(float(df["total_amount"].sum()), 2),
        "elapsed_sec": round(elapsed, 3),
        "peak_mem_mb": round(peak / 1024 / 1024, 2),
    }
    with open(out_path("agg_duckdb.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    df.to_csv(out_path("agg_duckdb.csv"), index=False)

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
