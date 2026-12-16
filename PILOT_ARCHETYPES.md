# PILOT_ARCHETYPES — proposal for Gate G0 approval

> Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

**Status: approved by the owner at G0 (2026-12-16); G1 results in `docs/G1_FINDINGS.md`.** Corrections found at G1: Texas 16 TAC 25.51 states no numeric LV band (it defers to ANSI C84.1), so the US LV band is a gap; Victoria states 216/253 V as a statistical compliance criterion.

Original proposal follows. Nothing below is a finding. Every number marked
*(unverified)* is a working expectation from general knowledge. G1 confirms it from the primary text in
`config/sources.yaml`, or drops it. No bucket is assigned until G1 has the clause cards and computations.

Selection criteria: open primary text in at least 4 Tier-1 jurisdictions; one physical input that every
jurisdiction can judge as pass or fail; a real chance of producing at least two different buckets; pure
deterministic arithmetic with no LLM calls.

---

## 1. `civil_water` — drinking-water nitrate at the tap

**Archetype `drinking_water_nitrate`:** one tap-water sample with nitrate concentration *c* (and nitrite
*c₂*), entered with its expression basis (`as NO3⁻` or `as N`). Swept over 30–60 mg/L as NO3⁻.

| Jur. | Source | Expected form of the limit *(unverified except UK)* |
|---|---|---|
| US | `US-40CFR141` | 10 mg/L **as N** |
| CA | `CA-HC-GCDWQ` | 45 mg/L as NO3⁻ (= 10 as N) |
| IN | `IN-CPHEEO-WS-2024-A` (IS 10500 values) | 45 mg/L as NO3⁻ |
| UK | `UK-WSWQR-2016` | 50 mg/L as NO3⁻ (seen on legislation.gov.uk, 2026-12-16) |
| EU | `EU-DWD-2020-2184` | 50 mg/L as NO3⁻ |
| JP | `JP-MHLW-WQS-2003` | 10 mg/L as N, nitrate **plus** nitrite combined |
| AU | `AU-NHMRC-ADWG` | 50 mg/L as NO3⁻ |

**Why it is a good pilot:** pint has to carry the "as N" vs "as NO3⁻" basis. 10 mg/L as N is 44.27 mg/L as
NO3⁻ (molar masses 14.007 and 62.004). A sample at 47 mg/L as NO3⁻ would pass in UK, EU and AU and fail in US,
CA, IN and JP. G1 tests which bucket that gap belongs in: BAD if the primary commentary shows a shared health
basis and rounding convention, or POLICY_CHOICE if it shows a stated difference in margin. The combined
nitrate-plus-nitrite rule in Japan, and any additive ratio rule elsewhere, are worth checking for UGLY
(unit-basis ambiguity) candidates.

## 2. `electrical_grid` — steady-state LV supply voltage at the consumer's terminals

**Archetype `lv_supply_voltage_band`:** a measured steady-state voltage *V* on a single-phase domestic
service, entered as volts plus the service's nominal voltage. Compared both in volts on a 230 V service and as
per-unit deviation from nominal. Per-unit is the identical physical input across 100, 120 and 230 V systems.

| Jur. | Source | Expected band *(unverified)* |
|---|---|---|
| US | `US-TX-16TAC-25-51` (Texas, standing in for the US) | ±5 % of nominal |
| CA | `CA-HQ-VOLTAGE` (Hydro-Québec, standing in for Canada) | 110–125 V normal on 120 V (from CSA C235) |
| IN | `IN-CEA-SAFETY-2023` | ±6 % at LV |
| UK | `UK-ESQCR-2002` | 230 V +10 % / −6 %; 50 Hz ±1 % |
| JP | `JP-EBA-ORD-1995` | 101 ± 6 V on 100 V; 202 ± 20 V on 200 V |
| AU | `AU-VIC-EDCOP-V3` (Victoria, standing in for Australia) | 230 V +10 % / −6 % |
| EU | `EU-RFG-2016-631` (frequency only) | LV band is in EN 50160 (paywalled), so this is a **documented gap** |

**Why:** 245 V on a 230 V service would pass in UK and AU and fail at India's +6 % (243.8 V). The asymmetric
+10/−6 band is a known product of harmonising 240 V and 220 V systems, so it is a BAD
(`documented_historical`) candidate. The 50/60 Hz split is the physical-context parameter for later GOOD
candidates, such as frequency ride-through.

## 3. `life_safety_building` — residential private stair (178 mm riser / 254 mm going)

**Archetype `residential_private_stair`:** rise *R* = 178 mm, going *G* = 254 mm (7 in / 10 in). Derived:
2R+G and pitch = atan(R/G). Swept over R 150–230 mm and G 150–300 mm.

| Jur. | Source | Expected limits *(unverified)* |
|---|---|---|
| US | `US-ICC-IRC-2021` (numbers only, free-to-read) | R ≤ 7¾ in (196.85 mm), G ≥ 10 in (254 mm) |
| CA | `CA-NRC-NBC-2020` | R 125–200 mm, run ≥ 255 mm (private) |
| IN | `IN-MBBL-2016` | to be read at G1 |
| UK | `UK-ADK-2013` | R ≤ 220, G ≥ 220, 550 ≤ 2R+G ≤ 700, pitch ≤ 42° |
| JP | `JP-BSL-ORDER-1950` | dwelling stairs R ≤ 230 mm, tread ≥ 150 mm |
| AU | `AU-ABCB-NCC-2022` | R 115–190, G 240–355, 550 ≤ 2R+G ≤ 700 |
| EU | — | member-state matter; **gap** (could add Ireland TGD K as an EU sample) |

**Why:** the US "7/10" stair would sit at G = 254 mm against a possible 255 mm Canadian minimum. That would be a
1 mm metric-conversion boundary, a BAD candidate unless the primary text gives a physical reason. Japan's
limits are much steeper, and G1 has to decide between POLICY_CHOICE and BAD for them strictly from
documented reasons. The 2R+G rule and the pitch rule must agree at the extremes; a disagreement would be an
UGLY (`impossible_bounds`) candidate with a hypothesis reproducer.

---

## Alternatives, if you prefer

- `civil_water`: fluoride limit (in some texts the physical context is water intake, which depends on climate)
  or the stormwater design return period (almost entirely POLICY_CHOICE).
- `electrical_grid`: grid frequency operating band (CERC IEGC 2023, ESQCR, RfG; all open). The 30 mA RCD trip
  rule was not chosen because most of its primary texts are paywalled.
- `life_safety_building`: maximum wheelchair-ramp gradient (ADA 2010 is public domain; ADK/ADM, NCC and
  Harmonised Guidelines are open). This is a strong second archetype for G4.
