# 07. Monitorinq planı
CAP domen VII

## Nə izlənir (7.1)
| Metrik | Yaşıl | Sarı | Qırmızı | Tezlik | Məsul | Mənbə |
|---|---|---|---|---|---|---|
| Elektronikada stok çatışmazlığı payı | < 2% | 2–10% | > 10% | Həftəlik | Təchizat | Anbar |
| Rüblük gəlir dəyişikliyi | > −5% | −5…−10% | < −10% | Aylıq | Kommersiya | POS |

## Yoxlamanı necə işə salmaq
`python scripts/monitor.py --baseline output/q2.csv --current <yeni_ay>.csv --config monitor_config.json`

## Rekalibrasiya (7.2)
Stok payı 2 həftə ardıcıl sarıdırsa, təchizat planı yenidən baxılır.

## Təlim (7.3)
Mağaza müdirlərinə həftəlik hesabatın oxunması üzrə 30 dəqiqəlik izah.

## Biznes keysin yoxlanması (7.4)
| Nöqtə | Gözlənti | Faktiki | Qeyd |
|---|---|---|---|
| Q4 sonu | Elektronika Q2 səviyyəsinə qayıdır | — | |

## Yan təsirlər (7.5)
Ehtiyat stokun artması anbar xərclərini artıra bilər.

## Sənədləşmə (7.6)
- Bütün fayllar: examples/retail_q3/ · Versiya: 1.0
