"""Descriptive scoring profiles for the Task 10 match sample."""
from pathlib import Path

import pandas as pd

from .audit import REQUIRED, missing, sha256, validate_records
from .prepare import COLUMNS, FIELD_NAMES, FIXTURE_KEY, GOALS, SOURCE_KEY, chronological

START = pd.Timestamp('2020-07-01')
END = pd.Timestamp('2026-07-01')
PRETEST = pd.Timestamp('2025-07-01')
ORIGINAL = ('E0', 'SP1', 'D1', 'I1', 'F1')
LEAGUES = {
    'B1': ('Belgium', 'Belgian Pro League'),
    'D1': ('Germany', 'Bundesliga'),
    'D2': ('Germany', '2. Bundesliga'),
    'E0': ('England', 'Premier League'),
    'E1': ('England', 'Championship'),
    'E2': ('England', 'League One'),
    'E3': ('England', 'League Two'),
    'EC': ('England', 'National League'),
    'F1': ('France', 'Ligue 1'),
    'F2': ('France', 'Ligue 2'),
    'G1': ('Greece', 'Greek Super League'),
    'I1': ('Italy', 'Serie A'),
    'I2': ('Italy', 'Serie B'),
    'N1': ('Netherlands', 'Eredivisie'),
    'P1': ('Portugal', 'Primeira Liga'),
    'SC0': ('Scotland', 'Scottish Premiership'),
    'SC1': ('Scotland', 'Scottish Championship'),
    'SC2': ('Scotland', 'Scottish League One'),
    'SC3': ('Scotland', 'Scottish League Two'),
    'SP1': ('Spain', 'La Liga'),
    'SP2': ('Spain', 'Segunda División'),
    'T1': ('Turkey', 'Süper Lig'),
    'ARG': ('Argentina', 'Argentina Primera División'),
}
ARG_FILE = 'ARG.csv'
ARG_FIELDS = dict(zip(REQUIRED, ('League', 'Date', 'Home', 'Away', 'HG', 'AG', 'Res')))
# Source dates, including overnight timestamps recorded on the next date.
# Both halves of 2025 and 2026 share a source season and competition label.
ARG_TOURNAMENTS = {
    '2020': [('Copa De La Liga Profesional', '2020 Copa Diego Maradona', '2020-10-30', '2021-01-18')],
    '2021': [('Copa De La Liga Profesional', '2021 Copa de la Liga', '2021-02-12', '2021-06-04'),
             ('Liga Profesional', '2021 Liga Profesional', '2021-07-16', '2021-12-13')],
    '2022': [('Copa De La Liga Profesional', '2022 Copa de la Liga', '2022-02-10', '2022-05-22'),
             ('Liga Profesional', '2022 Liga Profesional', '2022-06-04', '2022-10-26')],
    '2023': [('Liga Profesional', '2023 Liga Profesional', '2023-01-27', '2023-07-31'),
             ('Copa De La Liga Profesional', '2023 Copa de la Liga', '2023-08-17', '2023-12-17')],
    '2024': [('Copa De La Liga Profesional', '2024 Copa de la Liga', '2024-01-25', '2024-05-05'),
             ('Liga Profesional', '2024 Liga Profesional', '2024-05-10', '2024-12-17')],
    '2025': [('Liga Profesional', '2025 Apertura', '2025-01-23', '2025-06-01'),
             ('Liga Profesional', '2025 Clausura', '2025-07-11', '2025-12-14')],
    '2026': [('Liga Profesional', '2026 Apertura', '2026-01-22', '2026-05-24')],
}
SCORES = ('0_0', '1_0', '0_1', '1_1')
COUNTS = ('goalless', 'under_2_5', 'draw', *(f'score_{s}' for s in SCORES), 'dc_low_score')


