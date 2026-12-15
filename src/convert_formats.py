"""4-cü addım — format çevrilməsi və benchmark.

Xam CSV birdəfəlik *normallaşdırılır* (amount → double, vergüllü onluq düzəldilir)
və dörd fayl yazılır:

    data/sales_clean.csv            — normallaşdırılmış CSV (baza xətti)
    data/sales.jsonl                — JSON Lines
    data/sales_snappy.parquet       — Parquet + snappy
    data/sales_zstd.parquet         — Parquet + zstd

Sonra hər fayl üçün 3 ölçmənin ortası ilə ölçülür:
  * tam oxunma (bütün sütunlar)
  * yalnız `amount` sütununun oxunması

İstifadə:  python src/convert_formats.py
"""
from __future__ import annotations

import csv
import json
import os
import time
from datetime import date
from pathlib import Path
from statistics import mean

import pyarrow as pa
import pyarrow.csv as pacsv
import pyarrow.parquet as pq

from config import DATA, csv_path, out_path, sid_str

SCHEMA = pa.schema([
    ("id", pa.int64()),
    ("category", pa.string()),
    ("store", pa.string()),
    ("amount", pa.float64()),
    ("sold_at", pa.date32()),
])

BATCH = 100_000
RUNS = 3


# ---------------------------------------------------------------- yazma
def _fixed_amount(raw: str) -> float | None:
    s = raw.strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        pass
    try:
        return float(s.replace("\u00a0", "").replace(" ", "").replace(",", "."))
    except ValueError:
        return None


def _flush(batch, sinks) -> None:
    table = pa.Table.from_pydict(batch, schema=SCHEMA)
    for sink in sinks:
        sink.write_table(table)
    for v in batch.values():
        v.clear()


def normalize_to_formats() -> dict:
    src = csv_path()
    clean_csv = DATA / "sales_clean.csv"
    jsonl = DATA / "sales.jsonl"
    pq_snappy = DATA / "sales_snappy.parquet"
    pq_zstd = DATA / "sales_zstd.parquet"

    timings = {}

    writers = {
        "snappy": pq.ParquetWriter(pq_snappy, SCHEMA, compression="snappy"),
        "zstd": pq.ParquetWriter(pq_zstd, SCHEMA, compression="zstd"),
    }
    batch = {name: [] for name in SCHEMA.names}
    n = 0

    t0 = time.perf_counter()
    with open(src, "r", encoding="utf-8", newline="") as fin, \
            open(clean_csv, "w", encoding="utf-8", newline="") as fcsv, \
            open(jsonl, "w", encoding="utf-8") as fjson:
        csvw = csv.writer(fcsv)
        csvw.writerow(SCHEMA.names)
        reader = csv.reader(fin)
        next(reader)                                    # başlıq
        for row in reader:
            rid, cat, store, amt_raw, sold_at = row
            amt = _fixed_amount(amt_raw)
            if amt is None:
                continue                                # normallaşdırmada atılır
            d = date.fromisoformat(sold_at)
            csvw.writerow([rid, cat, store, amt, sold_at])
            fjson.write(json.dumps(
                {"id": int(rid), "category": cat, "store": store,
                 "amount": amt, "sold_at": sold_at},
                ensure_ascii=False) + "\n")
            batch["id"].append(int(rid))
            batch["category"].append(cat)
            batch["store"].append(store)
            batch["amount"].append(amt)
            batch["sold_at"].append(d)
            n += 1
            if len(batch["id"]) >= BATCH:
                _flush(batch, writers.values())
    if batch["id"]:
        _flush(batch, writers.values())
    for w in writers.values():
        w.close()
    timings["normalize_all_formats_sec"] = round(time.perf_counter() - t0, 3)
    timings["normalized_rows"] = n

    return {
        "clean_csv": clean_csv, "jsonl": jsonl,
        "snappy": pq_snappy, "zstd": pq_zstd, "timings": timings,
    }


# ---------------------------------------------------------------- oxuma
def read_csv_full(p: Path):
    return pacsv.read_csv(p, parse_options=pacsv.ParseOptions(newlines_in_values=True))


def read_csv_amount(p: Path):
    return pacsv.read_csv(p, convert_options=pacsv.ConvertOptions(include_columns=["amount"]))


def read_jsonl_full(p: Path):
    out = []
    with open(p, "r", encoding="utf-8") as fh:
        for line in fh:
            out.append(json.loads(line))
    return out


def read_jsonl_amount(p: Path):
    # JSON Lines-da sütun seçimi YOXDUR: hər sətri tam parse etmək lazımdır.
    out = []
    with open(p, "r", encoding="utf-8") as fh:
        for line in fh:
            out.append(json.loads(line)["amount"])
    return out


