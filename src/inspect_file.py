"""Faylı açmadan tanıma: sətir sayı, ölçü, ilk sətirlər, tip təxmini.

İstifadə:  python src/inspect_file.py
"""
from __future__ import annotations

import csv
import json
import os
import sys

import duckdb

from config import csv_path, out_path, sid_str


def count_lines_fast(path) -> int:
    """wc -l ekvivalenti: baytları blok-blok oxuyub `\\n` sayır."""
    n = 0
    with open(path, "rb") as fh:
        while chunk := fh.read(1024 * 1024 * 8):
            n += chunk.count(b"\n")
    return n


def naive_split_check(path) -> dict:
    """`str.split(',')` ilə oxumağın nə qədər sətri pozduğunu göstərir."""
    bad = 0
    total = 0
    with open(path, "r", encoding="utf-8", newline="") as fh:
        next(fh)
        for line in fh:
            total += 1
            if len(line.rstrip("\r\n").split(",")) != 5:
                bad += 1
    return {"lines": total, "naive_split_bad": bad,
            "naive_split_bad_percent": round(100 * bad / total, 3)}


def main() -> int:
    path = csv_path()
    if not path.exists():
        print(f"XƏTA: {path} yoxdur")
        return 1

    size_bytes = os.path.getsize(path)
    total_lines = count_lines_fast(path)

    with open(path, "r", encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        head5 = [next(reader) for _ in range(5)]

    con = duckdb.connect()
    duck_types = con.execute(
        f"DESCRIBE SELECT * FROM read_csv_auto('{path.as_posix()}', header=true)"
    ).fetchall()

    naive = naive_split_check(path)

    info = {
        "file": path.name,
        "size_bytes": size_bytes,
        "size_mb": round(size_bytes / 1024 / 1024, 2),
        "total_lines_incl_header": total_lines,
        "data_rows": total_lines - 1,
        "header": header,
        "head5": head5,
        "duckdb_inferred_types": {r[0]: r[1] for r in duck_types},
        "naive_split_check": naive,
        "student_id": sid_str(),
    }
    with open(out_path("inspect.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=2)

    print(f"Fayl            : {info['file']}")
    print(f"Ölçü            : {info['size_mb']} MB ({size_bytes:,} bayt)")
    print(f"Sətir (başlıqla): {total_lines:,}")
    print(f"Data sətri      : {info['data_rows']:,}")
    print(f"Başlıq          : {header}")
    print("İlk 5 sətir:")
    for r in head5:
        print("   ", r)
    print("DuckDB tip təxmini:")
    for k, v in info["duckdb_inferred_types"].items():
        print(f"    {k:<10} {v}")
    print(f"\nNaxış: `line.split(',')` ilə oxusanız {naive['naive_split_bad']:,} sətir "
          f"({naive['naive_split_bad_percent']}%) pozulur — store sütununda vergül var.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
