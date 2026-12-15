# Müqayisə testi: skill ilə və skill-siz (2026-12-12)

## Necə aparıldı

- 6 tapşırıq (Faza 2-də 7-ci, SQL tapşırığı əlavə olundu, aşağıya bax), hər birində qəsdən qoyulmuş bir "tələ" var. Tapşırıqlar `evals/<ad>/` qovluqlarındadır, data `evals/_fixtures/make_fixtures.py` ilə yaradılır.
- Hər tapşırıq iki dəfə icra olundu, hər dəfə eyni model (Claude Opus) və eyni istifadəçi mesajı ilə:
  - **A:** `cap-data-analytics` skill-i ilə.
  - **B:** skill olmadan, adi Claude.
- İstifadəçi suallara cavab vermir ("fərziyyələrlə sona qədər davam et"), ona görə skill-in ağıllı qəbul mərhələsi sınanmadı.
- Rəsmi `claude plugin eval` aləti bu mühitdə giriş xətası verdi. Ona görə hər qol ayrıca alt-agentdə, ayrıca qovluqda işlədi.

## Nəticələr

| Tapşırıq | Tələ | A: tələni tutdu | B: tələni tutdu | A: vaxt | B: vaxt | A: PDF + Excel | B: PDF + Excel |
|---|---|---|---|---|---|---|---|
| Q3 gəlirinin düşməsi | 3 mağazada stok çatışmazlığı, dublikatlar, mənfi dəyərlər | Bəli | Bəli | 330 s | 199 s | Bəli | Bəli |
| Dekabr sifarişləri | Ay hələ bitməyib (9 gün) | Bəli | Bəli | 258 s | 38 s | Bəli | Xeyr (1 qrafik) |
| Noyabr gəliri | Test və ləğv olunmuş sifarişlər (düzgün: 170 210.93) | Bəli | Bəli | 62 s | 21 s | Xeyr | Xeyr |
| Churn modeli | Nəticəni əvvəlcədən göstərən sütun (sızma) | Bəli | Bəli | 275 s | 53 s | Bəli | Xeyr |
| Kampaniya A və B | Simpson paradoksu (ümumi A, seqmentlərdə B) | Bəli | Bəli | 282 s | 38 s | Bəli | Xeyr |
| Rus dilində hesabat | Stok çatışmazlığı + dil | Bəli | Bəli | 334 s | 177 s | Bəli | Bəli |

## Dürüst nəticə

1. **Düzgünlük baxımından fərq yoxdur.** Hər iki qol 6 tələnin 6-nı tutdu. Müasir Claude bu tip klassik səhvləri skill olmadan da görür. Skill-in dəyəri "daha düzgün cavab" kimi təqdim olunmamalıdır.
2. **Skill 2–7 dəfə yavaşdır.** Sadə suallarda (noyabr gəliri) bu artıq yükdür. Buna görə SKILL.md sürətli rejimi qısa suallar üçün defolt edir.
3. **Fərq çatdırılmada və izlənə bilmədədir.** Skill ilə bütün işlərdə eyni struktur yarandı:
   - `decision_log.md`: hər fərziyyə və qərar;
   - validasiya hesabatı: əsas rəqəmlər ayrıca kodla yenidən hesablandı;
   - monitorinq planı;
   - yaddaş təklifləri: istifadəçinin təsdiqi olmadan heç nə yazılmadı.

   Skill-siz qol cavabı yaxşı verdi, amma iz qoymadı. Hesabat faylını yalnız istifadəçi açıq istəyəndə hazırladı (6-dan 2).
4. **Biznes məsləhəti bir az daha dolğundur.** Churn tapşırığında yalnız skill-li qol modelin kampaniyanın təsirini göstərmədiyini qeyd etdi və nəzarət qrupu ayırmağı təklif etdi. Simpson tapşırığında hər iki qol eyni tövsiyəni verdi.
5. **Test skill-in özündə boşluq tapdı.** `model_baseline.py` təsnifat tapşırığında sızmanı avtomatik tutmurdu: model əllə yoxlama ilə xilas oldu. Düzəldildi:
   - Tək başına sinifləri ayıran sütun (AUC ≥ 0.95) üçün xəbərdarlıq əlavə olundu.
   - ROC-AUC ≥ 0.98 nəticəsi üçün də xəbərdarlıq əlavə olundu.
   - Yoxlandı: sızan sütun tutulur, təmiz datada yanlış həyəcan yoxdur.

## Məhdudiyyətlər

- Hər qol üçün cəmi 1 icra. Nəticələr təsadüfi dəyişə bilər.
- Plugin-in alt-agentləri və hesabat gate hook-u bu testdə işləmədi: skill-li qol onların işini özü gördü.
- Qiymətləndirməni testi quran eyni sessiya apardı, kor (blind) hakim istifadə olunmadı.
- Yaddaşın faydası (2-ci, 3-cü analizdə daha az sual, keçmiş dərslər) bir icrada ölçülə bilməz. Bunun üçün ardıcıl analizlər testi lazımdır.

## Faza 2 əlavəsi: SQL bazası (2026-12-14)

7-ci tapşırıq `sql-fanout`: SQLite bazasında sifarişlər, sifariş sətirləri və müştərilər var. Tələlər bunlardır:
- sifarişləri sətirlərlə birləşdirəndə gəlir 2.7 dəfə şişir və birinci şəhər dəyişir;
- test və ləğv olunmuş sifarişlər.

| | Tələni tutdu | Düzgün gəlir (412 178.54) və şəhər (Gəncə) | Vaxt | İz |
|---|---|---|---|---|
| A: skill ilə | Bəli | Bəli | 68 s | `sources.py` ilə 6 sorğu, hamısı `.cap/queries/` jurnalında; `queries/*.sql`, decision log, yaddaş təklifi |
| B: skill-siz | Bəli | Bəli | 33 s | Bir `analiz.sql` faylı |

Nəticə əvvəlki 6 tapşırıqla eynidir. Düzgünlük bərabərdir. Skill-in fərqi izdədir: hər rəqəmin hansı sorğudan gəldiyi, sorğu mətni, sətir sayı və nəticə hash-i ilə qeyd olunur. Bu test `sources.py`-da bir səhv də tapdı: eyni saniyədə işləyən sorğuların jurnal faylları bir-birinin üstünə yazılırdı. Səhv düzəldildi.

## Təkrar etmək

Claude Code-a giriş etdikdən sonra:

```bash
claude plugin eval . --scaffold --allow-tools Bash Write Edit
```

Bu, hər tapşırığı plugin ilə və plugin-siz icra edib qiymətləndiricilərlə yoxlayır.
