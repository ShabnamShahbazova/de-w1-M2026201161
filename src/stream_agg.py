"""3-cü addım — generator funksiyası ilə sətir-sətir emal (pandas YOXDUR).

Nə edir:
  * CSV faylını `csv.reader` ilə sətir-sətir oxuyur (bütün fayl yaddaşa yüklənmir);
  * `category × store` üzrə ümumi `amount` cəmini hesablayır;
  * ədədə çevrilməyən `amount` sətirlərini sayır, səbəbini aşkarlayır
    (onluq ayırıcı vergül) və düzgün emal edir;
  * tracemalloc ilə pik yaddaş istifadəsini ölçür.

İstifadə:  python src/stream_agg.py
"""
from __future__ import annotations

import csv
import json
import sys
import time
import tracemalloc
from collections import defaultdict
from decimal import Decimal, InvalidOperation

from config import csv_path, out_path, sid_str, student_id


def read_rows(path, limit: int | None = None):
    """Generator: faylı sətir-sətir verir. Heç vaxt bütöv siyahı qurmur."""
    with open(path, "r", encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        yield header
        for i, row in enumerate(reader, start=1):
            yield row
            if limit is not None and i >= limit:
                return


def to_amount(raw: str) -> tuple[Decimal | None, str | None]:
    """`amount` sahəsini Decimal-ə çevirir.

    Qaytarır (dəyər, xəta_kodu).  Xəta kodları:
      * ``decimal_comma`` — onluq ayırıcı vergül ilə yazılıb ("12,34")
      * ``text``          — tamamilə ədədi olmayan dəyər
      * ``empty``         — boş sahə
    """
    s = raw.strip()
    if not s:
        return None, "empty"
    try:
        return Decimal(s), None
    except InvalidOperation:
        pass
    # Azərbaycan/Excel formatı: onluq ayırıcı vergüldür — minlik ayırıcısı YOXDUR.
    fixed = s.replace("\u00a0", "").replace(" ", "").replace(",", ".")
    try:
        return Decimal(fixed), "decimal_comma"
    except InvalidOperation:
        return None, "text"


def main() -> int:
    path = csv_path()
    if not path.exists():
        print(f"XƏTA: {path} tapılmadı. Əvvəlcə: python src/gen_w1.py {sid_str()}")
        return 1

    totals: dict[str, dict[str, Decimal]] = defaultdict(lambda: defaultdict(Decimal))
    errors: dict[str, int] = defaultdict(int)
    bad_samples: list[dict] = []
    n_rows = 0
    n_bad = 0
    total_sum = Decimal(0)

    tracemalloc.start()
    t0 = time.perf_counter()

    it = read_rows(path)
    header = next(it)
    idx = {name: i for i, name in enumerate(header)}
    if set(("category", "store", "amount")) - idx.keys():
        print(f"XƏTA: gözlənilməyən başlıq: {header}")
        return 1

    ci, si, ai = idx["category"], idx["store"], idx["amount"]

    for row in it:
        n_rows += 1
        if len(row) != len(header):          # sütun sürüşməsi nəzarəti
            errors["column_shift"] += 1
            continue
        value, err = to_amount(row[ai])
        if err is not None:
            errors[err] += 1
            n_bad += 1
            if len(bad_samples) < 10:
                bad_samples.append({"line": n_rows, "raw": row[ai], "reason": err})
        if value is None:
            continue
        totals[row[ci]][row[si]] += value
        total_sum += value

    elapsed = time.perf_counter() - t0
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    # ---------------------------------------------------------------- çıxış
    flat = [
        {"category": cat, "store": store, "total_amount": float(v), "total_str": str(v)}
        for cat, stores in sorted(totals.items())
        for store, v in sorted(stores.items())
    ]

    summary = {
        "student_id": sid_str(),
        "source_file": path.name,
        "rows_read": n_rows,
        "bad_amount_rows": n_bad,
        "bad_reason_counts": dict(errors),
        "rows_used": n_rows - errors.get("column_shift", 0) - errors["empty"],
        "distinct_categories": len(totals),
        "distinct_stores": len({s for st in totals.values() for s in st}),
        "grand_total": float(total_sum),
        "grand_total_str": str(total_sum),
        "elapsed_sec": round(elapsed, 3),
        "peak_mem_mb": round(peak / 1024 / 1024, 2),
        "current_mem_mb": round(current / 1024 / 1024, 2),
        "bad_samples": bad_samples,
        "method": "generator + csv.reader + Decimal (no pandas)",
    }

    with open(out_path("stream_agg.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    with open(out_path("stream_agg.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["category", "store", "total_amount"])
        for r in flat:
            w.writerow([r["category"], r["store"], r["total_str"]])

    print(json.dumps({k: v for k, v in summary.items() if k != "bad_samples"},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
