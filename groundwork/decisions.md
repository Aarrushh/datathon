# Decisions

Every decision here was made by the user. "Your reason" is in the user's own words.

| ID | Date | Phase | Decision | Your reason | Rejected |
|---|---|---|---|---|---|
| D-001 | 2026-11-16 | P0 | Git tracks everything in the project except `pipeline/.venv/` | "leave nothing, other than the python packages that can be reinstalled" | Leaving out `pipeline/data_raw/`, `pipeline/handoff/` or the 12 MB root HTML file |
