# CAP Data Analytics Skill

Claude üçün data analitika skill-i. Hər analitika işini **CAP (Certified Analytics Professional, INFORMS)** sertifikatının əsasında duran 7 domenli çərçivə ilə aparır və nəticəni **Excel və ya PDF** təqdimatı kimi verir.

*A Claude skill that runs analytics work end to end along the INFORMS CAP framework and delivers an Excel or PDF report.*

## Nə edir

| Mərhələ | CAP domeni | Çıxış |
|---|---|---|
| 1. Biznes problemi | I (17%) | `01_problem_statement.md` |
| 2. Analitik çərçivə | II (15%) | `02_analytics_framing.md`, `metric_definitions.md` |
| 3. Data | III (19%) | data profili, təmizləmə jurnalı, EDA, `03_data_report.md` |
| 4. Metodologiya | IV (15%) | `04_methodology.md` |
| 5. Analiz / model | V (15%) | kök səbəb analizi və ya model, `05_model_report.md` |
| 6. Deployment | VI (10%) | validasiya, **report.xlsx / report.pdf** |
| 7. Həyat dövrü | VII (9%) | monitorinq planı, `monitor.py` |

Faizlər CAP-Pro imtahanındakı çəkilərdir. Hər mərhələnin sonunda Claude nəticəni göstərir və sizin təsdiqinizi alır. Bütün qərarlar `decision_log.md`-də CAP tapşırıq nömrəsi ilə qeyd olunur.

**Rejimlər:** *Tam* (7 mərhələ), *Sürətli* (kiçik suallar üçün), *Audit* (mövcud analizi CAP-a görə yoxlamaq).

Skill aləti diktə etmir: Excel, SQL, Python və ya BI ilə işləyən istifadəçiyə uyğunlaşır. Data istifadəçinin öz kompüterində qalır.

## Quraşdırma

**Claude Code:** `cap-data-analytics` qovluğunu `~/.claude/skills/` (şəxsi) və ya layihənin `.claude/skills/` qovluğuna kopyalayın.

```bash
git clone https://github.com/Allahveren/data_anaytics_skill.git
cp -r data_anaytics_skill/cap-data-analytics ~/.claude/skills/
pip install -r ~/.claude/skills/cap-data-analytics/requirements.txt
```

**Claude.ai / Claude desktop:** `cap-data-analytics` qovluğunu zip edin (zip faylının adı qovluğun adı ilə eyni olmalıdır), sonra **Customize → Skills → + Add → Upload skill** ilə yükləyin. Ödənişli plan və kod icrası lazımdır.

## Nümunə

`cap-data-analytics/examples/retail_q3/` qovluğunda tam nümunə layihə var: "Q3-də gəlir niyə düşüb?" sualı sintetik pərakəndə data üzərində 7 mərhələdən keçirilib. Nəticə: [report.pdf](cap-data-analytics/examples/retail_q3/report.pdf) və [report.xlsx](cap-data-analytics/examples/retail_q3/report.xlsx).

```bash
bash cap-data-analytics/examples/run_example.sh
```

## Struktur

```
cap-data-analytics/
├── SKILL.md            iş axını, rejimlər, qaydalar
├── reference/          CAP çərçivəsi və hər mərhələ üçün təlimat
├── templates/          mərhələ sənədləri, report_spec.json, konfiqlər
├── scripts/            profil, təmizləmə, EDA, kök səbəb, model, validasiya, Excel/PDF, monitorinq
└── examples/           nümunə data və tam layihə
```

## Mənbələr

- [CAP-Pro](https://certifiedanalytics.org/cap-pro) və [domen çəkiləri](https://certifiedanalytics.org/cap-pro-blueprint)
- [INFORMS Analytics Framework](https://certifiedanalytics.org/informs-analytics-framework)
- [CAP Exam Blueprint 2024](https://certifiedanalytics.org/storage/app/media/CAP_Exam_Blueprint_2024_Draft.pdf)

Bu skill INFORMS ilə əlaqəli deyil və rəsmi CAP materialı deyil. O, CAP çərçivəsinə əsaslanan iş prosesidir.
