# Stage 6: Deployment (Domain VI)

## 6.1 Business validation checklist (run before any delivery)
Run `scripts/validate_analysis.py <project_dir>` and answer:
- [ ] Does the result answer the question in 01_problem_statement.md?
- [ ] Are metric definitions the agreed ones (metric_definitions.md)?
- [ ] Every number in the report traces to a script/query output.
- [ ] Totals reconcile with the source (row counts, sums).
- [ ] Comparison vs baseline is shown.
- [ ] Time periods and filters are stated.
- [ ] Limitations, assumptions and confidence are stated.
- [ ] Correlation vs causation is handled honestly.
- [ ] Possible bias / fairness and privacy issues are checked.
- [ ] Recommendations are actionable and within the decision maker's control.
- [ ] A domain sanity check: do the numbers look plausible to someone who knows the business?

## 6.2 Validation report
`06_validation_report.md`: what was validated, how, results, open issues.

## Deliverables: Excel or PDF (no Word)
Ask the person which they want. Fill `report_spec.json` (see templates/report_spec.json).
- **Excel** (`build_excel_report.py`): sheets Summary, KPIs, one sheet per table with native editable charts, Data quality, Assumptions & limitations, Monitoring, optional Data. Good for analysts and for numbers people will reuse.
- **PDF** (`build_pdf_report.py`): title page info, 1-page executive summary (findings in What / Why / What to do), KPI table, charts, method & limitations, appendix. Good for executives and sharing.
Executive summary rules: lead with the answer, max 5 findings, numbers with comparisons, one recommendation per finding, no jargon.

## 6.3 Agreement
Ask the sponsor to confirm before sharing widely or putting into production. Log [6.3].

## 6.4-6.6 Production (when the solution is recurring)
Requirements: model (inputs, refresh frequency, retraining), usability (who uses it, how), system (where it runs, data flows, access), business (SLAs, owners). Test plan: run on new data, compare with manual results, verify data flow end to end. Hand over code, config, docs.
