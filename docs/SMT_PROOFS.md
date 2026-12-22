# Formal Z3 SMT Cross-Jurisdiction Proofs

> Research, education, and cross-code comparison tool. Not for engineering design.

_Generated 2026-12-22T17:40:52Z using **Z3 5.5.0** in 1.472s._

## `residential_private_stair`

- **All jurisdictions (AU, CA, IN, JP, UK, US):** **SAT**
- **Verified-only (AU, CA, IN, JP, UK):** **SAT**
- **Global feasible box:** `riser` ∈ [150.0, 190.0] mm, `going` ∈ [255.0, 300.0] mm, `risers_per_flight` ∈ [1.0, 12.0] dimensionless
- **Pairwise matrix:** `25/30` SAT divergence witnesses (`25/25` cross-verified by `es_core.comparator`), `5` strict-subset proofs.
- **Strict subsets (A ⊆ B proven):** `AU ⊆ JP`, `CA ⊆ JP`, `IN ⊆ JP`, `UK ⊆ JP`, `US ⊆ JP`

| Works in | Fails in | Proven witness |
|---|---|---|
| `AU` | `CA` | `riser=148.01, going=253.99, risers_per_flight=1.0` |
| `AU` | `IN` | `riser=150.51, going=248.99, risers_per_flight=1.0` |
| `AU` | `UK` | `riser=115.01, going=319.99, risers_per_flight=1.0` |
| `AU` | `US` | `riser=148.51, going=252.99, risers_per_flight=1.0` |
| `CA` | `AU` | `riser=199.99, going=301.03, risers_per_flight=1.0` |
| `CA` | `IN` | `riser=125.01, going=255.01, risers_per_flight=13.0` |

## `drinking_water_nitrate`

- **All jurisdictions (AU, CA, EU, IN, JP, UK, US):** **SAT**
- **Verified-only (CA, EU, IN, JP, UK, US):** **SAT**
- **Global feasible box:** `nitrate` ∈ [0.0, 44.2664] mg/L, `nitrite` ∈ [0.0, 0.1314] mg/L
- **Pairwise matrix:** `27/42` SAT divergence witnesses (`27/27` cross-verified by `es_core.comparator`), `15` strict-subset proofs.
- **Strict subsets (A ⊆ B proven):** `CA ⊆ AU`, `CA ⊆ IN`, `EU ⊆ AU`, `EU ⊆ UK`, `IN ⊆ AU`, `JP ⊆ AU`, `JP ⊆ CA`, `JP ⊆ EU`, `JP ⊆ IN`, `JP ⊆ UK`, `JP ⊆ US`, `UK ⊆ AU`, `UK ⊆ EU`, `US ⊆ AU`, `US ⊆ IN`

| Works in | Fails in | Proven witness |
|---|---|---|
| `AU` | `CA` | `nitrate=46.01, nitrite=4.01` |
| `AU` | `EU` | `nitrate=0.0, nitrite=1.51` |
| `AU` | `IN` | `nitrate=46.01, nitrite=0.0` |
| `AU` | `JP` | `nitrate=0.0, nitrite=1.164221` |
| `AU` | `UK` | `nitrate=0.0, nitrite=1.51` |
| `AU` | `US` | `nitrate=0.0, nitrite=4.317274` |

## `lv_supply_voltage`

- **All jurisdictions (AU, CA, IN, JP, UK, US):** **UNSAT** — UNSAT core: `['AU', 'US']`
- **Verified-only (AU, JP, UK, US):** **UNSAT** — UNSAT core: `['AU', 'US']`
- **Pairwise matrix:** `29/30` SAT divergence witnesses (`29/29` cross-verified by `es_core.comparator`), `1` strict-subset proofs.
- **Strict subsets (A ⊆ B proven):** `UK ⊆ AU`

| Works in | Fails in | Proven witness |
|---|---|---|
| `AU` | `CA` | `voltage_pu=1.099957, system_frequency=50.0` |
| `AU` | `IN` | `voltage_pu=1.099957, system_frequency=50.0` |
| `AU` | `JP` | `voltage_pu=1.099957, system_frequency=50.0` |
| `AU` | `UK` | `voltage_pu=0.939131, system_frequency=50.0` |
| `AU` | `US` | `voltage_pu=0.939174, system_frequency=50.0` |
| `CA` | `AU` | `voltage_pu=0.91675, system_frequency=50.032337` |

