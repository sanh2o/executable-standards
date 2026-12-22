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

## Coverage by discipline (Tier-1)

| Discipline | US | CA | IN | UK | EU | JP | AU |
|---|---|---|---|---|---|---|---|
| `civil_water` | `US-40CFR141`, `US-40CFR141-61` | `CA-HC-GCDWQ` | `IN-CPHEEO-WS-2024-A` | `UK-WSWQR-2016` | `EU-DWD-2020-2184` | `JP-MHLW-WQS-2003` | `AU-NHMRC-ADWG` |
| `electrical_grid` | `US-TX-16TAC-25-51` | `CA-HQ-VOLTAGE` | `IN-CEA-SAFETY-2023` | `UK-ESQCR-2002` | gap (context: `EU-RFG-2016-631`) | `JP-EBA-ORD-1995` | `AU-VIC-EDCOP-V3` |
| `life_safety_building` | `US-ICC-IRC-2021`, `US-DOJ-ADA-2010`, `US-24CFR3280` | `CA-NRC-NBC-2020` | `IN-MBBL-2016` | `UK-ADK-2013`, `UK-ADM2-2024` | gap | `JP-BSL-ORDER-1950`, `JP-BARRIERFREE-2006` | `AU-ABCB-NCC-2022`, `AU-NCC-2022-HP-10-3`, `AU-NCC-2022-HP-11-3` |
| `mechanical_thermal` | `US-29CFR1910-95` | `CA-COHSR-SOR-86-304` | gap | `UK-CNWR-2005` | `EU-DIR-2003-10` | gap (context: `JP-OSH-ORD-1972`) | `AU-QLD-WHSR-2011` |
| `structural_loads` | `US-23CFR658-17`, `US-24CFR3280` | `CA-COMT-MOU-2026` | `IN-SO3467E-2018` | `UK-RVAWR-1998-S2`, `UK-RVAWR-1998-S3` | `EU-DIR-96-53` | `JP-VEHRESTR-1961` | `AU-HVNL-MDL` |

## civil_water — drinking-water limits

