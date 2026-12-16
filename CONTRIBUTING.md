# Contributing

> Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

## Adding a jurisdiction (community placeholders)

1. Pick a stub in `jurisdictions/placeholders/` (SG, NZ, BR, ZA, NO, KR, MX, AE, ...). Write the code in
   quotes in YAML, because an unquoted `NO` is read as `false`.
2. List only **official, free-to-read** primary sources: canonical URL, issuer, edition/date, licence or
   access terms, clause number.
3. Add each source to `config/sources.yaml`, then run `python scripts/render_sources.py`.
4. Open a pull request. CI runs `pytest`, the objectivity guard and the publish guard.

## Adding a clause card or finding

- Every value that crosses a clause boundary is a `pint.Quantity`. Bare floats fail the tests.
- Cards need `verifiable_claims` and `non_verifiable_boundaries`, the exact disclaimer, and a pinpoint quote
  of 25 words or fewer.
- Findings use exactly one bucket. A `GOOD` finding cites the physical parameter. A `BAD` finding sets
  `evidence_status`. An `UGLY` finding ships a standalone reproducer at `tests/issues/test_es_issue_NNNN.py`.
  A `POLICY_CHOICE` finding states the delta and stops.

<!-- OBJECTIVITY-RULES:START -->
## Wording rules (enforced by `es_core/objectivity_guard.py`)

Describe numbers, units and citations. Do not write about motive ("the committee intended", "deliberately",
"lobbying"), blame ("negligent", "careless", "sloppy") or adequacy ("too high", "too low", "unsafe standard").
POLICY_CHOICE records also avoid "better", "worse", "should", "excessive", "inadequate" and "arbitrary".
<!-- OBJECTIVITY-RULES:END -->

## Never

- Never commit or attach source PDFs or extracted text (`sources/` is gitignored, and the publish guard
  blocks `.pdf`/`.docx`).
- Never paste paywalled standard text, even short tables.
- Never change a formula or constant to make a worked example pass. Record the difference as an issue instead.
