---
description: Validate a finished analysis and build its Excel and/or PDF report
argument-hint: "[project folder] [excel|pdf|both]"
---

Use the cap-data-analytics skill, Stage 6, for: $ARGUMENTS

1. Run the cap-reviewer agent on the project and fix blockers.
2. Run validate_analysis.py until there are no blocking issues.
3. Ask Excel, PDF or both if not given (no Word), fill report_spec.json in the report language, and build the report(s).