def standardize(raw, *, path, digest, sheet, league, season):
    """Reuse the original audit's field, date, goal and result validation."""
    validation = validate_records(raw)
    keep = (validation['valid_completed'] & raw.HomeTeam.ne(raw.AwayTeam))
    frame = raw.loc[keep, list(REQUIRED)].rename(columns=FIELD_NAMES).copy()
    frame['date'] = validation['dates'].loc[keep]
    for goal in GOALS:
        frame[goal] = pd.to_numeric(frame[goal]).astype('int64')
    frame['season'] = season
    frame['league'] = league
    frame['source_file'] = path.name
    frame['source_sheet'] = sheet
    frame['source_row'] = frame.index + 2
    frame['source_sha256'] = digest
    frame['country'], frame['competition'] = LEAGUES[league]
    frame['source_season'] = season
    columns = [*COLUMNS, 'country', 'competition', 'source_season']
    return frame[columns], list(raw.index[~keep] + 2)


def read_argentina(path):
    """Validate the entire source, then assign verified tournaments in scope."""
    digest = sha256(path)
    fields = ['Country', 'Season', *ARG_FIELDS.values()]
    source = pd.read_csv(path, encoding='utf-8-sig', usecols=fields,
                         dtype=str, keep_default_na=False)
    if (not source.Country.str.strip().eq('Argentina').all()
            or not source.League.str.strip().isin(
                {'Liga Profesional', 'Copa De La Liga Profesional'}).all()
            or missing(source.Season).any()):
        raise ValueError('Unexpected Argentine source metadata')
    raw = source.rename(columns={value: key for key, value in ARG_FIELDS.items()})
    frame, rejected = standardize(raw, path=path, digest=digest, sheet='CSV',
                                  league='ARG', season='')
    if rejected or frame.duplicated(FIXTURE_KEY).any():
        raise ValueError(f'Argentine records require review. Invalid rows: {rejected}')
    file_summary = dict(rows=len(frame), first_date=frame.date.min(),
                        last_date=frame.date.max(), sha256=digest)
    frame['source_season'] = source.Season
    frame = frame.loc[frame.date.ge(START) & frame.date.lt(END)].copy()
    for year, tournaments in ARG_TOURNAMENTS.items():
        for division, tournament, first, last in tournaments:
            select = (frame.source_season.eq(year) & frame.division.str.strip().eq(division)
                      & frame.date.between(first, last))
            if not select.any() or frame.loc[select, 'season'].ne('').any():
                raise ValueError(f'Missing or overlapping tournament: {tournament}')
            frame.loc[select, 'season'] = tournament
    if frame.season.eq('').any() or sha256(path) != digest:
        raise ValueError('Unmapped Argentine rows or source changed while reading')
    return frame, file_summary


def load_extended_matches(root: Path):
    """Read the six historical workbooks and the separately validated CSV."""
    sources = root / 'data/raw'
    frames, exclusions = [], []
    expected = set(LEAGUES) - {'ARG'}
    for year in range(2020, 2026):
        season = f'{year}/{(year + 1) % 100:02d}'
        path = sources / f'all-euro-data-{year}-{year + 1}.xlsx'
        digest = sha256(path)
        with pd.ExcelFile(path, engine='openpyxl') as book:
            if set(book.sheet_names) != expected:
                raise ValueError(f'Unexpected worksheets in {path.name}')
            for code in sorted(expected):
                raw = book.parse(code, usecols=list(REQUIRED), dtype=object, keep_default_na=False)
                if (~missing(raw.Div) & raw.Div.ne(code)).any():
                    raise ValueError(f'Division mismatch in {path.name}/{code}')
                frame, rejected = standardize(raw, path=path, digest=digest, sheet=code,
                                              league=code, season=season)
                if frame.empty or not frame.date.between(START, END, inclusive='left').all():
                    raise ValueError(f'Missing or out-of-period matches in {path.name}/{code}')
                frames.append(frame)
                exclusions.extend((path.name, code, row) for row in rejected)
        if sha256(path) != digest:
            raise ValueError(f'{path.name} changed while reading')
    argentina, arg_summary = read_argentina(sources / ARG_FILE)
    matches = chronological(pd.concat([*frames, argentina], ignore_index=True))
    for key in (FIXTURE_KEY, SOURCE_KEY):
        if matches.duplicated(key).any():
            raise ValueError(f'Duplicate match key: {key}')
    return matches, exclusions, arg_summary


