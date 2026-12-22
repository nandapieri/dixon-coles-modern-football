# Women's domestic football data sources

Audit date: 2026-12-22. Search and local snapshot inspection completed for the eleven requested candidate competitions. Data source availability is not a selection decision.

## Sources located

| Source | Coverage and use | Provenance, version and rights |
|---|---|---|
| [eatpizzanot soccer dataset](https://huggingface.co/datasets/eatpizzanot/soccer-dataset) | Existing local `fixtures.parquet`, `teams.parquet`, and `leagues.parquet` snapshot was extracted. Only two domestic women’s catalogue entries were confidently confirmed for this audit: Spain `Primera División Femenina` (provider league ID 142) and Sweden `Damallsvenskan` (ID 549). Generic names such as `Super League` were excluded. | Snapshot recorded by Study 3 at revision `f0cbe86bee3f28cc4b803f735a5287968741c471`, retrieved 2026-12-15. Publisher declares CC BY 4.0 for compilation; attribute upstream providers and verify underlying rights. SHA-256 values are in the audit manifest. Feed combines API-Football and Football-Data, so it is not independent confirmation of those records. |
| [English Women's Football Database](https://github.com/probjects/ewf-database) | WSL and lower English tiers, with match-level dates, IDs, home/away sides, scores, and season identifiers. Repository says observations are cross-referenced and checks its match scores against standings. Particularly strong candidate for six or more WSL cycles. | CSV repository; CC BY-SA 4.0, attribution and share-alike. Mutable main branch: pin a Git commit and checksum at retrieval before use. |
| [StatsBomb Open Data](https://github.com/statsbomb/open-data) and [release announcement](https://www.hudl.com/blog/statsbomb-free-womens-data-wsl-ligaf-bundesliga-seriea-nwsl) | Complete 2023 NWSL plus 2023/24 WSL, Serie A Women, Frauen-Bundesliga and Liga F event data (771 matches total per announcement). Match IDs and event data can support score checks for one cycle in those five leagues. | Public repository release announced 2026-05-27. Repository terms apply; preserve exact commit and match JSON checksums. Event-level data does not supply the six-cycle history required by itself. |
| [nwslR](https://github.com/nwslR/nwslR) / nwsldata | NWSL match IDs and information from 2016-present; useful as a second public NWSL discovery path. | Frequently updated, so pin a release/commit and record retrieval/hash. Review repository licence and underlying league data terms. |
| Official league and federation schedules/results | Necessary for independent fixture completeness checks, calendar and format definitions, administrative outcomes, and rescheduled fixtures. | Web archives are not a uniform bulk source. Preserve matchday schedules or official season matrices with retrieval URL/date and document access conditions. |

## Candidate-source map

| Competition | Source paths located | Main unresolved issue |
|---|---|---|
| Spain — Liga F | Existing HF snapshot; StatsBomb 2023/24; official RFEF/Liga F records | Six-cycle source history and independently verified fixture counts. |
| England — WSL | EWF database; HF snapshot; StatsBomb 2023/24 | EWF is strongest broad history; reconcile its competition/tier boundary and all final scores to official season schedules. |
| France — Première Ligue | HF snapshot and official federation records | No equally strong open six-cycle match CSV established in this audit. Competition naming/format changes need explicit season mapping. |
| Germany — Frauen-Bundesliga | HF snapshot; StatsBomb 2023/24; official DFB records | Six-cycle history and restructuring/club identity reconciliation. |
| Italy — Serie A Femminile | HF snapshot; StatsBomb 2023/24; official FIGC records | Historical coverage and transitions between calendar/format structures. |
| USA — NWSL | HF snapshot; nwslR/nwsldata; StatsBomb 2023; official NWSL | Expansion, pandemic format, playoffs, and single-table regular season vs postseason must be separated. |
| Brazil — Brasileirão Feminino | HF snapshot; official CBF results | Confirm exact provider league IDs, round-robin plus knockout boundary, and historic coverage. |
| Sweden — Damallsvenskan | HF snapshot; federation records | Six-cycle history and no independent bulk results source confirmed. Calendar-year seasons. |
| Norway — Toppserien | HF snapshot; federation records | Six-cycle history; playoff/relegation format and league expansion/restructuring. |
| Australia — A-League Women | HF snapshot; official A-League records | Calendar crosses years; regular season, finals and historical COVID disruptions must be separated. |
| Japan — WE League | HF snapshot; official WE League results | League began 2021; at most five completed full cycles by 2026-12-22 depending on season convention. Cannot supply six completed cycles. |

The provider inventory and source-cycle counts are generated separately. In this local snapshot the other nine initial candidates were not found as confirmed women's league entries; this is a source coverage limitation, not evidence that no data exists elsewhere. No page's claim of “all matches” or “complete season” is treated as independent fixture verification. Dates and goals need cross-source checks, where an independent provider exists. For potentially redistributable outputs, retain only the data fields permitted by the source terms and do not assume public visibility grants bulk redistribution rights.
