# DECISIONS — ExecutableStandards

> Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

| Date | Decision | Status |
|---|---|---|
| 2026-12-16 | `config/sources.yaml` is the source-rights register; `SOURCES.md` is generated from it (CI checks it is fresh). | made (agent) |
| 2026-12-16 | Comparator never assigns buckets; only reviewed `issues/ES-ISSUE-NNNN.yaml` do; else `UNCLASSIFIED`. | made (agent) |
| 2026-12-16 | Bound comparisons use a 1e-9 relative tolerance so unit conversion cannot flip an exact boundary (7¾ in = 196.85 mm). | made (agent) |
| 2026-12-16 | Missing parameter → rule set fails closed and lists what is missing. | made (agent) |
| 2026-12-16 | Country codes are quoted in YAML (`NO` would parse as `false`); the registry validator rejects non-strings. | made (agent) |
| 2026-12-16 | Subnational stand-ins where no national open text exists: Texas (US LV band), Hydro-Québec (CA LV band), Victoria (AU LV band). | approved by owner in chat (G0) |
| 2026-12-16 | EU gaps: LV consumer band (EN 50160 paywalled) and stair geometry (member-state matter). Leave as gaps, or add one member state (e.g. Ireland TGD K)? | **open — owner** |
| 2026-12-16 | IS 10500:2012 private copy (Public.Resource.Org posting, BIS copyright) kept only for its hash; numeric limits from CPHEEO 2024 instead. Keep or delete? | **open — owner** |
| 2026-12-16 | Licences for G3: MIT (code) and CC BY 4.0 (cards, notes), the same as proposed for exc-india. | **proposed — owner** |
| 2026-12-16 | Dashboard port 8785 (free and unclaimed on 2026-12-16), route `/exec-standards/`. | reserved |
| 2026-12-16 | **Bucket rule, BAD vs POLICY_CHOICE:** BAD only when the delta is smaller than half of a plausible rounding/conversion step of the other jurisdiction's value (e.g. 254.0 vs 255 mm, 216.2 vs 216 V, 44.27 vs 45 mg/L); values that differ by more, with no stated reason, are POLICY_CHOICE. GOOD only with a cited physical parameter. | confirmed by owner at G1 (2026-12-16) |
| 2026-12-16 | **Issue states:** `agent_verified` = every cited card read in the primary text by the agent and the computation reproduced by tests (no second-model re-derivation yet); `candidate` = at least one input unread or the bucket rests on an inference. | made (agent) |
| 2026-12-16 | Issue number ranges per discipline: life_safety_building 0001–0009, civil_water 0010–0019, electrical_grid 0020–0029 (avoids merge collisions between branches; extend by tens). | made (agent) |
| 2026-12-16 | Stair archetype compares tread, "tread width without nosing", run and going at zero nosing projection. | made (agent) |
| 2026-12-16 | LV archetype compares bands at the same per-unit deviation from each jurisdiction's own nominal voltage (100, 120, 230 V). | made (agent) |
| 2026-12-16 | Nitrate archetype converts as-N / as-NO3 stoichiometrically (N 14.007, O 15.999); constants of the UK ratio formula are cross-checked against the card by a test. | made (agent) |
| 2026-12-16 | US LV band is a documented gap: 16 TAC 25.51 defers to ANSI C84.1 (paywalled). Only the US 60 Hz standard frequency is verified. | finding of fact |
| 2026-12-16 | Japan's EBA ordinance art. 38(2) sets frequency "equal to the standard frequency" with no numeric tolerance; not encoded and not a finding. Raised for the owner as an open question. | open — owner |
| 2026-12-16 | **Gate flags stay owner-only:** `approved: true` in `config/gate_approvals.yaml` is set only by the owner. Owner chat replies are recorded as `chat_approval` notes (which gate nothing); the G0/G1 flags an agent had set were reverted. | made (agent), per project CLAUDE.md |
| 2026-12-16 | **Issue-record matching in the comparator:** a record labels a (works, fails) pair only if its whole works/fails pattern holds for the inputs evaluated; otherwise the pair is UNCLASSIFIED. Replaces pair-only matching, which mislabelled four rows in the G1 verdict tables (records unchanged). | accepted by owner with G2 (2026-12-16) |
| 2026-12-16 | (replaced 2026-12-22, see below) **Dashboard is script-free:** server-rendered HTML and SVG, GET only, CSP `default-src 'none'`, loopback bind refused otherwise. D3 charts from DESIGN_PREFERENCES deferred; the tolerance-horizon band chart is drawn server-side. | made (agent) |
| 2026-12-16 | **G3 release terms (owner said yes in chat):** code MIT; cards, findings and docs CC BY 4.0 (official texts excluded); public repo `sanh2o/executable-standards`. | approved by owner in chat |
| 2026-12-16 | Public repo = this repository with its history (`main`, `eng/*`, tags `g0-scaffold`…`g2-dashboard`); every revision scanned for private data first. GitHub Pages builds the static edition in an Action from source; no generated HTML is committed. | made (agent) |
| 2026-12-16 | The private IS 10500:2012 copy is kept (gitignored, never published); the owner did not ask for deletion. | made (agent) |
| 2026-12-16 | **Gate approval in chat counts** (owner instruction, replacing the owner-only-flag rule above): the agent sets a gate's `approved: true` after the owner's explicit yes to a question naming that gate, with `method: chat` and the question and reply verbatim as `evidence`; P1 checks the record. Rule text: PROJECT_SPEC.md "Gate approvals". G0–G3 recorded this way. | approved by owner |
| 2026-12-22 | **Gate G4 approved in chat;** evidence in `config/gate_approvals.yaml`. Pushing to GitHub or the public site is not covered and needs its own yes. | approved by owner |
| 2026-12-22 | **One self-hosted script** (`explorer/static/live.js`) replaces the script-free rule, because the owner asked for a more visual, intuitive dashboard. It holds no limits: bounds arrive from the clause cards in a `data-spec` attribute. CSP adds only `script-src 'self'` and `font-src 'self'`; no inline script or style. Pages still read correctly without it. `tests/dashboard/test_live_parity.py` runs it against the Python engine. | made (agent) |
| 2026-12-22 | Plain labels on screen for the four buckets: GOOD "Local conditions", BAD "Rounding gap", UGLY "Mistake in the text", POLICY_CHOICE "Judgement call". Codes and rules are unchanged. | made (agent) |
| 2026-12-22 | Issue ranges: mechanical_thermal 0030–0039, structural_loads 0040–0049, life_safety_building also 0050–0059. | made (agent) |
| 2026-12-22 | Stand-ins where no national open text was readable: Queensland regulation for Australian workplace noise; US manufactured-home standard (24 CFR 3280) for ceiling height. Both are named on the card. | made (agent) |
| 2026-12-22 | Truck archetype: two-axle tractor with a tri-axle semi-trailer. Where a text limits axles and not this truck's gross weight, the card carries the sum of its axle limits and shows the terms. | made (agent) |
| 2026-12-22 | Noise is compared without hearing protection. The EU and UK limit values allow for protectors; the cards say so. | made (agent) |
