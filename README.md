# de-w1-M2026201161 — Mühit, formatlar və böyük fayllar

**Şəbnəm Şahbazova** · Tələbə ID: **2026201161** · Qrup: **656TR1**
AzTU · Python ilə Data Mühəndisliyi (magistratura) · Həftə 1 fərdi tapşırıq

---

## Nə var bu repoda

| Yol | Nə üçündür |
|---|---|
| `src/gen_w1.py` | Fərdi dataset generatoru (`python src/gen_w1.py 2026201161`) |
| `src/inspect_file.py` | Faylı açmadan tanıma: sətir sayı, ölçü, ilk sətirlər, tip təxmini |
| `src/stream_agg.py` | **3-cü addım:** generator + `csv.reader`, `tracemalloc`, pandas yoxdur |
| `src/convert_formats.py` | **4-cü addım:** JSONL / Parquet (snappy, zstd) + benchmark |
| `src/agg_pandas.py` | **5-ci addım (a):** `chunksize=200_000` ilə eyni aqreqasiya |
| `src/agg_duckdb.py` | **5-ci addım (b):** DuckDB ilə eyni aqreqasiya |
| `src/compare_methods.py` | Üç üsulun nəticə müqayisəsi (`out/comparison.md`) |
| `src/capture.py` | Ekran görüntüləri: real çıxışı tutub `screenshots/*.png` yazır |
| `src/regen_screenshots.py` | Bütün görüntüləri `.log`-lardakı əmrlərlə **yenidən** çəkir |
| `out/` | Bütün ölçmələrin maşın-oxunaqlı nəticələri (JSON/CSV) |
| `screenshots/` | `whoami`, `date` və ID görünən ekran görüntüləri |
| `REPORT.md` | 1 səhifəlik hesabat — öz rəqəmlərimlə |
| `DECISIONS.md` | Qərar jurnalı (5 qərar, rədd edilən alternativlər) |
| `AI_USAGE.md` | AI alətindən harada və necə istifadə olundu |

## Quraşdırma

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## İşləmə ardıcıllığı

```powershell
python src/gen_w1.py 2026201161      # data/sales_2026201161.csv yaranır (git-ə düşmür)
python src/inspect_file.py           # → out/inspect.json
python src/stream_agg.py             # → out/stream_agg.{json,csv}
python src/convert_formats.py        # → out/format_bench.json
python src/agg_pandas.py             # → out/agg_pandas.{json,csv}
python src/agg_duckdb.py             # → out/agg_duckdb.{json,csv}
python src/compare_methods.py        # → out/comparison.md
```

## Ekran görüntülərini yenidən çəkmək

```powershell
python src/regen_screenshots.py --dry-run   # yalnız plan: hansı addım, hansı əmrlər
python src/regen_screenshots.py             # hamısını yenidən çək
python src/regen_screenshots.py 05_three_ways   # yalnız seçilmiş addım
```

`screenshots/*.log`-dakı `PS> ...` sətirləri oxunur və `src/capture.py` eyni
adla yenidən işlədilir: banner-dəki `whoami`, `date`, `pip list`, `python
--version` **cari maşının** real nəticələri ilə yenilənir. Mətn əl ilə
dəyişdirilmir — PNG-də də həmin mətn təsvir olunub, ona görə həm log, həm
şəkil eyni icradan doğmalıdır.

## Əsas rəqəmlər (bir baxışda)

| Göstərici | Dəyər |
|---|---|
| Data sətri | **993 959** |
| Xam CSV ölçüsü | **39.99 MB** |
| Kateqoriya × mağaza qrupu | **24** |
| Ümumi məbləğ | **33 008 310.19** |
| Ədədə çevrilməyən sətir | **2 942** (0.296%) — hamısı onluq vergüllü |
| Ən yığcam format | **Parquet zstd — 4.69 MB** (normallaşdırılmış CSV-dən 9× kiçik) |

Tam təfərrüat: [`REPORT.md`](REPORT.md).

## Data haqqında

`data/` qovluğu repoda **yoxdur** (`.gitignore`-dadır) — fayllar generatorla tam bərpa olunur:
eyni ID həmişə eyni faylı verir (`random.Random(sid)`).