## `drinking_water_lead`

- **All jurisdictions (CA, EU, IN, JP, UK):** **SAT**
- **Verified-only (CA, EU, IN, JP, UK):** **SAT**
- **Global feasible box:** `lead` ∈ [0.0, 5.0] µg/L
- **Pairwise matrix:** `4/20` SAT divergence witnesses (`4/4` cross-verified by `es_core.comparator`), `16` strict-subset proofs.
- **Strict subsets (A ⊆ B proven):** `CA ⊆ EU`, `CA ⊆ IN`, `CA ⊆ JP`, `CA ⊆ UK`, `EU ⊆ IN`, `EU ⊆ JP`, `EU ⊆ UK`, `IN ⊆ EU`, `IN ⊆ JP`, `IN ⊆ UK`, `JP ⊆ EU`, `JP ⊆ IN`, `JP ⊆ UK`, `UK ⊆ EU`, `UK ⊆ IN`, `UK ⊆ JP`

| Works in | Fails in | Proven witness |
|---|---|---|
| `EU` | `CA` | `lead=6.01` |
| `IN` | `CA` | `lead=6.01` |
| `JP` | `CA` | `lead=6.01` |
| `UK` | `CA` | `lead=6.01` |

## `drinking_water_fluoride`

- **All jurisdictions (CA, EU, IN, JP, UK, US):** **SAT**
- **Verified-only (CA, EU, IN, JP, UK, US):** **SAT**
- **Global feasible box:** `fluoride` ∈ [0.0, 0.8] mg/L
- **Pairwise matrix:** `9/30` SAT divergence witnesses (`9/9` cross-verified by `es_core.comparator`), `21` strict-subset proofs.
- **Strict subsets (A ⊆ B proven):** `CA ⊆ EU`, `CA ⊆ IN`, `CA ⊆ UK`, `CA ⊆ US`, `EU ⊆ CA`, `EU ⊆ IN`, `EU ⊆ UK`, `EU ⊆ US`, `IN ⊆ CA`, `IN ⊆ EU`, `IN ⊆ UK`, `IN ⊆ US`, `JP ⊆ CA`, `JP ⊆ EU`, `JP ⊆ IN`, `JP ⊆ UK`, `JP ⊆ US`, `UK ⊆ CA`, `UK ⊆ EU`, `UK ⊆ IN`, `UK ⊆ US`

| Works in | Fails in | Proven witness |
|---|---|---|
| `CA` | `JP` | `fluoride=1.49` |
| `EU` | `JP` | `fluoride=1.49` |
| `IN` | `JP` | `fluoride=1.49` |
| `UK` | `JP` | `fluoride=1.49` |
| `US` | `CA` | `fluoride=2.51` |
| `US` | `EU` | `fluoride=2.51` |

## `drinking_water_pfos`

- **All jurisdictions (CA, EU, JP, US):** **SAT**
- **Verified-only (CA, EU, JP, US):** **SAT**
- **Global feasible box:** `pfos` ∈ [0.0, 4.0] ng/L
- **Pairwise matrix:** `6/12` SAT divergence witnesses (`6/6` cross-verified by `es_core.comparator`), `6` strict-subset proofs.
- **Strict subsets (A ⊆ B proven):** `CA ⊆ EU`, `CA ⊆ JP`, `JP ⊆ EU`, `US ⊆ CA`, `US ⊆ EU`, `US ⊆ JP`

| Works in | Fails in | Proven witness |
|---|---|---|
| `CA` | `US` | `pfos=5.01` |
| `EU` | `CA` | `pfos=31.01` |
| `EU` | `JP` | `pfos=51.01` |
| `EU` | `US` | `pfos=5.01` |
| `JP` | `CA` | `pfos=31.01` |
| `JP` | `US` | `pfos=5.01` |

## `drinking_water_arsenic`

