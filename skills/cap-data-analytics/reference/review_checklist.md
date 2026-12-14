# Independent review checklist (before delivery)

Run this as a separate pass with fresh eyes: re-derive, do not re-read your own conclusions. In the plugin the `cap-reviewer` agent does this. Severity: **Blocker** (could change the conclusion or a number in the report), **Major** (weakens trust; fix before sharing), **Minor** (polish).

## A. Question and framing
- [ ] The findings answer the question and decision in `01_problem_statement.md`, not a nearby question.
- [ ] Metrics are computed exactly as in `metric_definitions.md` (filters, exclusions, grain).
- [ ] A baseline / comparison is shown for every headline number.

## B. Data
- [ ] Row counts reconcile from source to final table (no join explosions, no silent drops).
- [ ] Periods compared are complete and comparable (same number of days, no partial last month).
- [ ] Duplicates, returns/cancellations, test records and outliers are handled as documented.
- [ ] Known traps from memory (`data_sources.md`, `lessons_learned.md`) were checked.

## C. Method and numbers
- [ ] Recompute 2–3 headline numbers independently from the cleaned data (different code path).
- [ ] Shares add up; totals match the source; percentages use the right denominator.
- [ ] Model work: time-based split for time data, no leakage, beats the baseline, metric fits the problem (PR-AUC for rare events).
- [ ] Differences claimed as real are tested or labelled as descriptive.
- [ ] Simpson's paradox / mix effects considered when comparing groups.

## D. Claims
- [ ] Each finding has evidence and an honest confidence level.
- [ ] Causal language only where the design supports it.
- [ ] Recommendations are actionable by the decision maker.
- [ ] Limitations and assumptions are listed, including every "continue with assumptions" from intake.

## E. Delivery
- [ ] Report language is consistent (no leftover English labels in a non-English report).
- [ ] No personal data in the report or memory.
- [ ] `validate_analysis.py` passes with no blocking issues.

## Output format
Return: verdict (PASS / FIX FIRST), then a table: # · severity · check · what you found · how you verified · fix. Then the lessons worth saving to memory (one line each).
