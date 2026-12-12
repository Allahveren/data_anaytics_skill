# 02. Analitik problemin çərçivəsi
CAP domen II

## Analitik sual (2.1)
- Tip: Diaqnostik
- Sual: Q2 ilə Q3 arasında gəlir dəyişikliyinin neçə faizi hansı mağaza × kateqoriya seqmentlərindən gəlir və bu seqmentlərdə stok çatışmazlığı olubmu?
- Hədəf: gəlir (AZN, cəm)
- Analiz vahidi: mağaza × kateqoriya × gün
- Populyasiya və dövr: 8 mağaza, 4 kateqoriya, 2026-04-01 – 2026-09-30

## Drayverlər və fərziyyələr (2.2)
| # | Fərziyyə | İstiqamət | Lazımi data | Yoxlama |
|---|---|---|---|---|
| H1 | Stok çatışmazlığı elektronikada satışı azaldıb | − | stockout bayrağı | Dekompozisiya + stok payı |
| H2 | Qiymət artımı satış həcmini azaldıb | − | qiymət | Həcm/dərəcə ayrılması |
| H3 | Mövsümi azalma | − | gündəlik gəlir | Aylıq trend |

## Fərziyyələr (2.3)
- POS datası tamdır; geri qaytarmalar ayrıca sətirlərdə mənfi gəlir kimi görünür.

## Uğur meyarları (2.4)
- Biznes: Q4 büdcəsi səbəbə uyğun bölüşdürülür.
- Analitik: düşüşün ≥ 80%-ni izah edən seqmentlər tapılır.

## Baza (2.5)
Q2 gəliri 4,884,734.80 AZN (bax: metric_definitions.md).

## Risklər (2.6)
| Risk | Ehtimal | Təsir | Azaltma |
|---|---|---|---|
| Stok datası natamamdır | O | Y | Təchizat şöbəsi ilə yoxlamaq |
| Korrelyasiyanı səbəb kimi oxumaq | O | O | Nəticələri mağaza müdirləri ilə təsdiqləmək |

## Təsdiq (2.7)
- [x] 2026-10-06 tarixində razılaşdırıldı.
