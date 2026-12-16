# DECISIONS — ExecutableStandards

> Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

| Date | Decision | Status |
|---|---|---|
| 2026-12-16 | `config/sources.yaml` is the source-rights register; `SOURCES.md` is generated from it (CI checks it is fresh). | made (agent) |
| 2026-12-16 | Comparator never assigns buckets; only reviewed `issues/ES-ISSUE-NNNN.yaml` do; else `UNCLASSIFIED`. | made (agent) |
| 2026-12-16 | Bound comparisons use a 1e-9 relative tolerance so unit conversion cannot flip an exact boundary (7¾ in = 196.85 mm). | made (agent) |
| 2026-12-16 | Missing parameter → rule set fails closed and lists what is missing. | made (agent) |
| 2026-12-16 | Country codes are quoted in YAML (`NO` would parse as `false`); the registry validator rejects non-strings. | made (agent) |
| 2026-12-16 | Subnational stand-ins where no national open text exists: Texas (US LV band), Hydro-Québec (CA LV band), Victoria (AU LV band). | **proposed — owner** |
| 2026-12-16 | EU gaps: LV consumer band (EN 50160 paywalled) and stair geometry (member-state matter). Leave as gaps, or add one member state (e.g. Ireland TGD K)? | **open — owner** |
| 2026-12-16 | IS 10500:2012 private copy (Public.Resource.Org posting, BIS copyright) kept only for its hash; numeric limits from CPHEEO 2024 instead. Keep or delete? | **open — owner** |
| 2026-12-16 | Licences for G3: MIT (code) and CC BY 4.0 (cards, notes), the same as proposed for exc-india. | **proposed — owner** |
| 2026-12-16 | Dashboard port 8785 (free and unclaimed on 2026-12-16), route `/exec-standards/`. | reserved |