| ID | Jur. | Title | Issuer | Access | Store | SHA-256 | Checked / HTTP | Role |
|---|---|---|---|---|---|---|---|---|
| `US-40CFR141` | US | [40 CFR Part 141, National Primary Drinking Water Regulations, §141.62 (inorganic MCLs)](https://www.ecfr.gov/current/title-40/chapter-I/subchapter-D/part-141/subpart-G/section-141.62) | US EPA (eCFR, Office of the Federal Register) | public_domain | hash_only | `f0a2f90b4012…` | 2026-12-16 · 200 (eCFR up to date as of 12/14/2026) | pilot |
| `CA-HC-GCDWQ` | CA | [Guidelines for Canadian Drinking Water Quality, Summary Table](https://www.canada.ca/en/health-canada/services/environmental-workplace-health/reports-publications/water-quality/guidelines-canadian-drinking-water-quality-summary-table.html) | Health Canada (Federal-Provincial-Territorial Committee on Drinking Water) | free_to_read | hash_only | `2241e7118786…` | 2026-12-17 · 200 (text/html, 125,534 bytes; Table 2 Nitrate row verbatim 45 mg/L as nitrate, 10 mg/L as nitrate-nitrogen) | pilot |
| `IN-IS10500-2012` | IN | [IS 10500:2012 Drinking Water — Specification (Second Revision)](https://law.resource.org/pub/in/bis/S06/is.10500.2012.pdf) | Bureau of Indian Standards (copy posted by Public.Resource.Org) | free_to_read | hash_only | `64260e66cbc1…` | 2026-12-16 · 200 (application/pdf, 894,843 bytes) | context |
| `IN-CPHEEO-WS-2024-A` | IN | [Manual on Water Supply and Treatment Systems (Drink from Tap), Part A, 4th ed., March 2024](https://www.mohua.gov.in/static/uploads/2025/10/0eb252b5d7932a03e97fc364f9a503f3.pdf) | CPHEEO, Ministry of Housing and Urban Affairs | free_to_read | hash_only | `5e476f3bcd2e…` | 2026-12-16 · not re-fetched; hash taken from exc-india SOURCES.md | pilot |
| `UK-WSWQR-2016` | UK | [The Water Supply (Water Quality) Regulations 2016 (SI 2016/614), Schedule 1 (England)](https://www.legislation.gov.uk/uksi/2016/614/schedule/1) | UK Parliament / legislation.gov.uk | open_licence | hash_only | `10177e957588…` | 2026-12-16 · 200 | pilot |
| `EU-DWD-2020-2184` | EU | [Directive (EU) 2020/2184 on the quality of water intended for human consumption (recast), Annex I](https://publications.europa.eu/resource/celex/32020L2184) | European Parliament and Council (Publications Office of the EU / EUR-Lex Cellar) | open_licence | hash_only | `49c37c623efc…` | 2026-12-17 · 200 (EU Publications Office Cellar XHTML, 534,098 bytes; Annex I Part B Nitrate 50 mg/l and [nitrate]/50 + [nitrite]/3 <= 1 verbatim) | pilot |
| `JP-MHLW-WQS-2003` | JP | [Ministerial Ordinance on Water Quality Standards (MHLW Ordinance No. 101 of 2003)](https://laws.e-gov.go.jp/law/415M60000100101) | Government of Japan (e-Gov Laws) | public_domain | hash_only | `d6541591d74f…` | 2026-12-16 · 200 (e-Gov API v2 law_data JSON, revision 415M60000100101_20260401_507M60001000019) | pilot |
| `AU-NHMRC-ADWG` | AU | [Australian Drinking Water Guidelines 2011 (current version)](https://www.nhmrc.gov.au/about-us/publications/australian-drinking-water-guidelines) | National Health and Medical Research Council / NRMMC | free_to_read | hash_only | — | 2026-12-17 · timeout from server on 2026-12-17 re-check (nhmrc.gov.au silent TLS read drop from non-AU datacenter IP) | pilot |
| `US-40CFR141-61` | US | [40 CFR 141.61, Maximum contaminant levels for organic contaminants (PFAS table)](https://www.ecfr.gov/current/title-40/chapter-I/subchapter-D/part-141/subpart-G/section-141.61) | US EPA (eCFR) | public_domain | hash_only | `1c1a776da134…` | 2026-12-22 · 200 | pilot |
| `US-40CFR141-80` | US | [40 CFR 141.80, Lead and copper: general requirements and action level](https://www.ecfr.gov/current/title-40/chapter-I/subchapter-D/part-141/subpart-I/section-141.80) | US EPA (eCFR) | public_domain | hash_only | `1e7873f5d37c…` | 2026-12-22 · 200 | context |

Licence and access notes:

- `US-40CFR141`: US federal government work (17 U.S.C. 105). Dated snapshot hash (HTML/API responses change over time; the hash identifies what was read on 2026-12-16).
- `CA-HC-GCDWQ`: Crown copyright; canada.ca terms allow non-commercial reproduction with attribution (re-confirm at G1). Dated snapshot hash (HTML responses change over time; hash identifies what was read on 2026-12-17). Guidelines become binding through provincial law; record the province when a card relies on it.
- `IN-IS10500-2012`: BIS copyright. Readable free at this public posting; no redistribution. Numeric limits only, never the table. Cited by number and edition only. Numeric limits for cards come from CPHEEO 2024 Part A (government source). Private copy held for edition identification only; owner to confirm keeping it. Confirmed 2026-12-16: no nitrite row in Table 2.
- `IN-CPHEEO-WS-2024-A`: Government of India publication, free download. Hash and file held by the sibling project exc-india (read-only cross-link). Read-only cross-link to exc-india; never modify that project.
- `UK-WSWQR-2016`: Open Government Licence v3.0. Dated snapshot hash (HTML/API responses change over time; the hash identifies what was read on 2026-12-16). Regulation 4 (formula 4(2)(d)) snapshot sha256 ac26d832e55657ebc16dc4a15c4a4c8d3e56f4d4b0b1c56f272d7e55bd4fd3d4.
- `EU-DWD-2020-2184`: EU legal acts: reuse allowed under Commission Decision 2011/833/EU. Official EU Publications Office Cellar URI for ELI http://data.europa.eu/eli/dir/2020/2184/oj. Binding on member states via transposition; values are minimum requirements.
- `JP-MHLW-WQS-2003`: Statutes and ordinances are not copyright works (Copyright Act of Japan, art. 13). Dated snapshot hash (HTML/API responses change over time; the hash identifies what was read on 2026-12-16). Japanese text; ordinance title unchanged after the 2024 move of drinking-water administration.
- `AU-NHMRC-ADWG`: Free download; licence terms to be read from the PDF imprint at G1 (NHMRC commonly uses CC BY 4.0, unconfirmed). Guideline values are health-based guidance; state health acts give them force.
- `US-40CFR141-61`: US federal government work (17 U.S.C. 105). Compliance dates are set in other sections and were not read.
- `US-40CFR141-80`: US federal government work (17 U.S.C. 105). Context only: a treatment-technique trigger on the 90th percentile, not a limit on one sample.

## electrical_grid — low-voltage supply band at the consumer's terminals

| ID | Jur. | Title | Issuer | Access | Store | SHA-256 | Checked / HTTP | Role |
|---|---|---|---|---|---|---|---|---|
| `US-TX-16TAC-25-51` | US | [16 Texas Administrative Code §25.51, Power Quality](https://www.law.cornell.edu/regulations/texas/16-Tex-Admin-Code-SS-25-51) | Public Utility Commission of Texas (mirror: Cornell LII) | public_domain | hash_only | `4b330aafa878…` | 2026-12-16 · 200 | pilot |
| `CA-HQ-VOLTAGE` | CA | [Characteristics of the voltage supplied by the Hydro-Québec medium- and low-voltage systems](https://www.hydroquebec.com/data/documents/clientele-affaires/caracteristiques-tension-reseaux-moyenne-basse-tension.pdf) | Hydro-Québec (Quebec) | free_to_read | hash_only | — | 2026-12-17 · 200 redirecting to acces-restreint.solutions.hydroquebec.com ('Indisponibilité' geofence page from EU server for both HTML and direct PDF paths) | pilot |
| `IN-CEA-SAFETY-2023` | IN | [CEA (Measures relating to Safety and Electric Supply) Regulations, 2023](https://cea.nic.in/) | Central Electricity Authority | open_licence | hash_only | — | 2026-12-17 · cea.nic.in root returns 200 (client-side SPA shell); legacy /notification/... WordPress URL now returns 404 without SSR PDF link | pilot |
| `IN-CERC-IEGC-2023` | IN | [CERC (Indian Electricity Grid Code) Regulations, 2023](https://www.cercind.gov.in/Regulations/180-Regulations.pdf) | Central Electricity Regulatory Commission | open_licence | hash_only | `65d15233dd34…` | 2026-12-16 · 200 (application/pdf) | context |
| `UK-ESQCR-2002` | UK | [Electricity Safety, Quality and Continuity Regulations 2002 (SI 2002/2665), regulation 27](https://www.legislation.gov.uk/uksi/2002/2665/regulation/27) | UK Parliament / legislation.gov.uk | open_licence | hash_only | `fd008af14b5a…` | 2026-12-16 · 200 | pilot |
| `EU-RFG-2016-631` | EU | [Commission Regulation (EU) 2016/631, network code on requirements for grid connection of generators (RfG)](https://publications.europa.eu/resource/celex/32016R0631) | European Commission (Publications Office of the EU / EUR-Lex Cellar) | open_licence | hash_only | `e53464d1815c…` | 2026-12-17 · 200 (EU Publications Office Cellar XHTML, 1,610,291 bytes) | context |
| `JP-EBA-ORD-1995` | JP | [Ordinance for Enforcement of the Electricity Business Act (MITI Ordinance No. 77 of 1995), art. 38](https://laws.e-gov.go.jp/law/407M50000400077) | Government of Japan (e-Gov Laws) | public_domain | hash_only | `705110f4e3ee…` | 2026-12-16 · 200 (e-Gov API v1 lawdata XML; API v2 returned 404 for this law) | pilot |
| `AU-VIC-EDCOP-V3` | AU | [Electricity Distribution Code of Practice, Version 3 (Victoria)](https://www.esc.vic.gov.au/sites/default/files/documents/Electricity%20Distribution%20Code%20of%20Practice%20-%20Version%203_0.pdf) | Essential Services Commission, Victoria | free_to_read | hash_only | `c3825c92ea60…` | 2026-12-16 · 200 (application/pdf, 1,195,642 bytes) | pilot |

Licence and access notes:

- `US-TX-16TAC-25-51`: State administrative code; edicts of government are not copyrightable (Georgia v. Public.Resource.Org, 2020). Dated snapshot hash (HTML/API responses change over time; the hash identifies what was read on 2026-12-16). Read: 60 Hz standard frequency is stated; the distribution voltage band is NOT stated (defers to ANSI C84.1, paywalled), so the US LV band is a documented gap.
- `CA-HQ-VOLTAGE`: Utility publication, free to read; no reuse licence stated. Its limits restate CSA CAN3-C235 (paywalled). Provincial utility document stands in for Canada; direct PDF and landing page are geofenced outside North America.
- `IN-CEA-SAFETY-2023`: Official Gazette matter; reproduction permitted by Indian Copyright Act 1957 s.52(1)(q)(i). Card stays unverified until the Official Gazette PDF is fetched from eGazette or an SSR CEA endpoint. A draft 1st amendment (2025) is listed by CEA.
- `IN-CERC-IEGC-2023`: Official Gazette matter; reproduction permitted by Indian Copyright Act 1957 s.52(1)(q)(i). Grid frequency band (context for the 50 Hz/60 Hz physical parameter). Statement of Reasons flags a draft 49.95 vs 49.90 Hz discrepancy; verify notified clause at G1.
- `UK-ESQCR-2002`: Open Government Licence v3.0. Dated snapshot hash (HTML/API responses change over time; the hash identifies what was read on 2026-12-16).
- `EU-RFG-2016-631`: EU legal acts: reuse allowed under Commission Decision 2011/833/EU. Official EU Publications Office Cellar URI for ELI http://data.europa.eu/eli/reg/2016/631/oj. EU-level open law covers frequency ranges, not the LV consumer band (that is EN 50160, paywalled).
- `JP-EBA-ORD-1995`: Statutes and ordinances are not copyright works (Copyright Act of Japan, art. 13). Dated snapshot hash (HTML/API responses change over time; the hash identifies what was read on 2026-12-16). Article 38 confirmed.
- `AU-VIC-EDCOP-V3`: Free download; licence terms to be read from the imprint at G1. State code stands in for Australia; AS 61000.3.100 (excluded) is the national reference.

## life_safety_building — stairs, ramps, guards, ceilings and doors

| ID | Jur. | Title | Issuer | Access | Store | SHA-256 | Checked / HTTP | Role |
|---|---|---|---|---|---|---|---|---|
| `US-ICC-IRC-2021` | US | [International Residential Code 2021, R311.7.5 (stair risers and treads)](https://codes.iccsafe.org/content/IRC2021P2/chapter-3-building-planning) | International Code Council | free_to_read | never | — | 2026-12-16 · 403 to the server and to a fetch agent; readable in a browser | pilot |
| `US-DOJ-ADA-2010` | US | [2010 ADA Standards for Accessible Design (stairs 504, ramps 405)](https://www.ada.gov/law-and-regs/design-standards/2010-stds/) | US Department of Justice | public_domain | hash_only | `a2f0dc7adef4…` | 2026-12-22 · 200 | pilot |
| `CA-NRC-NBC-2020` | CA | [National Building Code of Canada 2020, Division B, 9.8.4 (dimensions of risers, runs and treads)](https://nrc-publications.canada.ca/eng/view/object/?id=515340b5-f4e0-4798-be69-692e4ec423e8) | National Research Council Canada (NRC Publications Archive) | free_to_read | hash_only | `77c5b044fa90…` | 2026-12-16 · 200 (PDF via the archive full-text link, 24,445,929 bytes, 1,530 pages) | pilot |
| `IN-MBBL-2016` | IN | [Model Building Bye-Laws 2016](https://www.gdagkp.in/Gda/pdf/MODEL-BUILDING-BYE-LAWS-2016.pdf) | Town and Country Planning Organisation, Ministry of Urban Development (copy hosted by Gorakhpur Development Authority) | free_to_read | hash_only | `29f29ed05ebb…` | 2026-12-16 · 200 (application/pdf, 2,870,197 bytes) | pilot |
| `UK-ADK-2013` | UK | [Approved Document K: Protection from falling, collision and impact (2013 edition, England)](https://assets.publishing.service.gov.uk/media/60d5bdcde90e07716f516cfd/Approved_Document_K.pdf) | Department for Levelling Up, Housing and Communities (GOV.UK) | open_licence | hash_only | `134e7b07b073…` | 2026-12-16 · 200 (application/pdf, 2,112,810 bytes) | pilot |
| `JP-BSL-ORDER-1950` | JP | [Order for Enforcement of the Building Standards Act (Cabinet Order No. 338 of 1950), art. 23](https://laws.e-gov.go.jp/law/325CO0000000338) | Government of Japan (e-Gov Laws) | public_domain | hash_only | `fd7529f10e1b…` | 2026-12-16 · 200 (e-Gov API v2 law_data JSON, revision 325CO0000000338_20261124_508CO0000000355) | pilot |
| `AU-ABCB-NCC-2022` | AU | [National Construction Code 2022, ABCB Housing Provisions Part 11.2 (stairway and ramp construction)](https://ncc.abcb.gov.au/editions/ncc-2022/adopted/housing-provisions/11-safe-movement-and-access/part-112-stairway-and-ramp-construction) | Australian Building Codes Board | open_licence | hash_only | `960aaa966878…` | 2026-12-16 · 200 (Part 11.2 HTML; the ABCB PDF links served an HTML page instead) | pilot |
| `US-24CFR3280` | US | [24 CFR Part 3280, Manufactured Home Construction and Safety Standards](https://www.ecfr.gov/current/title-24/subtitle-B/chapter-XX/part-3280) | US HUD (eCFR) | public_domain | hash_only | `52e53307acaf…` | 2026-12-22 · 200 | pilot |
| `UK-ADM2-2024` | UK | [Approved Document M Volume 2: buildings other than dwellings (2015 edition with 2020 and 2024 amendments)](https://assets.publishing.service.gov.uk/media/66f6c5eec71e42688b65ee11/ADM__V2_with_2024_amendments.pdf) | HM Government (England) | open_licence | hash_only | `0e5d4dee25b3…` | 2026-12-22 · 200 | pilot |
| `JP-BARRIERFREE-2006` | JP | [移動等円滑化の促進に関する法律施行令, Cabinet Order 379 of 2006 (barrier-free order)](https://laws.e-gov.go.jp/law/418CO0000000379) | Cabinet of Japan (e-Gov) | open_licence | hash_only | `6ac7f09b7e78…` | 2026-12-22 · 200 | pilot |
| `AU-NCC-2022-HP-10-3` | AU | [NCC 2022 Housing Provisions, Part 10.3 Room heights](https://ncc.abcb.gov.au/editions/ncc-2022/adopted/housing-provisions/10-health-and-amenity/part-103-room-heights) | Australian Building Codes Board | open_licence | hash_only | `39bb90579342…` | 2026-12-22 · 200 | pilot |
| `AU-NCC-2022-HP-11-3` | AU | [NCC 2022 Housing Provisions, Part 11.3 Barriers and handrails](https://ncc.abcb.gov.au/editions/ncc-2022/adopted/housing-provisions/11-safe-movement-and-access/part-113-barriers-and-handrails) | Australian Building Codes Board | open_licence | hash_only | `b41fa290bc5f…` | 2026-12-22 · 200 | pilot |

Licence and access notes:

- `US-ICC-IRC-2021`: ICC copyright; free read-only access online; no copying. Numeric facts only, from the state adoption where possible. Binds only through state/local adoption; record the adopting jurisdiction on the card.
- `US-DOJ-ADA-2010`: US federal government work (17 U.S.C. 105). Public accommodations, not private dwellings; used for the ramp and door archetypes, not the private-stair pilot.
- `CA-NRC-NBC-2020`: Free electronic download from NRC; Crown copyright, reproduction needs NRC permission. Binds where a province adopts it; BC Building Code (bclaws.gov.bc.ca) is an open provincial alternative.
- `IN-MBBL-2016`: Government guidance document; free download. Official MoHUA path returned 404, so a state development-authority copy is used; match against an official copy at G1. Model only; states and cities adopt their own bye-laws. NBC 2016 Part 4 (excluded, BIS sale) is the national reference.
- `UK-ADK-2013`: Open Government Licence v3.0. Statutory guidance for England; Section 1 covers private stairs.
- `JP-BSL-ORDER-1950`: Statutes and orders are not copyright works (Copyright Act of Japan, art. 13). Dated snapshot hash (HTML/API responses change over time; the hash identifies what was read on 2026-12-16). Japanese text.
- `AU-ABCB-NCC-2022`: ABCB material is CC BY 4.0 (abcb.gov.au/copyright, checked 2026-12-16); the online reader may ask for a free account. Dated snapshot hash (HTML/API responses change over time; the hash identifies what was read on 2026-12-16). Check whether NCC 2025 has superseded 2022 in each state at G1 (edition-drift candidate).
- `US-24CFR3280`: US federal government work (17 U.S.C. 105). Applies to manufactured homes only; used because site-built model codes refuse automated reading.
- `UK-ADM2-2024`: Open Government Licence v3.0. Statutory guidance for England.
- `JP-BARRIERFREE-2006`: Laws are outside copyright (Japan Copyright Act art. 13); e-Gov terms allow reuse.
- `AU-NCC-2022-HP-10-3`: NCC 2022 is published by ABCB under CC BY 4.0.
- `AU-NCC-2022-HP-11-3`: NCC 2022 is published by ABCB under CC BY 4.0. Housing Provisions cover Class 1 and 10 buildings; apartments are in NCC Volume One.

## mechanical_thermal — machinery noise at work

| ID | Jur. | Title | Issuer | Access | Store | SHA-256 | Checked / HTTP | Role |
|---|---|---|---|---|---|---|---|---|
| `US-29CFR1910-95` | US | [29 CFR 1910.95, Occupational noise exposure (Table G-16)](https://www.ecfr.gov/current/title-29/subtitle-B/chapter-XVII/part-1910/subpart-G/section-1910.95) | US OSHA (eCFR) | public_domain | hash_only | `b9df7e7beab1…` | 2026-12-22 · 200 | pilot |
| `CA-COHSR-SOR-86-304` | CA | [Canada Occupational Health and Safety Regulations, SOR/86-304, Part VII](https://github.com/justicecanada/laws-lois-xml/blob/main/eng/regulations/SOR-86-304.xml) | Department of Justice Canada (consolidated XML) | open_licence | hash_only | `6ecf69a55348…` | 2026-12-22 · 200 | pilot |
| `UK-CNWR-2005` | UK | [The Control of Noise at Work Regulations 2005, regulation 4](https://www.legislation.gov.uk/uksi/2005/1643/regulation/4) | UK Statutory Instruments 2005 No. 1643 | open_licence | hash_only | `bf3bf965ef09…` | 2026-12-22 · 200 | pilot |
| `EU-DIR-2003-10` | EU | [Directive 2003/10/EC, exposure of workers to noise, Article 3](https://publications.europa.eu/resource/celex/32003L0010) | European Parliament and Council | open_licence | hash_only | `9eace5e71396…` | 2026-12-22 · 200 | pilot |
| `JP-OSH-ORD-1972` | JP | [労働安全衛生規則, Ministry of Labour Ordinance 32 of 1972, noise articles (art. 588 and following)](https://laws.e-gov.go.jp/law/347M50002000032) | Ministry of Health, Labour and Welfare (e-Gov) | open_licence | hash_only | `a0a1b8d11812…` | 2026-12-22 · 200 | context |
| `AU-QLD-WHSR-2011` | AU | [Work Health and Safety Regulation 2011 (Queensland), ss. 56 and 57](https://www.legislation.qld.gov.au/view/whole/html/inforce/current/sl-2011-0240) | Queensland Parliamentary Counsel | open_licence | hash_only | `faf7c581df38…` | 2026-12-22 · 200 | pilot |

Licence and access notes:

- `US-29CFR1910-95`: US federal government work (17 U.S.C. 105).
- `CA-COHSR-SOR-86-304`: Reproduction of Federal Law Order SI/97-5 permits copying with due diligence on accuracy. Read from Justice Canada's own XML repository; the laws-lois website refuses automated requests.
- `UK-CNWR-2005`: Open Government Licence v3.0.
- `EU-DIR-2003-10`: Commission Decision 2011/833/EU allows reuse with attribution.
- `JP-OSH-ORD-1972`: Laws are outside copyright (Japan Copyright Act art. 13); e-Gov terms allow reuse. Context only: requires measurement, barriers and protectors but the articles read state no numeric dBA limit.
- `AU-QLD-WHSR-2011`: Queensland legislation site licenses content under CC BY 4.0. Queensland stands in for Australia; most states use the same model regulation.

## structural_loads — truck weight on roads and bridges

| ID | Jur. | Title | Issuer | Access | Store | SHA-256 | Checked / HTTP | Role |
|---|---|---|---|---|---|---|---|---|
| `US-23CFR658-17` | US | [23 CFR 658.17, Weight (Interstate System)](https://www.ecfr.gov/current/title-23/chapter-I/subchapter-G/part-658/section-658.17) | US FHWA (eCFR) | public_domain | hash_only | `6e7e07c466dd…` | 2026-12-22 · 200 | pilot |
| `US-24CFR3280` | US | [24 CFR Part 3280, Manufactured Home Construction and Safety Standards](https://www.ecfr.gov/current/title-24/subtitle-B/chapter-XX/part-3280) | US HUD (eCFR) | public_domain | hash_only | `52e53307acaf…` | 2026-12-22 · 200 | pilot |
| `CA-COMT-MOU-2026` | CA | [Heavy Truck Weight and Dimension Limits for Interprovincial Operations in Canada (December 2026)](https://comt.ca/english/programs/trucking/MOU%20Summary%202026.pdf) | Council of Ministers Responsible for Transportation, Task Force on Vehicle Weights and Dimensions | free_to_read | hash_only | `3a5852ec19e8…` | 2026-12-22 · 200 | pilot |
| `IN-SO3467E-2018` | IN | [S.O. 3467(E), 16 July 2018, Maximum safe axle weight (Motor Vehicles Act 1988, s. 58)](https://www.acma.in/uploads/ciculer-attachement/FinalNotification_AxleLoad-CVs.pdf) | Ministry of Road Transport and Highways, Gazette of India No. 2696 | open_licence | hash_only | `4962fcb5eb25…` | 2026-12-22 · 200 | pilot |
| `UK-RVAWR-1998-S2` | UK | [The Road Vehicles (Authorised Weight) Regulations 1998, Schedule 2 (combinations)](https://www.legislation.gov.uk/uksi/1998/3111/schedule/2) | UK Statutory Instruments 1998 No. 3111 | open_licence | hash_only | `913318c2645b…` | 2026-12-22 · 200 | pilot |
| `UK-RVAWR-1998-S3` | UK | [The Road Vehicles (Authorised Weight) Regulations 1998, Schedule 3 (axles)](https://www.legislation.gov.uk/uksi/1998/3111/schedule/3) | UK Statutory Instruments 1998 No. 3111 | open_licence | hash_only | `9a1ca432497f…` | 2026-12-22 · 200 | pilot |
| `EU-DIR-96-53` | EU | [Council Directive 96/53/EC, Annex I (consolidated to 2019-08-14)](https://publications.europa.eu/resource/celex/01996L0053-20190814) | Council of the European Union | open_licence | hash_only | `437dc827f751…` | 2026-12-22 · 200 | pilot |
| `JP-VEHRESTR-1961` | JP | [車両制限令 (Vehicle Restriction Order), Cabinet Order 265 of 1961, art. 3](https://laws.e-gov.go.jp/law/336CO0000000265) | Cabinet of Japan (e-Gov) | open_licence | hash_only | `2748a8af3fee…` | 2026-12-22 · 200 | pilot |
| `AU-HVNL-MDL` | AU | [Heavy Vehicle (Mass, Dimension and Loading) National Regulation, Schedule 1](https://www.legislation.qld.gov.au/view/whole/html/inforce/current/sl-2013-0077) | Queensland Parliamentary Counsel (Heavy Vehicle National Law) | open_licence | hash_only | `ee0709adbc8a…` | 2026-12-22 · 200 | pilot |

Licence and access notes:

- `US-23CFR658-17`: US federal government work (17 U.S.C. 105).
- `US-24CFR3280`: US federal government work (17 U.S.C. 105). Applies to manufactured homes only; used because site-built model codes refuse automated reading.
- `CA-COMT-MOU-2026`: Free to read; no redistribution licence stated. Provinces may allow more; seasonal limits also apply.
- `IN-SO3467E-2018`: Gazette notification; reproduction permitted by Copyright Act 1957 s. 52(1)(q). Copy of the Gazette page hosted by an industry association; the ministry link returned a web page, not the PDF.
- `UK-RVAWR-1998-S2`: Open Government Licence v3.0.
- `UK-RVAWR-1998-S3`: Open Government Licence v3.0.
- `EU-DIR-96-53`: Commission Decision 2011/833/EU allows reuse with attribution. Consolidated text; limits apply to international traffic, and member states may allow more at home.
- `JP-VEHRESTR-1961`: Laws are outside copyright (Japan Copyright Act art. 13); e-Gov terms allow reuse.
- `AU-HVNL-MDL`: Queensland legislation site licenses content under CC BY 4.0. National law; Western Australia and the Northern Territory do not apply it.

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

- `US-40CFR141`: `f0a2f90b40128050bb70f6531fce1dafc961c06c2d58b132a4b4ff03d3186afc`
- `CA-HC-GCDWQ`: `2241e7118786a1b7451e5ff1b71b36412b794a1220d1de442624eb002a20ec63`
- `IN-IS10500-2012`: `64260e66cbc1b44f7263ab9373dfb8064e81d12b1a280d24064f77675e77a80e`
- `IN-CPHEEO-WS-2024-A`: `5e476f3bcd2e30d1db09121f425a845a9b2b018048a659a23cf7582b45c01279`
- `UK-WSWQR-2016`: `10177e95758882b2f05b166cf642e8adb45860826b3ffc2b60733e99a1520655`
- `EU-DWD-2020-2184`: `49c37c623efc99e1afbcffa7a5679df200cdec860838768a819bba6be76db345`
- `JP-MHLW-WQS-2003`: `d6541591d74fcd77141706f6a42acce1a9d13ed049310086df2116436cf5a3ba`
- `US-TX-16TAC-25-51`: `4b330aafa87828644edd90ddeab7153478380c0f72b7530c60d51b87a0083124`
- `IN-CERC-IEGC-2023`: `65d15233dd34ecf4d5bc5a898e47034d0349e7c59404de258cc062633fba2e25`
- `UK-ESQCR-2002`: `fd008af14b5a1d88b3a1279ce8b5d4ab130b592e2118aae107576fbbe3b264fc`
- `EU-RFG-2016-631`: `e53464d1815c41a1998fcde58462270102cfdff0f6bcc05708817278e3eece9f`
- `JP-EBA-ORD-1995`: `705110f4e3eedaa9437179cb23895aa7a36ab9007385a41707a3c549d1801665`
- `AU-VIC-EDCOP-V3`: `c3825c92ea60f0488cc2169239defb4a7bf76a8c7417a367af808f4bea0f3186`
- `US-DOJ-ADA-2010`: `a2f0dc7adef43a4ace25e5f2792b7ab83a828e56d101f2ed84cbd40c77727554`
- `CA-NRC-NBC-2020`: `77c5b044fa90817d852eb5382eb7890179753125b11a9dbf7299609ee256b1a0`
- `IN-MBBL-2016`: `29f29ed05ebb5ecb7948950d3d907c98165022b686f9433d1af8ff1c5e9420bf`
- `UK-ADK-2013`: `134e7b07b0730474efd6b5b65ce0bc7a9cf5db05bfa8491588b7884d42c10e51`
- `JP-BSL-ORDER-1950`: `fd7529f10e1b9c1d7cdc24946f3f27d1ba4c5d2f9053ab5e6871d7e13c744b9c`
- `AU-ABCB-NCC-2022`: `960aaa9668783370a169e886bf10ee65032ce40e91081eb374ed384de9e8176d`
- `US-40CFR141-61`: `1c1a776da13428c9a648ed8282c6e280ffa21a3ffb4f0260c4966c10a075ebc3`
- `US-40CFR141-80`: `1e7873f5d37ceebac80ab4cbb1a5ab52f87b7a7adc97c5a8ca4050a19ac7f967`
- `US-29CFR1910-95`: `b9df7e7beab1d2dbe3e39ec7c91b43c4bc3a056abea152c6b0c5f5c7e5a565d9`
- `US-23CFR658-17`: `6e7e07c466dd014eec4c9bf532334fb226035cfb36bdc9fe5f8acab66a41d436`
- `US-24CFR3280`: `52e53307acaf26ec4fc8f2fb9ace7bc547a9c4112d6748b7666f2e19dfc590aa`
- `CA-COHSR-SOR-86-304`: `6ecf69a55348c9de77a5604e72dec42c63a859727894c44a2b63f611d971a0ef`
- `CA-COMT-MOU-2026`: `3a5852ec19e8d9d9b3253e1f08f45f75994de5e0e6b241bfd364a9d02daaae2c`
- `IN-SO3467E-2018`: `4962fcb5eb257289d8e3a254d475d29cc5fadeb5829f8dacceee3f1bc9b752fb`
- `UK-CNWR-2005`: `bf3bf965ef095edb4007f1731dcd82cfb98414c0a8e256880ab4e6c8a9346d85`
- `UK-RVAWR-1998-S2`: `913318c2645b85dbed015d58e31a5170244cf7da2e4c57382a77feaf18c20a7a`
- `UK-RVAWR-1998-S3`: `9a1ca432497fef966029f293a70cd0a778b7c30a79a952fb60e0257acede1ded`
- `UK-ADM2-2024`: `0e5d4dee25b341f4e80a99a40a6b36bb1a0251926867aa17e9f71e5b12a1046c`
- `EU-DIR-2003-10`: `9eace5e7139686cb9e85e213c7130eb6d602dc18db7849f52a3eb20520ef7896`
- `EU-DIR-96-53`: `437dc827f75115a047cc1448f76e5e61104a95b9ff512995ca15e2a7cff31063`
- `JP-VEHRESTR-1961`: `2748a8af3fee9e0f968e6126077a88db57b5ebac8331b4fcb3e32e550ca32b66`
- `JP-BARRIERFREE-2006`: `6ac7f09b7e786570f2cdc7b918e4d382c859c12553792736bb596a266f347842`
- `JP-OSH-ORD-1972`: `a0a1b8d118122e5d94c26b40c6c7693824efa0790b9121ff56ceab4e58f68735`
- `AU-NCC-2022-HP-10-3`: `39bb90579342834f4fb2a836c6be00036d41928358711e8bcc49c558b6159598`
- `AU-NCC-2022-HP-11-3`: `b41fa290bc5f9e843d6969db6d2d4347f99fdfb26294f3e6cfc50c6518092be7`
- `AU-QLD-WHSR-2011`: `faf7c581df383f0e032a4a67d3be0e1e0fe3e121d003322c7396e5abb06f95bf`
- `AU-HVNL-MDL`: `ee0709adbc8a0f8f7bce3363758023c6c82db2f2eb7a63af99937007161a1d70`
