# PROJECT_SPEC — ExecutableStandards

> Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Condensed from the owner's brief of 2026-12-16. Governing protocols: `~/projects/Meta/HANDSHAKE.md`,
`LLM_DELEGATION.md`, `DESIGN_PREFERENCES.md`, `PUBLISHING_HANDSHAKE.md`, `scripts/github_check.py`. Reference
architecture: `exc-india` and `HydroAuditSeries`, both **read-only**.

## Mission

An executable engineering standards and cross-jurisdiction divergence observatory. Open official texts become
pint-checked Python, YAML clause cards and deterministic tests. Identical physical archetypes are evaluated
across the Tier-1 jurisdictions: US, CA, IN, UK, EU, JP, AU. Other countries stay community placeholders.

Disciplines: `civil_water`, `electrical_grid` and `life_safety_building` were the pilots. `mechanical_thermal`
and `structural_loads` opened at G4 (2026-12-22).

## Buckets (exactly one per divergence)

`GOOD` (physical_context_grounded, cite the parameter) · `BAD` (path_dependent_unharmonized, `evidence_status`
required, no speculation about motive) · `UGLY` (deterministic_defect, standalone pytest reproducer) ·
`POLICY_CHOICE` (value_tradeoff_unverifiable, neutral delta only, never BAD or UGLY).

## What can and cannot be verified

Verifiable: dimensional consistency, monotonic and boundary invariants, worked-example reproduction,
formula-versus-table agreement, cross-jurisdiction pass/fail on identical inputs, and explicit textual
contradiction. Not verifiable, so never stated as a conclusion: adequacy of a safety factor, committee intent,
field construction quality, legal compliance of a real structure, and undocumented regional practice.

## Git model (`main/` repository)

`main` holds the core engine. Discipline branches are `eng/civil-water`, `eng/electrical-grid` and
`eng/life-safety-building`, later `eng/mechanical-thermal` and `eng/structural-loads`. A discipline branch
merges with `--no-ff` only when the full `pytest`, `hypothesis` and guard suite passes. Edition branches are
`edition/<YYYY-Qn>`.

## Gates (stop at each one for the owner)

- **G0:** scaffold, guards, source-rights audit, branches, registration. Pilot archetypes and sources need approval.
- **G1:** one archetype per pilot discipline on its branch, in at least 4 Tier-1 jurisdictions each; tests;
  verified buckets; merge; first findings shown for human verification.
- **G2:** owner-only dashboard at `127.0.0.1:8785` → `:8770/exec-standards/` (FrontDoor `PERSONAL_SITES` +
  `RESTRICTED` card; zero public exposure). Four views: progress/branches, comparator, issue ledger (L0–L3),
  jurisdictions/placeholders.
- **G3** (explicit approval only): publish_guard + github_check, static Pages edition built by an Action from
  source, staged repo, schedule entry, topics.
- **G4:** mechanical_thermal, structural_loads, edition-drift branches.

## Gate approvals (chat counts)

The owner can approve a gate in the chat; editing `config/gate_approvals.yaml` by hand also works.

1. At each gate the agent stops and asks **one question that names the gate and what approval unlocks**. For
   a public release (G3) the question names the repository or site and what will become public.
2. An explicit yes to that question approves that gate. The agent then sets, for that gate only:
   `approved: true`, `method: chat`, `approved_by: "owner (chat)"`, `approved_on: <date>`, and
   `evidence: [{question: <the question, verbatim>, reply: <the owner's reply, verbatim>}]`.
3. **Not an approval:** silence; a yes to a different question; approval of an earlier gate; a reply that is
   ambiguous or conditional on something not yet done. When unsure, the agent asks again rather than
   recording.
4. One yes approves one gate. Later gates still stop and ask.
5. The publish guard (P1) accepts a G3 approval only with an approver and a date, and for `method: chat` only
   with recorded evidence whose question names G3.

## LLM use

Deterministic checks first. Any LLM call goes through OpenRouter with `deepseek/deepseek-v4.1-flash`,
SHA-256 caching, offline by default, and `data_collection: deny`. Run a 20–50 item pilot before any bulk run.
Caps are $2/month while scouting and $10/month when active, enforced against `logs/spend.csv`. G0 made no LLM
calls.