def read_parquet_full(p: Path):
    return pq.read_table(p)


def read_parquet_amount(p: Path):
    return pq.read_table(p, columns=["amount"])


READERS = {
    "csv": (read_csv_full, read_csv_amount),
    "jsonl": (read_jsonl_full, read_jsonl_amount),
    "parquet_snappy": (read_parquet_full, read_parquet_amount),
    "parquet_zstd": (read_parquet_full, read_parquet_amount),
}


def bench(label: str, path: Path) -> dict:
    full_fn, amount_fn = READERS[label]
    full = [_time(full_fn, path) for _ in range(RUNS)]
    amount = [_time(amount_fn, path) for _ in range(RUNS)]
    return {
        "file": path.name,
        "size_mb": round(os.path.getsize(path) / 1024 / 1024, 2),
        "full_read_sec": round(mean(full), 3),
        "full_runs": [round(x, 3) for x in full],
        "amount_read_sec": round(mean(amount), 3),
        "amount_runs": [round(x, 3) for x in amount],
        "speedup_amount_vs_full": round(mean(full) / mean(amount), 2) if mean(amount) else None,
    }


def _time(fn, path: Path) -> float:
    t0 = time.perf_counter()
    fn(path)
    return time.perf_counter() - t0


def bench_writes(canonical: dict[str, Path]) -> dict:
    """Hər formatın YAZMA müddəti — 3 ölçmənin ortası.

    Baza cədvəl bir dəfə yaddaşa oxunur, sonra hər format öz kanonik faylına
    3 dəfə yazılır. Ölçmədən sonra fayllar yerində qalır və oxunma benchmark-ı
    məhz bu fayllar üzərində aparılır — ölçü və müddət eyni fayla aiddir.
    """
    table = pq.read_table(canonical["parquet_snappy"])   # dəqiq SCHEMA ilə
    rows = table.to_pylist()
    out: dict[str, dict] = {}
    plans = {
        "csv": lambda p: pacsv.write_csv(table, p),
        "jsonl": lambda p: _write_jsonl(rows, p),
        "parquet_snappy": lambda p: pq.write_table(table, p, compression="snappy"),
        "parquet_zstd": lambda p: pq.write_table(table, p, compression="zstd"),
    }
    for name, fn in plans.items():
        path = canonical[name]
        times = []
        for _ in range(RUNS):
            t0 = time.perf_counter()
            fn(path)
            times.append(time.perf_counter() - t0)
        out[name] = {"write_sec": round(mean(times), 3),
                     "write_runs": [round(x, 3) for x in times],
                     "size_mb": round(os.path.getsize(path) / 1024 / 1024, 2)}
        print(f"  yazma {name}: {out[name]}")
    return out


def _write_jsonl(rows: list[dict], path: Path) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")


def main() -> int:
    if not csv_path().exists():
        print(f"XƏTA: {csv_path()} yoxdur")
        return 1

    print("→ normallaşdırma və format çevrilməsi...")
    files = normalize_to_formats()
    print(f"  {files['timings']}")

    print("→ yazma müddətləri (3 ölçmə, hər format ayrıca)")
    write_bench = bench_writes({
        "csv": files["clean_csv"], "jsonl": files["jsonl"],
        "parquet_snappy": files["snappy"], "parquet_zstd": files["zstd"],
    })

    results = {}
    for label, key in (("csv", "clean_csv"), ("jsonl", "jsonl"),
                       ("parquet_snappy", "snappy"), ("parquet_zstd", "zstd")):
        print(f"→ benchmark: {label} (3 ölçmə)")
        r = bench(label, files[key])
        r["write_sec"] = write_bench[label]["write_sec"]
        r["write_runs"] = write_bench[label]["write_runs"]
        results[label] = r

    raw_size = os.path.getsize(csv_path()) / 1024 / 1024
    out = {
        "student_id": sid_str(),
        "source_raw_csv_mb": round(raw_size, 2),
        "runs_per_measure": RUNS,
        "normalize_timings": files["timings"],
        "formats": results,
    }
    with open(out_path("format_bench.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"\n{'format':<16}{'MB':>9}{'write s':>9}{'full s':>9}"
          f"{'amount s':>11}{'qazanc':>9}")
    for k, r in results.items():
        print(f"{k:<16}{r['size_mb']:>9.2f}{r['write_sec']:>9.3f}"
              f"{r['full_read_sec']:>9.3f}{r['amount_read_sec']:>11.3f}"
              f"{str(r['speedup_amount_vs_full']):>9}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
