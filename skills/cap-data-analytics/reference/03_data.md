# Stage 3: Data (Domain III)

## 3.1-3.2 Needs and sources
Table: data needed -> why (which hypothesis) -> source -> available? -> grain -> period -> owner -> priority. Note gaps and proxies.

## 3.3 Data management plan (short)
Where raw and cleaned data live (project folder), who can access it, personal data handling (see ethics.md), versioning (never overwrite raw files; write cleaned copies), retention.

## 3.4 Acquire
- Files: read with pandas (CSV, Excel with `sheet_name`, Parquet). Note encoding, delimiter, header rows, merged cells in Excel.
- SQL: write explicit queries with filters and date ranges; save the SQL in the project folder. Profile in SQL when the table is large:
  ```sql
  SELECT COUNT(*), COUNT(DISTINCT id), SUM(CASE WHEN col IS NULL THEN 1 ELSE 0 END) AS nulls,
         MIN(col), MAX(col) FROM table;
  ```
- Record row counts at every step (acquired -> after filters -> after joins) to catch join explosions.

## 3.5 Clean, harmonize, transform
Run `scripts/profile_data.py` first, then propose steps. Common checks:
- Types: numbers stored as text, dates as text, decimal comma vs point.
- Missing values: count per column; is missingness random or meaningful? Impute only with a reason; log it.
- Duplicates: exact and key-based.
- Invalid values: negative quantities, future dates, impossible ages, placeholder values (0, -1, 999, "N/A", "-").
- Category variants: "Baku", "Bakı", "BAKU ".
- Outliers: IQR or z-score flags; investigate before removing; never drop silently.
- Units and currencies; time zones.
- Joins: check key uniqueness before merging; compare row counts.
Ask before destructive steps. Apply with `scripts/clean_data.py --config cleaning.json` so every change is logged.

## 3.6 Quality and relationships
Quality dimensions: completeness, validity, uniqueness, consistency, timeliness, accuracy. Give each a status.
Relationships: correlation table, cross-tabs, trends over time, segment comparisons (`scripts/eda.py`).

## 3.7 Document
`03_data_report.md`: sources, row counts, quality table, cleaning log summary, key EDA observations, limitations. `data_dictionary.csv` from the profiler.

## 3.8 Re-check the framing
Does the data support the question? Did EDA reveal something that changes the problem (e.g. the "drop" is a data gap)? If so, update Stage 1/2 documents and tell the person before continuing.
