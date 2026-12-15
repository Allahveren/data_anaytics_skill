# Domain packs

A domain pack adds what an experienced analyst of that industry knows: the KPI dictionary, the usual questions and methods, the data traps (with automatic checks in `scripts/domain_checks.py`), and report and monitoring defaults.

| Pack | File | Checks |
|---|---|---|
| Retail and e-commerce | `retail.md` | `domain_checks.py --domain retail` |

Planned: banking and finance, telecom and subscriptions, HR. A new pack needs: `reference/domains/<name>.md` in the same four sections, `templates/domains/<name>/` (metric definitions, monitor config), a `<name>` function in `domain_checks.py`, and an eval case with that domain's typical trap.
