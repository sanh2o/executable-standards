# SOURCES — ExecutableStandards

> Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Generated from `config/sources.yaml` by `scripts/render_sources.py`. Edit the register, not this file.

## Rules (clean room)

- Only official texts that are free to read. Each source has an access class and a storage rule:
  - `public_domain` / `open_licence`: a private copy may be kept in `sources/raw/` (gitignored) to compute its SHA-256.
  - `free_to_read` / `registration_required`: readable free of charge but not licensed for redistribution. Same
    private-copy rule; the repository holds numbers, own-words summaries and pinpoint quotes of 25 words or fewer.
  - `paywalled`: never downloaded, stored, quoted or paraphrased. Cite by number and edition only.
- No source text is ever committed. `sources/` is gitignored and `es_core/publish_guard.py` blocks document
  binaries (`.pdf`, `.docx`, …) anywhere in the publishable tree.
- Every number used in a finding lives in a clause card with units, the canonical URL, the SHA-256 where one
  exists, and a pinpoint citation.
- `http_status` is what an automated check from the server saw on the `checked` date. Several government sites
  refuse or time out for non-browser clients; that is recorded as such rather than hidden.

## Coverage of the three pilots (Tier-1)

| Pilot | US | CA | IN | UK | EU | JP | AU |
|---|---|---|---|---|---|---|---|
| `civil_water` | `US-40CFR141` | `CA-HC-GCDWQ` | `IN-CPHEEO-WS-2024-A` | `UK-WSWQR-2016` | `EU-DWD-2020-2184` | `JP-MHLW-WQS-2003` | `AU-NHMRC-ADWG` |
| `electrical_grid` | `US-TX-16TAC-25-51` | `CA-HQ-VOLTAGE` | `IN-CEA-SAFETY-2023` | `UK-ESQCR-2002` | gap (context: `EU-RFG-2016-631`) | `JP-EBA-ORD-1995` | `AU-VIC-EDCOP-V3` |
| `life_safety_building` | `US-ICC-IRC-2021` | `CA-NRC-NBC-2020` | `IN-MBBL-2016` | `UK-ADK-2013` | gap | `JP-BSL-ORDER-1950` | `AU-ABCB-NCC-2022` |

## civil_water — drinking-water nitrate limit

