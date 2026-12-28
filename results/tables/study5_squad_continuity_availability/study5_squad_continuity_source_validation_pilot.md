# Study 5 — Squad continuity source validation pilot (Task 29B)

Audit date: 2026-12-28.

## Result

The pilot validated one permitted player-level sample from StatsBomb Open Data: the 2023 NWSL match Kansas City Current 2–0 NJ/NY Gotham FC on 30 April 2023 (StatsBomb match 3881512). This exact fixture is present in the local NWSL candidate archive with the same date, teams and 2–0 score. The sample contains 39 player rows across the two lineups: 22 starters, 30 players with recorded pitch-position intervals, and 9 listed players with no recorded playing interval. The local result provider uses team IDs 13 and 5, while StatsBomb uses 5106 and 763, so even this exact match needs a team-ID crosswalk.

StatsBomb lineup records expose player ID, player name/nickname, team ID/name, lineup membership, position intervals, and start/end reasons. The pilot CSV derives `appeared`, `started`, and minutes from those intervals. The retained lineup sample SHA-256 is `7026e7416d1a9f0c13bf54edbeeb3bbcb29a557f2b44d59a5a129dcf2aa40e75`. Minutes are clock-derived from the listed intervals and the match’s 93:08 final event clock; they are not an independent official minutes field. The pilot therefore validates useful schema and joinability for one fixture, not season completeness or two-season identity continuity.

## Seasonal coverage and source decisions

### NWSL / nwslR

The local results include consecutive complete NWSL cycles 2022 and 2023 (also 2024). The current nwslR package and associated nwsldata GitHub repositories are publicly reachable. Documentation describes player-match and player-season tables, plus player/team/match ID tables from 2016 onward, and says the associated repository holds automated data releases. The package repository is MIT licensed, but that does not clearly establish rights for the underlying scraped player data or the league/provider source. No data-specific permission statement was verified. I therefore did not download nwslR player rows; the two-season span is documented source coverage, not verified per-match completeness.

StatsBomb’s official release states that its 2023 NWSL season is complete, and its repository exposes match lineups/events with research-use attribution requirements. Its catalog does not provide an NWSL 2022 season, so it cannot validate two consecutive NWSL seasons. One 2023 game was acquired under the stated research-use scope; the event payload was removed after deriving the small player-match sample. Do not treat the sample as representative of league-wide coverage.

**Recommendation:** proceed with nwslR only after confirming the player-data rights and snapshot/release access. If cleared, validate a handful of fixtures in each of 2022 and 2023 against the existing result archive before measuring anything. StatsBomb is suitable as a limited 2023 schema/fixture validation source, not a continuity panel.

### Damallsvenskan / FBref and worldfootballR

The local results include consecutive complete cycles 2023 and 2024. FBref public page evidence for both seasons includes individual appearances, starts and minutes for FC Rosengård players. For example, the indexed 2023 Rosengård table reports Caroline Seger at 10 appearances, 6 starts and 596 minutes; its 2024 table reports 22 appearances, 21 starts and 1,654 minutes. The same FBref player URL ID (`c15ecf4d`) is present across the season evidence, and Rosengård’s squad page uses `a2c4c17a`. These observations show that the fields and a within-FBref player key exist for these seasons; they are not acquired pilot records and do not establish completeness for all players.

Current Sports Reference data-use terms allow reuse of individual-page data with attribution in general but restrict use of its data to support machine-learning methods used to predict/classify/score without permission. Since Study 5 is a football prediction study, I did not download or retain FBref player records. worldfootballR is code for accessing provider data; its code license does not override FBref’s source-data terms. No other permitted historical Damallsvenskan player-statistics source with comparable 2023/24 coverage was verified here.

**Recommendation:** do not proceed with FBref-derived player records for Study 5 unless Sports Reference/provider permission explicitly covers predictive research. Search for a permitted Swedish federation/league/club source or obtain a licensed extract. FC Rosengård is an especially tractable test case once rights are cleared because public page evidence demonstrates player-minute fields across both local-result seasons.

## Retrospective and prediction-date feasibility

A retrospective season comparison is technically plausible for NWSL if nwslR permissions and match completeness are confirmed, and for Rosengård/Damallsvenskan if a permitted player-season source is found. Starting XI continuity needs player-match records with a starter indicator; minutes-weighted measures additionally need comparable player minutes. Transfer or formal squad membership requires effective-dated registrations, not merely a match appearance.

A prediction-date metric must use only previous-season information or player observations accrued strictly before the prediction fixture. Final-season totals, later registrations and future lineups would leak future information. The pilot did not calculate a retention, continuity or turnover metric.

## Pilot files and schema

- `pilot_player_match_sample.csv`: one match, 39 rows. Key fields: `match_id`, `competition`, `season`, `match_date`, `team_id`, `team_name`, `player_id`, `player_name`, `listed_in_lineup`, `appeared`, `started`, `minutes_played`.
- `statsbomb_nwsl_2023_lineup_sample_3881512.json`: one original two-team StatsBomb lineup file (about 21 KB), retained for provenance.
- `pilot_season_coverage_summary.csv`: selected consecutive seasons and coverage/use decisions.
- `pilot_identity_reconciliation_requirements.csv`: identifiers, observed namespaces and unresolved joins.

## Identity and quality issues

Keep source-native identifiers and names. The StatsBomb-to-local NWSL team crosswalk is required (`5106` KC Current ↔ local `13`; `763` NJ/NY Gotham ↔ local `5`). Player IDs were not matched across StatsBomb and nwslR, and no player-level IDs exist in the local result archive. For Damallsvenskan, FBref’s player URL ID is distinct from provider IDs, and the team history needs aliases for Malmö FF Dam/FC Rosengård/Rosengård. A current name match cannot substitute for dated player-team spells. The one-game lineup data also distinguish “listed” from “appeared”; unused bench players have a player ID but no position interval.

## Limits

Only one StatsBomb match was acquired. No NWSL 2022 player rows were acquired, no complete Damallsvenskan player table was downloaded, and no cross-source player identity was confirmed. The FBref season observations above come from publicly indexed page evidence and are cited for availability/rights assessment only; they are excluded from the pilot dataset because the present Study 5 predictive use is not permitted absent express permission. NWSL/nwslR underlying-data rights remain unresolved. No bulk acquisition, final continuity metric, model fit, competition selection or protocol freeze occurred.

## Sources

- [nwslR package documentation](https://github.com/nwslR/nwslR/) and [associated automated data releases](https://github.com/nwslR/nwsldata)
- [StatsBomb Open Data terms and file layout](https://github.com/hudl/open-data)
- [StatsBomb complete 2023 NWSL release statement](https://www.hudl.com/blog/statsbomb-free-womens-data-wsl-ligaf-bundesliga-seriea-nwsl)
- [Sports Reference Terms of Use](https://static.fbref.com/termsofuse.html), [Data Use policy](https://www.sports-reference.com/data_use.html), and [bot traffic policy](https://static.pfref.com/bot-traffic.html)
- [FBref 2023 Rosengård player table](https://fbref.com/en/squads/a2c4c17a/2023/Rosengard-Stats)
- [FBref 2024 Rosengård player table](https://fbref.com/en/squads/a2c4c17a/2024/c187/Rosengard-Stats-Damallsvenskan)
- [Caroline Seger FBref player page](https://fbref.com/en/players/c15ecf4d/Caroline-Seger)
