# ExecutableStandards

> Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

**Works in X, fails in Y.** ExecutableStandards turns openly available engineering codes, statutes and
official manuals into `pint` unit-checked Python, YAML clause cards and deterministic `pytest`/`hypothesis`
tests, then evaluates **the same physical design** against every jurisdiction's rules.

- **Public edition (static):** https://sanh2o.github.io/executable-standards/
- **Findings report:** [`docs/G1_FINDINGS.md`](docs/G1_FINDINGS.md) (generated from the cards and issue records)
- **Sources:** [`SOURCES.md`](SOURCES.md) (official URLs, access results, SHA-256 of each copy read)

## Four buckets

Every divergence gets exactly one bucket. The comparator never assigns one itself: a bucket comes from an
issue record, and a record labels a pair only when its whole works/fails pattern holds for the inputs
evaluated. Anything else shows as `UNCLASSIFIED`.

| Bucket | Code | Rule |
|---|---|---|
| `GOOD` | `physical_context_grounded` | Explained by a cited physical parameter (e.g. grid frequency). |
| `BAD` | `path_dependent_unharmonized` | Same physical regime, different convention: here, a delta smaller than a rounding step. States its `evidence_status`; never a motive. |
| `UGLY` | `deterministic_defect` | A machine-checkable defect inside one text, with a standalone reproducer in `tests/issues/`. |
| `POLICY_CHOICE` | `value_tradeoff_unverifiable` | A different chosen value. The delta is stated and nothing more. |

## Status

Thirteen topics in five disciplines across the Tier-1 jurisdictions US, CA, IN, UK, EU, JP and AU:

- `life_safety_building`: private stair, wheelchair ramp, accessible door, balcony guard, bedroom ceiling
- `civil_water`: lead, arsenic, fluoride, nitrate and PFOS in drinking water
- `mechanical_thermal`: noise at work
- `structural_loads`: truck weight
- `electrical_grid`: low-voltage supply band

78 clause cards (74 read in the primary text; the other 4 are marked unverified and shown for orientation) and
28 findings: 2 GOOD, 5 BAD, 2 UGLY, 19 POLICY_CHOICE. [`docs/ideas.yaml`](docs/ideas.yaml) lists 57 questions
that could come next; none of them has been checked yet. Other countries are
community placeholders in `jurisdictions/placeholders/`, open for pull requests (see `CONTRIBUTING.md`).

## First working version

> **December 2026 · ExecutableStandards.** On 16 December 2026 we encoded clauses from openly published codes of seven Tier-1 jurisdictions as unit-checked rules and evaluated the same three designs against each of them. A private stair with a 178 mm riser and a 254 mm going meets the Australian, Indian, Japanese and UK rules and is 1 mm short of Canada's 255 mm minimum run. A tap-water sample with 44.6 mg/L nitrate meets India's limit of 45 mg/L as nitrate and exceeds the US and Japanese limit of 10 mg/L as nitrogen (44.27 mg/L as nitrate). India's Model Building Bye-Laws 2016 allow 12 risers per flight in one clause and 15 in another. Same day: the pilot tests passed with Python 3.12.3, pint 0.26.2 and hypothesis 6.176.1 (41 tests, 4.3 s on one host).

[Exact version tested](https://github.com/sanh2o/executable-standards/tree/afa07d961b112b34756a8b7558ab7a9ea46c876b) (tag `g1-pilot`). From the
repository root at that revision:

   1. `pip install -r requirements.txt`
   2. `python -m pytest tests/life_safety_building tests/civil_water tests/electrical_grid tests/issues`
   3. `python scripts/findings_report.py --check`

This reproduces the implementation. Reading each cited clause in its official text is the independent check.

## Layout

| Path | Holds |
|---|---|
| `es_core/_units.py` | Shared pint registry; `clause_boundary` rejects bare numbers and wrong dimensions |
| `es_core/schema.py` | Card, issue, source and registry rules, including the four-bucket rules |
| `es_core/comparator.py` | Archetypes, rule sets, verdicts, works-in/fails-in pairs |
| `es_core/cards.py` | Builds one rule set per jurisdiction from the clause cards' `bounds` |
| `es_core/objectivity_guard.py` | Disclaimer everywhere, neutral wording, POLICY_CHOICE without verdicts |
| `es_core/publish_guard.py` | Clean-room, hygiene and quote-length checks; release gate |
| `disciplines/` | One archetype per discipline (`registry.py` lists the named scenarios) |
| `cards/`, `issues/` | Clause cards (one clause, its bounds with units, a pinpoint quote) and findings |
| `config/sources.yaml` → `SOURCES.md` | Source-rights register |
| `explorer/` | The dashboard: comparator, issue ledger (finding → card → source), jurisdictions |
| `scripts/build_static.py` | The static public edition (GitHub Pages) |

## Run

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest
.venv/bin/python -m es_core.objectivity_guard
scripts/esctl.sh start          # interactive comparator on http://127.0.0.1:8785/
```

## What this tool does not say

It does not judge whether any limit is adequate or safe, why a committee chose a value, how well rules are
enforced, or whether a real design complies with the law. Each card and finding lists its verifiable claims
and the boundaries of what can be verified.

## Copyright and licence

Only official texts that are free to read are used, and no source document is committed. The repository holds
clean-room code, own-words summaries, numbers with units, canonical URLs, SHA-256 hashes and pinpoint quotes
of 25 words or fewer. Paywalled standards (ISO, IEC, EN, BS, ASTM, ASME, CSA, AS/NZS, BIS sale titles) are
cited by number and edition only. Code: MIT. Cards, findings and documentation: CC BY 4.0. The official texts
remain their publishers'. See [`LICENSE`](LICENSE).