| ID | Jur. | Title | Issuer | Access | Store | SHA-256 | Checked / HTTP | Role |
|---|---|---|---|---|---|---|---|---|
| `US-40CFR141` | US | [40 CFR Part 141, National Primary Drinking Water Regulations, §141.62 (inorganic MCLs)](https://www.ecfr.gov/current/title-40/chapter-I/subchapter-D/part-141/subpart-G/section-141.62) | US EPA (eCFR, Office of the Federal Register) | public_domain | hash_only | — | 2026-12-16 · 200 | pilot |
| `CA-HC-GCDWQ` | CA | [Guidelines for Canadian Drinking Water Quality, Summary Table](https://www.canada.ca/en/health-canada/services/environmental-workplace-health/reports-publications/water-quality/guidelines-canadian-drinking-water-quality-summary-table.html) | Health Canada (Federal-Provincial-Territorial Committee on Drinking Water) | free_to_read | hash_only | — | 2026-12-16 · timeout from server (canada.ca refuses or drops non-browser clients); URL from official site | pilot |
| `IN-IS10500-2012` | IN | [IS 10500:2012 Drinking Water — Specification (Second Revision)](https://law.resource.org/pub/in/bis/S06/is.10500.2012.pdf) | Bureau of Indian Standards (copy posted by Public.Resource.Org) | free_to_read | hash_only | `64260e66cbc1…` | 2026-12-16 · 200 (application/pdf, 894,843 bytes) | context |
| `IN-CPHEEO-WS-2024-A` | IN | [Manual on Water Supply and Treatment Systems (Drink from Tap), Part A, 4th ed., March 2024](https://www.mohua.gov.in/static/uploads/2025/10/0eb252b5d7932a03e97fc364f9a503f3.pdf) | CPHEEO, Ministry of Housing and Urban Affairs | free_to_read | hash_only | `5e476f3bcd2e…` | 2026-12-16 · not re-fetched; hash taken from exc-india SOURCES.md | pilot |
| `UK-WSWQR-2016` | UK | [The Water Supply (Water Quality) Regulations 2016 (SI 2016/614), Schedule 1 (England)](https://www.legislation.gov.uk/uksi/2016/614/schedule/1) | UK Parliament / legislation.gov.uk | open_licence | hash_only | — | 2026-12-16 · 200 | pilot |
| `EU-DWD-2020-2184` | EU | [Directive (EU) 2020/2184 on the quality of water intended for human consumption (recast), Annex I](https://eur-lex.europa.eu/eli/dir/2020/2184/oj) | European Parliament and Council (EUR-Lex) | open_licence | hash_only | — | 2026-12-16 · 202 (EUR-Lex bot challenge); ELI URI is the canonical identifier | pilot |
| `JP-MHLW-WQS-2003` | JP | [Ministerial Ordinance on Water Quality Standards (MHLW Ordinance No. 101 of 2003)](https://laws.e-gov.go.jp/law/415M60000100101) | Government of Japan (e-Gov Laws) | public_domain | hash_only | — | 2026-12-16 · 200 | pilot |
| `AU-NHMRC-ADWG` | AU | [Australian Drinking Water Guidelines 2011 (current version)](https://www.nhmrc.gov.au/about-us/publications/australian-drinking-water-guidelines) | National Health and Medical Research Council / NRMMC | free_to_read | hash_only | — | 2026-12-16 · timeout from server; URL from official site | pilot |

Licence and access notes:

- `US-40CFR141`: US federal government work (17 U.S.C. 105). Live HTML; hash a dated eCFR point-in-time export when carding at G1.
- `CA-HC-GCDWQ`: Crown copyright; canada.ca terms allow non-commercial reproduction with attribution (re-confirm at G1). Guidelines become binding through provincial law; record the province when a card relies on it.
- `IN-IS10500-2012`: BIS copyright. Readable free at this public posting; no redistribution. Numeric limits only, never the table. Cited by number and edition only. Numeric limits for cards come from CPHEEO 2024 Part A (government source). Private copy held for edition identification only; owner to confirm keeping it.
- `IN-CPHEEO-WS-2024-A`: Government of India publication, free download. Hash and file held by the sibling project exc-india (read-only cross-link). Read-only cross-link to exc-india; never modify that project.
- `UK-WSWQR-2016`: Open Government Licence v3.0. Wales, Scotland and Northern Ireland have parallel regulations.
- `EU-DWD-2020-2184`: EU legal acts: reuse allowed under Commission Decision 2011/833/EU. Binding on member states via transposition; values are minimum requirements.
- `JP-MHLW-WQS-2003`: Statutes and ordinances are not copyright works (Copyright Act of Japan, art. 13). Japanese text; drinking-water quality administration moved to the Ministry of the Environment in April 2024; check current ordinance name at G1.
- `AU-NHMRC-ADWG`: Free download; licence terms to be read from the PDF imprint at G1 (NHMRC commonly uses CC BY 4.0, unconfirmed). Guideline values are health-based guidance; state health acts give them force.

## electrical_grid — low-voltage supply band at the consumer's terminals

| ID | Jur. | Title | Issuer | Access | Store | SHA-256 | Checked / HTTP | Role |
|---|---|---|---|---|---|---|---|---|
| `US-TX-16TAC-25-51` | US | [16 Texas Administrative Code §25.51, Power Quality](https://www.law.cornell.edu/regulations/texas/16-Tex-Admin-Code-SS-25-51) | Public Utility Commission of Texas (mirror: Cornell LII) | public_domain | hash_only | — | 2026-12-16 · 200 | pilot |
| `CA-HQ-VOLTAGE` | CA | [Characteristics of the voltage supplied by the Hydro-Québec medium- and low-voltage systems](https://www.hydroquebec.com/documents-data/official-publications/characteristics-voltage-medium-low-voltage.html) | Hydro-Québec (Quebec) | free_to_read | hash_only | — | 2026-12-16 · 200 | pilot |
| `IN-CEA-SAFETY-2023` | IN | [CEA (Measures relating to Safety and Electric Supply) Regulations, 2023](https://cea.nic.in/notification/central-electricity-authority-measures-relating-to-safety-and-electric-supply-regulations-2023/?lang=en) | Central Electricity Authority | open_licence | hash_only | — | 2026-12-16 · 200 notification page; direct PDF link not resolved (guessed path 404) | pilot |
| `IN-CERC-IEGC-2023` | IN | [CERC (Indian Electricity Grid Code) Regulations, 2023](https://www.cercind.gov.in/Regulations/180-Regulations.pdf) | Central Electricity Regulatory Commission | open_licence | hash_only | `65d15233dd34…` | 2026-12-16 · 200 (application/pdf) | context |
| `UK-ESQCR-2002` | UK | [Electricity Safety, Quality and Continuity Regulations 2002 (SI 2002/2665), regulation 27](https://www.legislation.gov.uk/uksi/2002/2665/regulation/27) | UK Parliament / legislation.gov.uk | open_licence | hash_only | — | 2026-12-16 · 200 | pilot |
| `EU-RFG-2016-631` | EU | [Commission Regulation (EU) 2016/631, network code on requirements for grid connection of generators (RfG)](https://eur-lex.europa.eu/eli/reg/2016/631/oj) | European Commission (EUR-Lex) | open_licence | hash_only | — | 2026-12-16 · 202 (EUR-Lex bot challenge); ELI URI is the canonical identifier | context |
| `JP-EBA-ORD-1995` | JP | [Ordinance for Enforcement of the Electricity Business Act (MITI Ordinance No. 77 of 1995), art. 38](https://laws.e-gov.go.jp/law/407M50000400077) | Government of Japan (e-Gov Laws) | public_domain | hash_only | — | 2026-12-16 · 200 | pilot |
| `AU-VIC-EDCOP-V3` | AU | [Electricity Distribution Code of Practice, Version 3 (Victoria)](https://www.esc.vic.gov.au/sites/default/files/documents/Electricity%20Distribution%20Code%20of%20Practice%20-%20Version%203_0.pdf) | Essential Services Commission, Victoria | free_to_read | hash_only | `c3825c92ea60…` | 2026-12-16 · 200 (application/pdf, 1,195,642 bytes) | pilot |

Licence and access notes:

- `US-TX-16TAC-25-51`: State administrative code; edicts of government are not copyrightable (Georgia v. Public.Resource.Org, 2020). US has no federal LV band; one state rule stands in for the US. ANSI C84.1 (excluded below) is the national reference most states cite.
- `CA-HQ-VOLTAGE`: Utility publication, free to read; no reuse licence stated. Its limits restate CSA CAN3-C235 (paywalled). Provincial utility document stands in for Canada; technical PDF is French-only.
- `IN-CEA-SAFETY-2023`: Official Gazette matter; reproduction permitted by Indian Copyright Act 1957 s.52(1)(q)(i). Voltage-variation clause to be located at G1; a draft 1st amendment (2025) is listed by CEA.
- `IN-CERC-IEGC-2023`: Official Gazette matter; reproduction permitted by Indian Copyright Act 1957 s.52(1)(q)(i). Grid frequency band (context for the 50 Hz/60 Hz physical parameter). Statement of Reasons flags a draft 49.95 vs 49.90 Hz discrepancy; verify notified clause at G1.
- `UK-ESQCR-2002`: Open Government Licence v3.0. Declared voltage and frequency tolerances at supply terminals.
- `EU-RFG-2016-631`: EU legal acts: reuse allowed under Commission Decision 2011/833/EU. EU-level open law covers frequency ranges, not the LV consumer band (that is EN 50160, paywalled). EU LV band = documented gap unless a member-state statute is used.
- `JP-EBA-ORD-1995`: Statutes and ordinances are not copyright works (Copyright Act of Japan, art. 13). Japanese text; article number to be confirmed against the current consolidated text at G1.
- `AU-VIC-EDCOP-V3`: Free download; licence terms to be read from the imprint at G1. State code stands in for Australia; AS 61000.3.100 (excluded) is the national reference.

## life_safety_building — residential private stair geometry

| ID | Jur. | Title | Issuer | Access | Store | SHA-256 | Checked / HTTP | Role |
|---|---|---|---|---|---|---|---|---|
| `US-ICC-IRC-2021` | US | [International Residential Code 2021, R311.7.5 (stair risers and treads)](https://codes.iccsafe.org/content/IRC2021P2/chapter-3-building-planning) | International Code Council | free_to_read | never | — | 2026-12-16 · 403 to non-browser clients; readable in a browser | pilot |
| `US-DOJ-ADA-2010` | US | [2010 ADA Standards for Accessible Design (stairs 504, ramps 405)](https://www.ada.gov/law-and-regs/design-standards/2010-stds/) | US Department of Justice | public_domain | hash_only | — | 2026-12-16 · 200 | context |
| `CA-NRC-NBC-2020` | CA | [National Building Code of Canada 2020, Division B, 9.8.4 (dimensions of risers, runs and treads)](https://nrc-publications.canada.ca/eng/view/object/?id=515340b5-f4e0-4798-be69-692e4ec423e8) | National Research Council Canada (NRC Publications Archive) | free_to_read | hash_only | — | 2026-12-16 · 200 (archive record page) | pilot |
| `IN-MBBL-2016` | IN | [Model Building Bye-Laws 2016](https://www.gdagkp.in/Gda/pdf/MODEL-BUILDING-BYE-LAWS-2016.pdf) | Town and Country Planning Organisation, Ministry of Urban Development (copy hosted by Gorakhpur Development Authority) | free_to_read | hash_only | `29f29ed05ebb…` | 2026-12-16 · 200 (application/pdf, 2,870,197 bytes) | pilot |
| `UK-ADK-2013` | UK | [Approved Document K: Protection from falling, collision and impact (2013 edition, England)](https://assets.publishing.service.gov.uk/media/60d5bdcde90e07716f516cfd/Approved_Document_K.pdf) | Department for Levelling Up, Housing and Communities (GOV.UK) | open_licence | hash_only | `134e7b07b073…` | 2026-12-16 · 200 (application/pdf, 2,112,810 bytes) | pilot |
| `JP-BSL-ORDER-1950` | JP | [Order for Enforcement of the Building Standards Act (Cabinet Order No. 338 of 1950), art. 23](https://laws.e-gov.go.jp/law/325CO0000000338) | Government of Japan (e-Gov Laws) | public_domain | hash_only | — | 2026-12-16 · 200 | pilot |
| `AU-ABCB-NCC-2022` | AU | [National Construction Code 2022, Volume Two / ABCB Housing Provisions (stair construction)](https://ncc.abcb.gov.au/) | Australian Building Codes Board | open_licence | hash_only | — | 2026-12-16 · 200 | pilot |

Licence and access notes:

- `US-ICC-IRC-2021`: ICC copyright; free read-only access online; no copying. Numeric facts only, from the state adoption where possible. Binds only through state/local adoption; record the adopting jurisdiction on the card.
- `US-DOJ-ADA-2010`: US federal government work (17 U.S.C. 105). Public accommodations, not private dwellings; used for the later ramp archetype, not the private-stair pilot.
- `CA-NRC-NBC-2020`: Free electronic download from NRC; Crown copyright, reproduction needs NRC permission. Binds where a province adopts it; BC Building Code (bclaws.gov.bc.ca) is an open provincial alternative.
- `IN-MBBL-2016`: Government guidance document; free download. Official MoHUA path returned 404, so a state development-authority copy is used; match against an official copy at G1. Model only; states and cities adopt their own bye-laws. NBC 2016 Part 4 (excluded, BIS sale) is the national reference.
- `UK-ADK-2013`: Open Government Licence v3.0. Statutory guidance for England; Section 1 covers private stairs.
- `JP-BSL-ORDER-1950`: Statutes and orders are not copyright works (Copyright Act of Japan, art. 13). Japanese text; stair dimensions by building use.
- `AU-ABCB-NCC-2022`: ABCB material is CC BY 4.0 (abcb.gov.au/copyright, checked 2026-12-16); the online reader may ask for a free account. Check whether NCC 2025 has superseded 2022 in each state at G1 (edition-drift candidate).

## Explicit copyright exclusions (never downloaded, stored or quoted)

| ID | Title | Issuer | Access | Why excluded |
|---|---|---|---|---|
| `EU-EN50160` | EN 50160 Voltage characteristics of electricity supplied by public distribution networks | CENELEC (sold by national standards bodies) | paywalled | Sale only. Never downloaded, stored, quoted or paraphrased beyond facts stated in open law. |
| `US-ANSI-C84-1` | ANSI C84.1 Electric Power Systems and Equipment — Voltage Ratings (60 Hz) | NEMA / ANSI | paywalled | Sale only. |
| `CA-CSA-C235` | CSA CAN3-C235 Preferred Voltage Levels for AC Systems, 0 to 50 000 V; and CSA C22.1 Canadian Electrical Code Part I | CSA Group | paywalled | Sale (some regulation-referenced standards have view-only access); never stored. |
| `UK-BS7671` | BS 7671 Requirements for Electrical Installations (IET Wiring Regulations) | BSI / IET | paywalled | Sale only. |
| `AU-ASNZS3000` | AS/NZS 3000 Wiring Rules; AS 61000.3.100 steady-state voltage limits | Standards Australia | paywalled | Sale only. |
| `IN-BIS-NBC-2016` | National Building Code of India 2016 (SP 7) and IS 732 wiring code | Bureau of Indian Standards | paywalled | Sold by BIS. Not downloaded or stored here. |
| `US-NFPA-70` | NFPA 70 National Electrical Code | National Fire Protection Association | free_to_read | Free read-only online access after sign-in; copying not permitted. |
| `XX-ISO-IEC-ASME-ASTM` | ISO, IEC (e.g. IEC 60038, 60364, 61008), ASME, ASTM, ASCE 7 and other sale-only standards | Various standards bodies | paywalled | Sale only. Blanket exclusion; cite by number and edition only. |

## Full SHA-256 of privately held copies

- `IN-IS10500-2012`: `64260e66cbc1b44f7263ab9373dfb8064e81d12b1a280d24064f77675e77a80e`
- `IN-CPHEEO-WS-2024-A`: `5e476f3bcd2e30d1db09121f425a845a9b2b018048a659a23cf7582b45c01279`
- `IN-CERC-IEGC-2023`: `65d15233dd34ecf4d5bc5a898e47034d0349e7c59404de258cc062633fba2e25`
- `AU-VIC-EDCOP-V3`: `c3825c92ea60f0488cc2169239defb4a7bf76a8c7417a367af808f4bea0f3186`
- `IN-MBBL-2016`: `29f29ed05ebb5ecb7948950d3d907c98165022b686f9433d1af8ff1c5e9420bf`
- `UK-ADK-2013`: `134e7b07b0730474efd6b5b65ce0bc7a9cf5db05bfa8491588b7884d42c10e51`
