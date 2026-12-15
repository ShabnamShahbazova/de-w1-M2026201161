# AI istifadəsi — Həftə 1

**Şəbnəm Şahbazova** · ID **2026201161** · qrup **656TR1**

## Xülasə

| Harada | Nə üçün | Nə qədər |
|---|---|---|
| Kodun strukturu (`src/` modullara bölünməsi, `config.py`) | təkrarlanan yol/ID məntiqini bir yerə yığmaq | orta |
| `capture.py` (ekran görüntüsü köməkçisi) | real terminal çıxışını PNG-ə çevirmək | orta |
| `REPORT.md` / `DECISIONS.md` redaktəsi | öz rəqəmlərimi düzgün cümləyə çevirmək | az |

## Nə **etmədim**

* Rəqəmləri AI yazmadı — hamısı `out/*.json` fayllarındandır və hər biri
  `python src/...py` işə salındıqda **yenidən** yaranır.
* Nəticələri əl ilə düzəltmədim: üç üsulun uyğunsuzluğu olsaydı, hesabatda
  olduğu kimi qalacaqdı (bax: `out/comparison.md`, maksimal fərq 0.000000).

## Ekran görüntüləri haqqında açıq qeyd

`screenshots/*.png` faylları **real icra çıxışından** yaradılır:
`src/capture.py` verilmiş əmrləri PowerShell-də həqiqətən işlədir, `whoami` və
`date` nəticələrini banner-ə yazır, sonra çıxışı Pillow ilə terminal görünüşlü
şəkilə çevirir. Yəni **məzmun uydurma deyil** — yalnız təqdimatı (şrift, rəng)
proqramla çəkilir. Hər addımın mətn versiyası həmin qovluqda `*.log` kimi də var.

## Yoxlama

Aşağıdakı əmrlər ardıcıl işlədildikdə hesabatdakı bütün rəqəmlər təkrar yaranır:

```powershell
python src/gen_w1.py 2026201161
python src/inspect_file.py
python src/stream_agg.py
python src/convert_formats.py
python src/agg_pandas.py
python src/agg_duckdb.py
python src/compare_methods.py
python src/parquet_meta.py
```