- **All jurisdictions (CA, EU, IN, JP, UK, US):** **SAT**
- **Verified-only (CA, EU, IN, JP, UK, US):** **SAT**
- **Global feasible box:** `arsenic` ∈ [0.0, 10.0] µg/L
- **Pairwise matrix:** `0/30` SAT divergence witnesses (`0/0` cross-verified by `es_core.comparator`), `30` strict-subset proofs.
- **Strict subsets (A ⊆ B proven):** `CA ⊆ EU`, `CA ⊆ IN`, `CA ⊆ JP`, `CA ⊆ UK`, `CA ⊆ US`, `EU ⊆ CA`, `EU ⊆ IN`, `EU ⊆ JP`, `EU ⊆ UK`, `EU ⊆ US`, `IN ⊆ CA`, `IN ⊆ EU`, `IN ⊆ JP`, `IN ⊆ UK`, `IN ⊆ US`, `JP ⊆ CA`, `JP ⊆ EU`, `JP ⊆ IN`, `JP ⊆ UK`, `JP ⊆ US`, `UK ⊆ CA`, `UK ⊆ EU`, `UK ⊆ IN`, `UK ⊆ JP`, `UK ⊆ US`, `US ⊆ CA`, `US ⊆ EU`, `US ⊆ IN`, `US ⊆ JP`, `US ⊆ UK`

## `access_ramp`

- **All jurisdictions (CA, IN, JP, UK, US):** **SAT**
- **Verified-only (CA, IN, JP, UK, US):** **SAT**
- **Global feasible box:** `rise` ∈ [50.0, 473.6842] mm, `going` ∈ [0.6, 9.0] m
- **Pairwise matrix:** `11/20` SAT divergence witnesses (`11/11` cross-verified by `es_core.comparator`), `9` strict-subset proofs.
- **Strict subsets (A ⊆ B proven):** `CA ⊆ IN`, `CA ⊆ JP`, `CA ⊆ US`, `IN ⊆ CA`, `IN ⊆ JP`, `IN ⊆ US`, `JP ⊆ US`, `UK ⊆ JP`, `UK ⊆ US`

| Works in | Fails in | Proven witness |
|---|---|---|
| `CA` | `UK` | `rise=240.0, going=3.0` |
| `IN` | `UK` | `rise=240.0, going=3.0` |
| `JP` | `CA` | `rise=51.0, going=10.0` |
| `JP` | `IN` | `rise=51.0, going=10.0` |
| `JP` | `UK` | `rise=51.0, going=11.0` |
| `UK` | `CA` | `rise=50.0, going=9.5` |

## `accessible_door`

- **All jurisdictions (CA, IN, JP, UK, US):** **SAT**
- **Verified-only (CA, IN, JP, UK, US):** **SAT**
- **Global feasible box:** `clear_width` ∈ [900.0, 1500.0] mm
- **Pairwise matrix:** `9/20` SAT divergence witnesses (`9/9` cross-verified by `es_core.comparator`), `11` strict-subset proofs.
- **Strict subsets (A ⊆ B proven):** `CA ⊆ JP`, `CA ⊆ UK`, `CA ⊆ US`, `IN ⊆ CA`, `IN ⊆ JP`, `IN ⊆ UK`, `IN ⊆ US`, `JP ⊆ UK`, `UK ⊆ JP`, `US ⊆ JP`, `US ⊆ UK`

| Works in | Fails in | Proven witness |
|---|---|---|
| `CA` | `IN` | `clear_width=850.01` |
| `JP` | `CA` | `clear_width=800.01` |
| `JP` | `IN` | `clear_width=800.01` |
| `JP` | `US` | `clear_width=800.01` |
| `UK` | `CA` | `clear_width=800.01` |
| `UK` | `IN` | `clear_width=800.01` |

## `balcony_guard`

- **All jurisdictions (AU, CA, IN, JP, UK):** **SAT**
- **Verified-only (AU, CA, IN, JP, UK):** **SAT**
- **Global feasible box:** `guard_height` ∈ [1100.0, 1200.0] mm
- **Pairwise matrix:** `12/20` SAT divergence witnesses (`12/12` cross-verified by `es_core.comparator`), `8` strict-subset proofs.
- **Strict subsets (A ⊆ B proven):** `CA ⊆ AU`, `IN ⊆ AU`, `JP ⊆ AU`, `JP ⊆ CA`, `JP ⊆ UK`, `UK ⊆ AU`, `UK ⊆ CA`, `UK ⊆ JP`

| Works in | Fails in | Proven witness |
|---|---|---|
| `AU` | `CA` | `guard_height=1000.01` |
| `AU` | `IN` | `guard_height=1201.01` |
| `AU` | `JP` | `guard_height=1000.01` |
| `AU` | `UK` | `guard_height=1000.01` |
| `CA` | `IN` | `guard_height=1201.01` |
| `CA` | `JP` | `guard_height=1070.01` |

