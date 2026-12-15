# Üç üsulun müqayisəsi — ID 2026201161

| üsul | generator + Decimal | pandas chunksize | DuckDB |
|---|---|---|
| sətir sayı | 993959 | 993959 | 993959 |
| ədədə çevrilməyən | 2942 | 2942 | 2942 |
| qrup sayı (kateqoriya × mağaza) | 24 | 24 | 24 |
| ümumi məbləğ | 33008310.19 | 33008310.19 | 33008310.19 |
| müddət, s | 7.194 | 4.195 | 1.257 |
| pik yaddaş, MB | 0.07 | 15.72 | 32.32 |

**Qrup-qrup maksimal fərq:** 0.000000 (float yuvarlaqlaşdırma səviyyəsi)
**Nəticələr eynidir:** BƏLİ

> `generator + Decimal` dəqiq onluq arifmetikası işlədir, `pandas`/`DuckDB` isə
> IEEE-754 `double` istifadə edir; fərq yalnız son onluq rəqəmlərdə görünür.
