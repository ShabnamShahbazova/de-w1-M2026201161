# Həftə 1 — Hesabat

**Şəbnəm Şahbazova** · ID **2026201161** · qrup **656TR1**
Data: 2026-12-15 · Repo: `de-w1-M2026201161`

---

## 0. Data (öz rəqəmlərim)

| Göstərici | Dəyər |
|---|---|
| Fayl | `sales_2026201161.csv` |
| Sətir sayı (başlıqla) | 993 960 — **data sətri 993 959** |
| Ölçü | **39.99 MB** (41 934 791 bayt) |
| Kateqoriya | 6 (`idman`, `aptek`, `oyuncaq`, …) |
| Mağaza | 4 (`Bakı, Nərimanov`, `Gəncə`, `Sumqayıt`, `Şəki`) |
| Kateqoriya × mağaza qrupu | **24** |
| Ümumi məbləğ | **33 008 310.19** |
| Ədədə çevrilməyən `amount` | **2 942** (0.296%) |
| Tarix aralığı | 2026-01-01 … 2026-11-28 |

---

## (a) Hansı format ən səmərəlidir?

Hər müddət **3 ölçmənin ortasıdır**, fayllar eyni 993 959 sətri və eyni sxemi daşıyır
(amount → `double`, sold_at → `date`). Ölçmə `src/convert_formats.py` ilə aparılıb
(`out/format_bench.json`); yazma müddəti ölçüldüyü fayl elə həmin formatın oxunduğu
fayldır — ölçü və müddət bir-birinə uyğundur.

| Format | Ölçü, MB | Yazma, s | Tam oxunma, s | Yalnız `amount`, s | `amount` qazancı |
|---|---|---|---|---|---|
| CSV (normallaşdırılmış) | 42.34 | 0.216 | 0.078 | 0.039 | 2.0× |
| JSON Lines | **96.39** | **3.443** | **2.268** | 1.927 | 1.2× |
| Parquet — snappy | 7.62 | 0.199 | 0.046 | **0.005** | **9.2×** |
| Parquet — zstd | **4.69** | 0.221 | **0.040** | 0.006 | 6.7× |

**Nəticə.** Mənim datamda ən səmərəli format **Parquet (zstd)**-dir:

* ölçü: **4.69 MB** — normallaşdırılmış CSV-dən **9.0×**, JSONL-dən **20.5×** kiçik;
* tam oxunma: **0.040 s** — CSV-dən **1.95×**, JSONL-dən **57×** sürətli;
* yalnız `amount` sütunu: **0.006 s** — CSV-dən **6.5×**, JSONL-dən **321×** sürətli.
  Parquet sütun-sütun oxunduğu üçün qalan 4 sütun ümumiyyətlə diskdən oxunmur.

Snappy oxumağa bir az daha sürətlidir (`amount` üçün **0.005 s**, tam oxunma 0.046 s),
amma **1.6× çox yer** tutur (7.62 MB) və yazmağa cəmi 0.02 s qazandırır. Yazma müddətləri
hər dörd formatda da **0.2–0.22 s**-dir — sıxışdırma yazmanı demək olar ki, bahalaşdırmır;
**JSONL yeganə istisnadır: 3.443 s** (16× yavaş), çünki hər sətir ayrıca
JSON sətri kimi serializasiya olunur.

**JSON Lines niyə ən pisdir?** Hər sətirdə açar adları (`"id"`, `"category"`, `"store"`,
`"amount"`, `"sold_at"`) təkrarlanır: 96.39 MB, yəni normallaşdırılmış CSV-dən **2.3×**
böyük. Üstəlik sütun seçimi fiziki olaraq mümkün deyil — `amount`-u almaq üçün **hər sətri
tam parse etmək** lazımdır, buna görə "yalnız sütun" oxunması cəmi **1.2×** qazanc verir
(CSV-də 2.0×, Parquet-də 6.7–9.2×).

> Qeyd: normallaşdırılmış CSV (42.34 MB) xam CSV-dən (39.99 MB) **2.35 MB böyükdür**,
> çünki Python yazanda `0.1` kimi qısa görünən `double`-u, Arrow isə tam dəqiqliklə
> (`0.10000000000000001`) yazır. Eyni data, fərqli mətn təqdimatı — CSV-nin ölçüsü
> dəyərlərin necə formatlandığından asılıdır, Parquet-də isə ikili (binary) təqdimat
> olduğu üçün bu problem yoxdur.

---

## (b) `store` sütununda vergül — niyə sütunlar sürüşməyib?

`store` dəyərlərindən biri `Bakı, Nərimanov`-dur, yəni **dəyərin içinə vergül düşür**.
Generator faylı `csv.writer` ilə yazır, o isə RFC 4180-ə uyğun olaraq belə sahələri
**dırnaq içində** saxlayır. Faylın ilk sətirləri (bayt-bayt):

```
id,category,store,amount,sold_at
1,idman,"Bakı, Nərimanov",102.2,2026-05-09
2,aptek,Şəki,20.57,2026-09-10
```

Yəni vergül **dırnağın içindədir** və sahə ayırıcısı sayılmır. Ona görə:

* `csv.reader` / `pandas.read_csv` / DuckDB `read_csv` faylı **düzgün** oxuyur —
  sütun sürüşməsi **0 sətir**;
