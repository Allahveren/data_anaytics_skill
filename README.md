# CAP Analytics: Claude plugin

Claude üçün data analitika plugin-i. Hər analitika işini **CAP (Certified Analytics Professional, INFORMS)** sertifikatının əsasında duran 7 domenli çərçivə ilə aparır və nəticəni istifadəçinin dilində **Excel və ya PDF** təqdimatı kimi verir.

*A Claude Code plugin (and claude.ai skill) that runs analytics work along the INFORMS CAP framework, remembers your metrics and data traps, has an independent reviewer check the numbers, and delivers Excel or PDF reports in the user's language.*

## Adi Claude-dan nə fərqi var

Adi Claude da fayla baxıb düzgün cavab verə bilir. [Müqayisə testi](evals/AB_RESULTS.md) bunu təsdiqlədi: 6 tələli tapşırığın hamısında hər iki variant düzgün nəticəyə gəldi. Bu plugin-in verdiyi əlavə dəyər bunlardır:

| | Adi Claude | CAP Analytics |
|---|---|---|
| Yaddaş | Hər söhbət sıfırdan | Metrik tərifləri, data tələləri, üstünlüklər və dərslər `.cap/memory/` qovluğunda qalır (yalnız sizin təsdiqinizlə yazılır) |
| Yoxlama | Eyni agent özünü yoxlayır | Ayrıca `cap-reviewer` agenti əsas rəqəmləri yenidən hesablayır, hesabat bundan sonra qurulur |
| Hesabat qapısı | Yoxdur | Validasiyadan keçməmiş spec ilə Excel/PDF qurmağı hook bloklayır |
| İz | Cavab söhbətdə qalır | `decision_log.md`, mərhələ sənədləri, validasiya və monitorinq planı |
| Dil | Söhbətin dili | Hesabat etiketləri az/en/ru/tr/de daxili, digər dillər tərcümə ilə |
| Sürət | Daha sürətli | 2–7 dəfə yavaş; qısa suallar üçün sürətli rejim |

## Quraşdırma

**Claude Code (plugin, tövsiyə olunur):**

```
/plugin marketplace add Allahveren/data_anaytics_skill
/plugin install cap-analytics@cap-analytics
```

Python paketlərini ayrıca quraşdırmaq lazım deyil. İlk işdə Claude `setup_check.py` ilə nəyin çatışmadığını yoxlayır və sizdən icazə alıb quraşdırır.

**Claude.ai / Claude desktop (yalnız skill):** `skills/cap-data-analytics` qovluğunu zip edin (zip faylının adı qovluğun adı ilə eyni olmalıdır), sonra **Customize → Skills → + Add → Upload skill** ilə yükləyin. Ödənişli plan və kod icrası lazımdır; Python paketləri orada artıq quraşdırılıb. Alt-agentlər və hook burada işləmir, onların işini skill özü ardıcıl görür.

## İstifadə

| Əmr | Nə edir |
|---|---|
| `/cap-analytics:analyze <sual və fayl>` | Tam 7 mərhələli analiz |
| `/cap-analytics:quick <sual>` | Qısa sual, qısa cavab, hesabat yoxdur |
| `/cap-analytics:audit <qovluq və ya fayl>` | Mövcud analizi CAP-a görə yoxlayır |
| `/cap-analytics:report` | Validasiyadan sonra Excel/PDF qurur |
| `/cap-analytics:learn` | Bu işdən dərsləri yaddaşa təklif edir |

Əmrsiz də işləyir: data faylı əlavə edib sual vermək kifayətdir.

**Alt-agentlər:** `cap-framer` (problem və metriklər), `cap-data-engineer` (profil, təmizləmə), `cap-modeler` (kök səbəb, model), `cap-reviewer` (müstəqil yoxlama).

**Yaddaş:** `memory.py show | add | search`. Layihə yaddaşı `.cap/memory/` qovluğunda, şəxsi yaddaş `~/.cap-analytics/memory/` qovluğundadır. Şifrə və ya token kimi görünən mətn yaddaşa yazılmır.

## Nümunə

`skills/cap-data-analytics/examples/retail_q3/` qovluğunda tam nümunə layihə var: "Q3-də gəlir niyə düşüb?" sualı sintetik pərakəndə data üzərində 7 mərhələdən keçirilib. Nəticə: [report.pdf](skills/cap-data-analytics/examples/retail_q3/report.pdf) və [report.xlsx](skills/cap-data-analytics/examples/retail_q3/report.xlsx).

```bash
bash skills/cap-data-analytics/examples/run_example.sh
```

## Struktur

```
.claude-plugin/         plugin.json, marketplace.json
agents/                 4 alt-agent
commands/               5 əmr
hooks/                  hesabat qapısı (validasiya olmadan Excel/PDF yoxdur)
skills/cap-data-analytics/
  ├── SKILL.md          iş axını, rejimlər, qaydalar
  ├── reference/        CAP çərçivəsi, mərhələ təlimatları, yoxlama siyahısı
  ├── templates/        mərhələ sənədləri, yaddaş şablonları, konfiqlər
  ├── scripts/          profil, təmizləmə, EDA, kök səbəb, model, validasiya, Excel/PDF, monitorinq, yaddaş
  └── examples/         nümunə data və tam layihə
evals/                  6 tələli müqayisə tapşırığı və nəticələr
```

## Mənbələr

- [CAP-Pro](https://certifiedanalytics.org/cap-pro) və [domen çəkiləri](https://certifiedanalytics.org/cap-pro-blueprint)
- [INFORMS Analytics Framework](https://certifiedanalytics.org/informs-analytics-framework)
- [CAP Exam Blueprint 2024](https://certifiedanalytics.org/storage/app/media/CAP_Exam_Blueprint_2024_Draft.pdf)
- [Claude Code plugin sənədləri](https://code.claude.com/docs/en/plugins)

Bu plugin INFORMS ilə əlaqəli deyil və rəsmi CAP materialı deyil. O, CAP çərçivəsinə əsaslanan iş prosesidir.
