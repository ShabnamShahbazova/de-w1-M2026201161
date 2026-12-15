"""5-ci addım (a) — eyni aqreqasiya pandas `chunksize` ilə.

İstifadə:  python src/agg_pandas.py
"""
from __future__ import annotations

import json
import sys
import time
import tracemalloc

import pandas as pd

from config import csv_path, out_path, sid_str

CHUNK = 200_000


def main() -> int:
    path = csv_path()
    if not path.exists():
        print(f"XƏTA: {path} yoxdur")
        return 1

    tracemalloc.start()
    t0 = time.perf_counter()

    parts = []
    n_rows = 0
    n_bad = 0
    for chunk in pd.read_csv(
        path,
        chunksize=CHUNK,
        dtype={"id": "int64", "category": "string", "store": "string",
               "amount": "string", "sold_at": "string"},
    ):
        n_rows += len(chunk)
        # ədədə çevrilməyənlər: onluq ayırıcısı vergüllə yazılanlar
        n_bad += int(chunk["amount"].str.contains(",", regex=False, na=False).sum())
        amount = pd.to_numeric(chunk["amount"].str.replace(",", ".", regex=False),
                               errors="coerce")
        chunk = chunk.assign(amount=amount).dropna(subset=["amount"])
        parts.append(chunk.groupby(["category", "store"], observed=True)["amount"].sum())

    total = pd.concat(parts).groupby(level=[0, 1]).sum().sort_index()

    elapsed = time.perf_counter() - t0
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    result = {
        "student_id": sid_str(),
        "method": "pandas chunksize=200_000",
        "rows_read": n_rows,
        "bad_amount_rows": n_bad,
        "groups": int(len(total)),
        "grand_total": round(float(total.sum()), 2),
        "elapsed_sec": round(elapsed, 3),
        "peak_mem_mb": round(peak / 1024 / 1024, 2),
    }
    with open(out_path("agg_pandas.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    total.to_csv(out_path("agg_pandas.csv"), header=["total_amount"])

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