* əvəzində `line.split(",")` kimi sadəlövh oxuma **250 661 sətri (25.218%)** pozur
  (`out/inspect.json`, `src/inspect_file.py`).

Sürüşmənin olmadığını iki yolla yoxladım: (1) `stream_agg.py` hər sətirdə
`len(row) != len(header)` şərtini sayır — nəticə **0**; (2) `inspect_file.py`
sadəlövh `split` ilə müqayisə edib pozulan sətirlərin sayını göstərir.

---

## (c) Ədədə çevrilməyən sətirlər

**Səbəb.** 2 942 sətirdə `amount` **onluq ayırıcısı vergüllə** yazılıb: `102,2` əvəzinə
`102.2`. Azərbaycan/Excel onluq formatıdır. `float("102,2")` uğursuz olur.

**Emal.** Dəyəri **silərdim, data itərdi** — ona görə düzəltdim:

1. `to_amount()` əvvəl `Decimal(raw)` cəhd edir;
2. alınmasa, **yalnız onluq vergülü** əvəz edir (`s.replace(",", ".")`) və yenidən
   çevirir; minlik ayırıcısı olmadığı generator kodundan məlumdur;
3. hər düzəliş `bad_reason_counts` altında sayılır → `{"decimal_comma": 2942}`;
4. düzəlişdən sonra **bütün 993 959 sətir** istifadə olunur (`rows_used`).

**Nəticəyə təsiri: +100 493.28 (0.3054%).** Düzəliş olmasaydı ümumi məbləğ
**32 907 816.91** olacaqdı, düzgün cavab **33 008 310.19**-dur. Orta vergüllü dəyər
**34.16** — yəni "kiçik sətirlərdir, əhəmiyyətsizdir" fərziyyəsi yanlışdır: 0.3% sətir
gəlirin 0.3%-ni **sistemli olaraq aşağı** göstərir.

---

## 5. Üç üsul — eyni nəticə, fərqli qiymət

| Üsul | Sətir sayı | Ədədə çevrilməyən | Qrup | Ümumi məbləğ | Müddət, s | Pik yaddaş, MB |
|---|---|---|---|---|---|---|
| Generator + `csv.reader` + `Decimal` | 993 959 | 2 942 | 24 | 33 008 310.19 | **7.194** | **0.07** |
| pandas `chunksize=200_000` | 993 959 | 2 942 | 24 | 33 008 310.19 | 4.195 | 15.72 |
| DuckDB `read_csv` + `GROUP BY` | 993 959 | 2 942 | 24 | 33 008 310.19 | **1.257** | 32.32 |

**Nəticələr tam eynidir** — qrup-qrup maksimal fərq **0.000000**.

* **Yaddaş:** generator üsulu faylı heç vaxt tam yükləmir — pik **0.07 MB**,
  yəni pandas-dan **225×**, DuckDB-dən **460×** az (tracemalloc yalnız Python
  ayırmalarını sayır; DuckDB-nin C++ buffer-i bu rəqəmə düşmür — ona görə bu
  sütun üsullar arasında bərabər ölçü deyil).
* **Sürət:** DuckDB **1.257 s** ilə ən sürətlidir (4 thread, vəktorlaşdırılmış oxuma),
  generator üsulu **7.194 s** ilə ən yavaşıdır — çünki hər dəyər üçün `Decimal`
  obyekti yaradılır. `Decimal` dəqiq onluq arifmetikası verir, `float` vermir;
  fərq bu datada **0.000000** çıxdı, çünki məbləğlər 2 onluq rəqəmlidir.
* **Praktik seçim:** 1 GB+ fayl, yaddaş məhdudiyyəti → generator; adi ETL →
  DuckDB; artıq pandas ekosistemindəsinizsə → `chunksize`.

---

## Maraqlı məsləhətlərdən nə sınadım

1. **Faylı açmadan tanımaq** (`wc -l` / `du -h` / `head` ekvivalenti) —
   `src/inspect_file.py` 40 MB faylın sətir sayını 0.05 s-də sayır, Excel açmır.
2. **DuckDB tip təxmini** — `DESCRIBE SELECT * FROM read_csv_auto(...)` faylın
   `amount` sütununu **VARCHAR**, `sold_at`-ı **DATE** kimi tanıdı; pandas isə
   `amount`-u `str`, tarixi `str` saxlayır. Tip təxminini görmək təmizləmə qərarını
   əvvəlcədən verir.
3. **Parquet-in içinə baxmaq** — `ParquetFile(...).metadata` göstərdi ki, hər iki
   faylda **10 row group** var, hər sütunda `null_count = 0` və `amount`
   min/max statistikası **0.18 … 2006.37**-dir. Bu, "filtr lazımdırsa, row group
   atlama işləyəcək" deməkdir.

**Öyrəndiyim bir cümlə:** format seçimi "hansı daha kiçikdir" sualı deyil — Parquet-də
sütun seçimi fiziki olaraq qalan sütunları diskdən oxumur, JSON Lines-da isə
struktur məlumat hər sətirdə təkrarlanır və bu iki faktor ölçmədə 9.3× vs 1.17× kimi
görünür.