## `bedroom_ceiling`

- **All jurisdictions (AU, CA, IN, JP, US):** **SAT**
- **Verified-only (AU, CA, IN, JP, US):** **SAT**
- **Global feasible box:** `ceiling_height` ∈ [2750.0, 4000.0] mm
- **Pairwise matrix:** `9/20` SAT divergence witnesses (`9/9` cross-verified by `es_core.comparator`), `11` strict-subset proofs.
- **Strict subsets (A ⊆ B proven):** `AU ⊆ CA`, `AU ⊆ JP`, `AU ⊆ US`, `CA ⊆ JP`, `IN ⊆ AU`, `IN ⊆ CA`, `IN ⊆ JP`, `IN ⊆ US`, `JP ⊆ CA`, `US ⊆ CA`, `US ⊆ JP`

| Works in | Fails in | Proven witness |
|---|---|---|
| `AU` | `IN` | `ceiling_height=2400.01` |
| `CA` | `AU` | `ceiling_height=2100.01` |
| `CA` | `IN` | `ceiling_height=2100.01` |
| `CA` | `US` | `ceiling_height=2100.01` |
| `JP` | `AU` | `ceiling_height=2100.01` |
| `JP` | `IN` | `ceiling_height=2100.01` |

## `workplace_noise`

- **All jurisdictions (AU, CA, EU, UK, US):** **SAT**
- **Verified-only (AU, CA, EU, UK, US):** **SAT**
- **Global feasible box:** `level` ∈ [60.0, 100.0515] dBA, `duration` ∈ [0.25, 16.0] hour
- **Pairwise matrix:** `7/20` SAT divergence witnesses (`7/7` cross-verified by `es_core.comparator`), `13` strict-subset proofs.
- **Strict subsets (A ⊆ B proven):** `AU ⊆ CA`, `AU ⊆ EU`, `AU ⊆ UK`, `AU ⊆ US`, `CA ⊆ EU`, `CA ⊆ UK`, `CA ⊆ US`, `EU ⊆ CA`, `EU ⊆ UK`, `EU ⊆ US`, `UK ⊆ CA`, `UK ⊆ EU`, `UK ⊆ US`

| Works in | Fails in | Proven witness |
|---|---|---|
| `CA` | `AU` | `level=82.9997, duration=16.0` |
| `EU` | `AU` | `level=82.9997, duration=16.0` |
| `UK` | `AU` | `level=82.9997, duration=16.0` |
| `US` | `AU` | `level=82.9997, duration=16.0` |
| `US` | `CA` | `level=84.99, duration=16.0` |
| `US` | `EU` | `level=84.99, duration=16.0` |

## `truck_weight`

- **All jurisdictions (AU, CA, EU, IN, JP, UK, US):** **SAT**
- **Verified-only (AU, CA, EU, IN, JP, UK, US):** **SAT**
- **Global feasible box:** `gross_weight` ∈ [10.0, 36.0] tonne, `drive_axle` ∈ [2.0, 9.0] tonne
- **Pairwise matrix:** `23/42` SAT divergence witnesses (`23/23` cross-verified by `es_core.comparator`), `19` strict-subset proofs.
- **Strict subsets (A ⊆ B proven):** `AU ⊆ CA`, `AU ⊆ EU`, `AU ⊆ IN`, `AU ⊆ JP`, `AU ⊆ UK`, `AU ⊆ US`, `CA ⊆ EU`, `CA ⊆ IN`, `CA ⊆ UK`, `EU ⊆ IN`, `EU ⊆ UK`, `JP ⊆ EU`, `JP ⊆ IN`, `JP ⊆ UK`, `UK ⊆ EU`, `UK ⊆ IN`, `US ⊆ EU`, `US ⊆ IN`, `US ⊆ UK`

| Works in | Fails in | Proven witness |
|---|---|---|
| `CA` | `AU` | `gross_weight=36.09, drive_axle=9.09` |
| `CA` | `JP` | `gross_weight=36.09, drive_axle=2.0` |
| `CA` | `US` | `gross_weight=10.0, drive_axle=9.09` |
| `EU` | `AU` | `gross_weight=37.01, drive_axle=10.01` |
| `EU` | `CA` | `gross_weight=37.11, drive_axle=10.11` |
| `EU` | `JP` | `gross_weight=37.01, drive_axle=11.01` |
