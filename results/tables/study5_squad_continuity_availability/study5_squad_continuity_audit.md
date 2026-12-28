# Study 5 — Squad continuity data availability audit

## Scope and evidence standard

This audit reuses the 38 Task 28 competition IDs and the prior availability ledger. Its season matrix has 221 represented competition-cycle rows: 180 men and 41 women, including the WSL cycle marked incomplete/unverified in Task 28. Existing local files were inspected through the Study 3/4 source manifests and women's source inventory. A source is called **verified local** only when a corresponding player-level file is present; none was found. Public source descriptions and examples are separately labelled from complete competition-season coverage. No player data were downloaded and no continuity metrics were calculated.

## Findings

### Men

The local Study 1–4 match archives have broad recent result coverage but do not contain player appearances, minutes, starting lineups, historical squad lists or dated player transfers. For top European leagues, worldfootballR/FBref documents seasonal player and playing-time tables and player match logs, but its exact 38-competition season coverage and current permitted access need row-level verification. StatsBomb’s catalog provides some match lineups/events, but male seasons are often selected match samples; a season appearing in its catalog must not be interpreted as a full schedule. The Hugging Face mirror of the European Soccer database offers starting XI fields and player IDs for 2008–16, with little direct overlap with the current Study 5 result cycles and no reliable minutes panel.

### Women

The local women archives (EWF, nwslR match results, FBref-derived worldfootballR results, HF fixtures and StatsBomb match indexes) are result-level. EWF’s “appearances” are team-match rows, not player appearances. StatsBomb’s public 2026 release states full 2023/24 WSL, Liga F, Frauen-Bundesliga and Serie A Women plus 2023 NWSL coverage; local indexes exist for these releases, but the indexes themselves have no lineup or player-minute rows. This produces promising lineup-source/result overlap for NWSL 2023 and WSL 2023/24, with additional NWSL match-stat coverage documented by nwslR from 2016 onward. Exact per-match completeness and usable IDs still require a small validation step.

**Damallsvenskan and FC Rosengård:** local match results cover 2020–25, and the women’s worldfootballR archive overlaps 2020–22 but remains results-only. Public FBref evidence includes a 2017 Rosengård player table with appearances, starts and minutes, plus Damallsvenskan season table examples for 2020 and 2022. This makes Sweden a strong candidate for a focused player-season source check, not a verified full historical panel. StatsBomb has no Damallsvenskan season in the catalog reviewed. Rosengård identity work should retain historical “Malmö FF Dam”, “FC Rosengård” and “Rosengård” labels, map club/provider identifiers, and separately reconcile player IDs and season dates.

## Metric feasibility and leakage boundary

- **Squad retention:** retrospectively feasible as overlap of observed player-team-season sets where seasonal rosters or appearances exist. Appearance lists are a lower bound on registered membership. A prospective value may use only a prior-season roster known at that prediction date.
- **Minutes-weighted retention:** needs comparable player-team minutes. It can use prior completed seasons or minutes accrued strictly before the prediction date. Final current-season totals would leak future information.
- **Starting XI continuity:** feasible on fixtures with matched player-level starter records. A prediction-date calculation must exclude same-day and future lineups.
- **Player turnover:** observed entry/exit between seasonal appearance sets is possible where coverage is consistent. Calling that a transfer requires dated, permitted transfer/registration records; announcement dates and transfer dates are not necessarily registration-effective dates.

These are availability assessments, not model-estimability claims. No arbitrary player-match threshold is imposed. Promotees, relegated teams, newly formed sides and competition format changes can create genuine cold starts or change the denominator. Off-season gaps mean a short calendar window may contain no recent player observations even if the previous season has good coverage.

## Identity and joins

A usable panel needs a fixture crosswalk (date, competition, home/away IDs), team crosswalk (provider ID, historical names, rebrands and promoted teams), and player crosswalk (provider player IDs, URL IDs, name variants and transfers). Keep source-native IDs and names alongside mapped IDs; do not merge on names alone. StatsBomb IDs, FBref player URLs, nwslR/NWSL IDs, and HF UUIDs are distinct namespaces. Player-team membership must be time-indexed; a current team label cannot safely identify a historical club spell.

## Recommended next steps for Study 5

1. Start with a narrow source-quality check for **NWSL** player-match minutes/starts and exact fixture overlap; nwslR is the best-documented women’s panel candidate.
2. Check FBref season minutes/starts and match-lineup access for **Damallsvenskan 2017–22**, explicitly resolving FC Rosengård’s historical team labels and joining to the local 2020–22 match results.
3. Use already-local StatsBomb indexes to identify the smallest relevant match-file scope, then verify actual lineup/event coverage and licensing before any later acquisition. Do not treat male catalog season presence as full coverage.
4. Review official league/club registration archives for dated membership, especially Sweden; only pursue transfer records through permitted or licensed access.
5. Keep men’s and women’s availability panels separate. Use the coverage matrix’s exact cycle rows and retain source-specific completeness flags before forming any common evaluation fixture set.

## Limitations

Public evidence verifies source families and selected examples, not a complete player-by-player census over all 38 competitions. StatsBomb season catalog entries do not all have full match coverage; the official women’s release is stronger evidence for its named full seasons. worldfootballR_data is an archived results repository and is not the player data source itself. Provider rights can differ from package-code licenses. Transfermarkt’s terms restrict automated scraping. Hugging Face dataset cards may describe intended coverage without proving row-level completeness. No continuity metric, acquisition, model, final competition selection or protocol decision is included.

## Source references

- [StatsBomb Open Data repository and use instructions](https://github.com/hudl/open-data)
- [StatsBomb 2026 women’s data release](https://www.hudl.com/blog/statsbomb-free-womens-data-wsl-ligaf-bundesliga-seriea-nwsl)
- [StatsBomb competition index](https://raw.githubusercontent.com/hudl/open-data/master/data/competitions.json)
- [worldfootballR FBref extraction vignette](https://jaseziv.github.io/worldfootballR/articles/extract-fbref-data.html) and [archived worldfootballR_data repository](https://github.com/JaseZiv/worldfootballR_data)
- [FBref 2017 Rosengård player season page](https://fbref.com/en/squads/a2c4c17a/2017/c187/Rosengard-Stats-Damallsvenskan)
- [nwslR data source and loaders](https://github.com/nwslR/nwslR/)
- [EWF database and license](https://github.com/probjects/ewf-database)
- [Hugging Face European Soccer mirror](https://huggingface.co/datasets/julien-c/kaggle-hugomathien-soccer/blob/382634db4463655bb9d63be7bda90abf8f960f76/README.md)
- [Gamblistics sport-statistics dataset](https://huggingface.co/datasets/gamblistics-lab/sport-statistics/tree/main)
- [Transfermarkt terms](https://www.transfermarkt.us/intern/anb)
