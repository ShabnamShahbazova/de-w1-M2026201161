# Qərar jurnalı — Həftə 1

**Şəbnəm Şahbazova** · ID **2026201161** · qrup **656TR1**

Hər qərar: nə seçdim → hansı alternativi rədd etdim → niyə (öz datamla).

---

## 1. Onluq vergüllü `amount` dəyərləri: **çevirmək**, atmaq yox

* **Seçim:** `"102,2"` → `102.2`. `src/stream_agg.py → to_amount()` əvvəl `Decimal(raw)`
  cəhd edir, alınmasa **yalnız onluq vergülü** nöqtə ilə əvəz edir. Düzəliş
  `bad_reason_counts["decimal_comma"]` altında sayılır.
* **Rədd edilən alternativlər:**
  1. *Belə sətirləri silmək* — 2 942 sətir (0.296%) itərdi, ümumi məbləğ
     **33 008 310.19 → 32 907 816.91** düşərdi (**−100 493.28**, −0.3054%).
  2. *`errors="coerce"` ilə NaN edib toplamamaq* — eyni itki, üstəlik səbəb
     görünməz olardı.
  3. *Bütün vergülləri minlik ayırıcısı saymaq* (`"1.234"` → `1234`) — bu datada
     minlik ayırıcısı **yoxdur** (generator `f"{amt}"` yazır), ona görə belə qayda
     `102,2`-u **1022** edərdi: 10× səhv.
* **Niyə bu:** düzəliş **deterministdir** və generatorun kodundan sübut olunur;
  hər düzəliş sayılır, yəni audit izi qalır.

## 2. Format müqayisəsi üçün **normallaşdırılmış** baza faylı

* **Seçim:** xam CSV-dən əlavə `sales_clean.csv` yazıram (`amount` → double,
  `sold_at` → date) və benchmark-ı onun üzərində aparıram.
* **Rədd edilən alternativ:** xam CSV-ni birbaşa JSONL/Parquet ilə müqayisə etmək.
* **Niyə:** xam CSV-də `amount` **mətn**dir (`"102,2"`). Parquet-ə double kimi yazsaq,
  CSV "oxuyanda hər dəyəri parse etməlidir", Parquet isə "hazır binary oxuyur" —
  müqayisə formatın yox, **tip çevrilməsinin** xeyrinə olardı. Hər 4 fayl eyni
  sxemi daşıyanda fərq yalnız formatdan gəlir. Bunun qiyməti: normallaşdırılmış CSV
  xam CSV-dən **2.35 MB böyükdür** (42.34 vs 39.99), çünki Arrow `double`-u tam
  dəqiqliklə yazır — bunu hesabatda qeyd etdim.

## 3. Sütun-sütun oxuma üçün **Parquet**, saxlama üçün **zstd**

* **Seçim:** davamlı saxlama → **Parquet + zstd** (4.69 MB); tez-tez oxunan ara
  fayl → snappy (7.62 MB, `amount` 0.005 s).
* **Rədd edilən alternativlər:**
  1. *JSON Lines* — 96.39 MB (2.3× böyük), tam oxunma 2.268 s (**57×** yavaş),
     sütun seçimi fiziki mümkün deyil (`amount` üçün 1.927 s = **321×** yavaş).
  2. *Yalnız snappy* — oxumağa 0.001 s sürətlidir, amma 2.93 MB çox yer tutur;
     arxiv üçün bu mübadilə sərfəli deyil.
  3. *CSV* — insan-oxunaqlıdır, amma 42.34 MB və tip məlumatı yoxdur; 25.2% sətirdə
     `store` dəyərində vergül olduğu üçün sadəlövh `split` ilə 250 661 sətir pozulur.

## 4. Aqreqasiya alqoritmi: **`Decimal`** (dəqiqlik) vs `float` (sürət)

* **Seçim:** 3-cü addımda (generator + `csv.reader`) `Decimal` ilə cəm.
* **Rədd edilən alternativ:** `float` ilə cəm — 2× sürətli olardı.
* **Niyə:** tapşırığın tələbi üç üsulun **eyni** nəticə verməsidir; `Decimal`
  istinad (reference) rolunu oynayır. Nəticə: hər üç üsul **33 008 310.19**,
  maksimal qrup fərqi **0.000000**. Qiyməti: 7.194 s vs pandas 4.195 s — yəni
  **1.7×** yavaş, amma pik yaddaş **0.07 MB** (pandas 15.72 MB).

## 5. `tracemalloc` ilə yaddaş ölçməsi — və onun məhdudiyyəti

* **Seçim:** yaddaşı `tracemalloc` ilə ölçürəm, nəticələri olduğu kimi verirəm.
* **Rədd edilən alternativ:** `psutil.Process().memory_info().rss` (bütün prosesin
  real yaddaşı).
* **Niyə:** `tracemalloc` yalnız **Python** ayırmalarını izləyir — bu, üç üsulu
  bərabər müqayisə etməyə imkan verir, amma DuckDB-nin C++ buffer-i görünmür
  (32.32 MB rəqəmi real istifadədən **azdır**). Bunu gizlətmək əvəzinə hesabatda
  açıq yazdım; `rss` alternativi isə interpretatorun öz yaddaşını da saydığı üçün
  metodlar arasında səs-küy yaradırdı.
