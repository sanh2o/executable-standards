# ExecutableStandards

> Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

ExecutableStandards turns openly available engineering standards, statutory codes and official manuals into
`pint` unit-checked Python specifications, YAML clause cards and deterministic `pytest`/`hypothesis` tests. It
then evaluates **the same physical design archetype** across jurisdictions: *works in X, fails in Y*.

Every divergence goes into exactly one of four buckets:

| Bucket | Code | Rule |
|---|---|---|
| `GOOD` | `physical_context_grounded` | Explained by a cited physical, climatic, grid or hazard parameter. |
| `BAD` | `path_dependent_unharmonized` | Same physical regime, different convention. Must set `evidence_status`. |
| `UGLY` | `deterministic_defect` | Machine-checkable defect inside one text. Ships with `tests/issues/test_es_issue_NNNN.py`. |
| `POLICY_CHOICE` | `value_tradeoff_unverifiable` | Risk-tolerance or return-period choice. The delta is stated and nothing more. |

The comparator never assigns a bucket itself. Buckets come only from reviewed issue records. An unreviewed
divergence shows as `UNCLASSIFIED`.

## Status

Gate G0: scaffold, guards and source-rights audit. There are no clause cards or findings yet. Tier-1
jurisdictions: US, CA, IN, UK, EU, JP, AU. Other countries are community placeholders in
`jurisdictions/placeholders/`, open for pull requests (see `CONTRIBUTING.md`).

## Layout

| Path | Holds |
|---|---|
| `es_core/_units.py` | Shared pint registry; `clause_boundary` rejects bare numbers and wrong dimensions |
| `es_core/schema.py` | Card, issue, source and registry rules, including the four-bucket rules |
| `es_core/comparator.py` | Archetypes, rule sets, verdicts, works-in/fails-in pairs |
| `es_core/objectivity_guard.py` | Disclaimer everywhere, neutral wording, POLICY_CHOICE without verdicts |
| `es_core/publish_guard.py` | Clean-room, hygiene and quote-length checks; blocks release until Gate G3 approval |
| `config/sources.yaml` → `SOURCES.md` | Source-rights register (URL, licence, access, SHA-256, exclusions) |
| `jurisdictions/registry.yaml` | Tier-1 active jurisdictions and community placeholders |
| `cards/`, `issues/`, `archetypes/`, `disciplines/` | Filled from Gate G1 on |

## Run

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest
.venv/bin/python -m es_core.objectivity_guard
.venv/bin/python -m es_core.publish_guard --ci
```

## Copyright

Only official texts that are free to read are used. Source documents are never committed: the repository
holds clean-room code, own-words summaries, numbers with units, canonical URLs, SHA-256 hashes and pinpoint
quotes of 25 words or fewer. Paywalled standards (ISO, IEC, EN, BS, ASTM, ASME, CSA, AS/NZS, BIS sale titles)
are cited by number and edition only. See `SOURCES.md`.
