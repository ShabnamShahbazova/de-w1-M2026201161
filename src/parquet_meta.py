"""Maraqlı məsləhət — Parquet-in içinə baxmaq.

`pyarrow.parquet.ParquetFile(...).metadata` row group sayını, sıxışdırma
alqoritmini və hər sütunun min/max statistikasını verir.
`wc -l` / `du -h` / `head -5` ekvivalentləri `inspect_file.py`-dədir.

İstifadə:  python src/parquet_meta.py
"""
from __future__ import annotations

import json
import sys

import pyarrow.parquet as pq

from config import DATA, out_path


def describe(path) -> dict:
    pf = pq.ParquetFile(path)
    md = pf.metadata
    cols = []
    for i in range(md.num_columns):
        c = md.row_group(0).column(i)
        s = c.statistics
        cols.append({
            "column": c.path_in_schema,
            "compression": c.compression,
            "encodings": c.encodings,
            "min": str(s.min)[:40] if s and s.has_min_max else None,
            "max": str(s.max)[:40] if s and s.has_min_max else None,
            "null_count": int(s.null_count) if s else None,
        })
    return {
        "file": path.name,
        "rows": md.num_rows,
        "row_groups": md.num_row_groups,
        "size_mb": round(path.stat().st_size / 1024 / 1024, 2),
        "created_by": md.created_by,
        "columns": cols,
    }


def main() -> int:
    files = [DATA / "sales_snappy.parquet", DATA / "sales_zstd.parquet"]
    missing = [p.name for p in files if not p.exists()]
    if missing:
        print(f"XƏTA: {missing} yoxdur. Əvvəlcə src/convert_formats.py")
        return 1

    report = [describe(p) for p in files]
    with open(out_path("parquet_meta.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    for r in report:
        print(f"\n{r['file']}  —  {r['rows']:,} sətir, {r['row_groups']} row group, "
              f"{r['size_mb']} MB")
        print(f"  created_by: {r['created_by']}")
        print(f"  {'sütun':<10}{'sıxışdırma':<12}{'null':>6}  "
              f"{'min (rg0)':<22}{'max (rg0)':<22}")
        for c in r["columns"]:
            print(f"  {c['column']:<10}{c['compression']:<12}{c['null_count']:>6}  "
                  f"{str(c['min']):<22}{str(c['max']):<22}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
