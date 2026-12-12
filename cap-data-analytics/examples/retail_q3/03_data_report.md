# 03. Data hesabatı
CAP domen III

## Mənbələr (3.1-3.2)
| Data | Niyə | Mənbə | Mövcuddur | Səviyyə | Dövr | Prioritet |
|---|---|---|---|---|---|---|
| Satışlar | H1-H3 | POS ixracı (retail_sales_sample.csv) | Bəli | gün × mağaza × kateqoriya | Apr–Sen 2026 | Yüksək |
| Stok bayrağı | H1 | Anbar sistemi (eyni faylda) | Bəli | eyni | eyni | Yüksək |

## Data idarəetməsi (3.3)
- Xam data: examples/retail_sales_sample.csv (dəyişdirilmir) · Təmiz data: output/clean.csv · Şəxsi data: yoxdur

## Sətir sayları (3.4)
| Addım | Sətir | Qeyd |
|---|---|---|
| Yükləndi | 5868 | |
| Təkrarlar silindi | 5856 | 12 tam təkrar |
| Geri qaytarmalar çıxarıldı | 5851 | 5 mənfi gəlir sətri |

## Keyfiyyət (3.6)
| Ölçü | Status | Detal |
|---|---|---|
| Tamlıq | OK | units sütununda 10 boş xana medianla dolduruldu |
| Etibarlılıq | Issue | 5 mənfi gəlir sətri (geri qaytarma) |
| Unikallıq | Issue | 12 təkrar sətir silindi |
| Uyğunluq | Issue | Şəhər adlarında variantlar (Baku/Bakı, GƏNCƏ/Gəncə) düzəldildi |

## Tətbiq olunan təmizləmə (3.5)
Bax: output/clean_cleaning_log.md. Bütün addımlar 2026-10-06 tarixində təsdiqləndi.

## Kəşfiyyat nəticələri (3.6-3.7)
- Aylıq gəlir iyuldan etibarən azalır (output/eda/trend.png).

## Çərçivəyə təsiri (3.8)
Dəyişiklik yoxdur.