def scoring_profiles(matches, by_season=False):
    """Summarize match-weighted frequencies and sample SD of total goals."""
    home, away = (matches[name] for name in GOALS)
    total = home + away
    flags = {'goalless': total.eq(0), 'under_2_5': total.lt(3), 'draw': home.eq(away)}
    for score in SCORES:
        h, a = map(int, score.split('_'))
        flags[f'score_{score}'] = home.eq(h) & away.eq(a)
    flags['dc_low_score'] = home.le(1) & away.le(1)
    keys = ['country', 'league', 'competition']
    if by_season:
        keys.extend(['season', 'source_season'])
    groups = matches.assign(total_goals=total, **flags).groupby(keys, sort=True)
    stats = groups.agg(
        n_matches=('date', 'size'), first_date=('date', 'min'), last_date=('date', 'max'),
        n_periods=('season', 'nunique'), avg_total_goals=('total_goals', 'mean'),
        avg_home_goals=(GOALS[0], 'mean'), avg_away_goals=(GOALS[1], 'mean'),
        sd_total_goals=('total_goals', 'std'),
        **{f'{name}_count': (name, 'sum') for name in COUNTS},
    )
    for name in COUNTS:
        stats[f'{name}_pct'] = 100 * stats[f'{name}_count'] / stats.n_matches
    if not by_season:
        stats['goals_rank'] = stats.avg_total_goals.rank(method='min').astype(int)
        stats['dc_rank'] = stats.dc_low_score_pct.rank(method='min', ascending=False).astype(int)
    return stats.reset_index()


def candidate_leagues(pretest):
    """Select six European contrasts plus Argentina from the pre-test summary."""
    if not pretest.last_date.lt(PRETEST).all():
        raise ValueError('Candidate selection requires pre-test dates')
    eligible = pretest.loc[
        ~pretest.league.isin((*ORIGINAL, 'ARG'))
        & pretest.n_matches.ge(800) & pretest.n_periods.eq(5)
    ].sort_values(['dc_low_score_pct', 'league'])
    if len(eligible) < 6:
        raise ValueError('Insufficient eligible competitions for six contrasts')
    middle = eligible.iloc[2:-2].copy()
    middle['distance'] = (middle.dc_low_score_pct - eligible.dc_low_score_pct.median()).abs()
    groups = (
        ('High', eligible.tail(2).iloc[::-1], 'Among the two highest eligible frequencies'),
        ('Intermediate', middle.sort_values(['distance', 'league']).head(2),
         'Near the eligible median frequency'),
        ('Low', eligible.head(2), 'Among the two lowest eligible frequencies'),
        ('Argentina', pretest.loc[pretest.league.eq('ARG')],
         'Multi-year top-flight coverage and a distinct tournament calendar'),
    )
    return pd.concat(
        [rows.assign(selection_group=group, rationale=reason) for group, rows, reason in groups],
        ignore_index=True,
    ).drop(columns='distance')


def run_scoring_profiles(root: Path):
    """Generate the extended dataset and the four standalone tables."""
    matches, exclusions, arg_summary = load_extended_matches(root)
    pretest_matches = matches.loc[matches.date.lt(PRETEST)]
    historical = scoring_profiles(matches)
    pretest = scoring_profiles(pretest_matches)
    seasons = pd.concat([
        scoring_profiles(sample, by_season=True).assign(profile=profile)
        for profile, sample in [('historical', matches), ('pretest', pretest_matches)]
    ], ignore_index=True)
    candidates = candidate_leagues(pretest)
    matches.to_csv(root / 'data/processed/matches_extended.csv', index=False, date_format='%Y-%m-%d')
    for name, frame in [('scoring_profiles_by_league', historical),
                        ('scoring_profiles_by_season', seasons),
                        ('scoring_profiles_pretest', pretest), ('candidate_leagues', candidates)]:
        frame.to_csv(root / 'results/tables' / f'{name}.csv', index=False, date_format='%Y-%m-%d')
    return historical, pretest, seasons, candidates, exclusions, arg_summary
