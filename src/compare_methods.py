"""5-ci addım (c) — üç üsulun nəticələrini müqayisə edir.

Üç aqreqasiya (generator/Decimal, pandas chunksize, DuckDB) bir-biri ilə
tutuşdurulur: qrup sayı, ümumi məbləğ və qrup-qrup maksimal fərq.

İstifadə:  python src/compare_methods.py
"""
from __future__ import annotations

import json
import sys
from decimal import Decimal

import pandas as pd

from config import out_path, sid_str


def load_json(name: str) -> dict:
    with open(out_path(name), "r", encoding="utf-8") as f:
        return json.load(f)


def main() -> int:
    try:
        stream = load_json("stream_agg.json")
        pandas_r = load_json("agg_pandas.json")
        duck = load_json("agg_duckdb.json")
    except FileNotFoundError as exc:
        print(f"XƏTA: {exc}. Əvvəlcə üç skripti işə salın.")
        return 1

    # Decimal nəticəni float-a çeviririk ki, müqayisə mümkün olsun
    a = pd.read_csv(out_path("stream_agg.csv"))
    b = pd.read_csv(out_path("agg_pandas.csv"))
    c = pd.read_csv(out_path("agg_duckdb.csv"))

    key = ["category", "store"]
    m = a.merge(b, on=key, suffixes=("_stream", "_pandas")) \
         .merge(c, on=key).rename(columns={"total_amount": "total_duckdb"})

    m["diff_pandas"] = (m["total_amount_stream"] - m["total_amount_pandas"]).abs()
    m["diff_duckdb"] = (m["total_amount_stream"] - m["total_duckdb"]).abs()

    rows = [
        ("üsul", "generator + Decimal", "pandas chunksize", "DuckDB"),
        ("sətir sayı", stream["rows_read"], pandas_r["rows_read"], duck["rows_read"]),
        ("ədədə çevrilməyən", stream["bad_amount_rows"],
         pandas_r["bad_amount_rows"], duck["bad_amount_rows"]),
        ("qrup sayı (kateqoriya × mağaza)", len(a), len(b), len(c)),
        ("ümumi məbləğ", f"{Decimal(str(stream['grand_total'])):.2f}",
         f"{pandas_r['grand_total']:.2f}", f"{duck['grand_total']:.2f}"),
        ("müddət, s", stream["elapsed_sec"], pandas_r["elapsed_sec"], duck["elapsed_sec"]),
        ("pik yaddaş, MB", stream["peak_mem_mb"], pandas_r["peak_mem_mb"],
         duck["peak_mem_mb"]),
    ]

    max_diff = max(float(m["diff_pandas"].max()), float(m["diff_duckdb"].max()))

    lines = ["| " + " | ".join(rows[0]) + " |", "|---|---|---|"]
    for r in rows[1:]:
        lines.append("| " + " | ".join(str(x) for x in r) + " |")

    md = [
        f"# Üç üsulun müqayisəsi — ID {sid_str()}",
        "",
        *lines,
        "",
        f"**Qrup-qrup maksimal fərq:** {max_diff:.6f} (float yuvarlaqlaşdırma səviyyəsi)",
        f"**Nəticələr eynidir:** {'BƏLİ' if max_diff < 0.01 else 'XEYR — araşdırılmalıdır'}",
        "",
        "> `generator + Decimal` dəqiq onluq arifmetikası işlədir, `pandas`/`DuckDB` isə",
        "> IEEE-754 `double` istifadə edir; fərq yalnız son onluq rəqəmlərdə görünür.",
        "",
    ]
    with open(out_path("comparison.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))

    with open(out_path("comparison.json"), "w", encoding="utf-8") as f:
        json.dump({"max_diff": max_diff, "rows": rows}, f, ensure_ascii=False, indent=2)

    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
