"""Task 22 data-only eligibility and pretest scoring profiles; never fits models."""
from __future__ import annotations
import re, unicodedata
from pathlib import Path
import sys
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from dixon_coles_modern.scoring_profiles import scoring_profiles

STAGING=ROOT/'data/processed/womens_matches_staging.csv'
CANDIDATES=ROOT/'data/processed/womens_matches_candidates.csv'
OUT=ROOT/'results/tables/womens_football_scoring_profiles'
FIG=ROOT/'results/figures/womens_football_scoring_profiles'
MEN=ROOT/'results/tables/international_scoring_profiles/international_scoring_profiles_pretest.csv'

CONFIG={
 'Spain — Liga F':dict(source='HF',competition='Primera División Femenina',cycles=['2020/21','2021/22','2022/23','2023/24','2024/25','2025/26'],stage='regular_candidate',country='Spain',code='ESP',expected={'2020/21':306,'2021/22':240,'2022/23':240,'2023/24':240,'2024/25':240,'2025/26':240},role='primary'),
 'England — WSL':dict(source='EWF',competition="Women's Super League",cycles=['2020-2021','2021-2022','2022-2023','2023-2024','2024-2025'],stage='regular_candidate',country='England',code='WSL',expected={c:132 for c in ['2020-2021','2021-2022','2022-2023','2023-2024','2024-2025']},role='primary'),
 'Sweden — Damallsvenskan':dict(source='HF',competition='Damallsvenskan',cycles=['2020','2021','2022','2023','2024','2025'],stage='regular_candidate',country='Sweden',code='SWE',expected={'2020':132,'2021':132,'2022':182,'2023':182,'2024':182,'2025':182},role='supplementary'),
 'USA — NWSL':dict(source='nwslR',competition='NWSL',cycles=['2021','2022','2023','2024'],stage='regular_candidate',country='United States',code='NWSL',expected={'2021':120,'2022':132,'2023':132,'2024':182},role='supplementary'),
 'Brazil — Brasileirão Feminino A1':dict(source='worldfootballR',competition='Brasileirão Feminino A1',cycles=['2019','2020','2021','2022'],stage='regular_season',country='Brazil',code='BRAW',expected={c:120 for c in ['2019','2020','2021','2022']},role='supplementary'),
 'Germany — Frauen-Bundesliga':dict(source='worldfootballR',competition='Frauen-Bundesliga',cycles=['2017','2018','2019','2020','2021','2022'],stage='regular_candidate',country='Germany',code='GERW',expected={c:132 for c in ['2017','2018','2019','2020','2021','2022']},role='supplementary'),
 'Norway — Toppserien':dict(source='worldfootballR',competition='Toppserien',cycles=['2017','2018','2019','2020','2021','2022'],stage={'2017':'regular_candidate','2018':'regular_candidate','2019':'regular_season','2020':'regular_season','2021':'regular_season','2022':'regular_season'},country='Norway',code='NORW',expected={'2017':132,'2018':132,'2019':132,'2020':90,'2021':90,'2022':90},role='supplementary'),
 'Australia — A-League Women':dict(source='worldfootballR',competition='A-League Women',cycles=['2019','2020','2021','2022'],stage='regular_season',country='Australia',code='AUSW',expected={'2019':54,'2020':54,'2021':54,'2022':70},role='supplementary'),
}


def period_map(n_cycles:int)->list[str]:
    if n_cycles not in (4,5,6): raise ValueError('only 4-, 5-, or 6-cycle partitions are assessed')
    return ['development']*(n_cycles-2)+['validation','test']


def connected_components(matches:pd.DataFrame)->int:
    adjacency={}
    for h,a in matches[['home_team','away_team']].itertuples(index=False,name=None):
        adjacency.setdefault(h,set()).add(a); adjacency.setdefault(a,set()).add(h)
    unseen=set(adjacency); count=0
    while unseen:
        count+=1; stack=[unseen.pop()]
        while stack:
            for nxt in adjacency[stack.pop()]:
                if nxt in unseen: unseen.remove(nxt); stack.append(nxt)
    return count


def selected_rows(staged:pd.DataFrame)->pd.DataFrame:
    pieces=[]
    for label,cfg in CONFIG.items():
        cycle_stage=staged.cycle.map(cfg['stage']) if isinstance(cfg['stage'],dict) else pd.Series(cfg['stage'],index=staged.index)
        x=staged[(staged.source==cfg['source'])&(staged.competition==cfg['competition'])&
                 staged.cycle.isin(cfg['cycles'])&staged.competition_stage.eq(cycle_stage)].copy()
        hg=pd.to_numeric(x.home_goals,errors='coerce'); ag=pd.to_numeric(x.away_goals,errors='coerce')
        if ((hg.notna()&((hg<0)|(hg.mod(1)!=0))).any() or (ag.notna()&((ag<0)|(ag.mod(1)!=0))).any()):
            raise ValueError(f'non-integer/negative candidate score in {label}')
        x=x[hg.notna()&ag.notna()].copy()
        # One WSL row is explicitly an awarded outcome, not a played 90-minute score.
        if label=='England — WSL': x=x[~x.reported_status.astype(str).str.contains('awarded',case=False,na=False)].copy()
        if label=='USA — NWSL':
            tm=pd.read_csv(ROOT/'data/raw/womens/nwsl_teams.csv',dtype={'external_team_id':str})
            names=tm.set_index('external_team_id').team_name.to_dict()
            x['home_team']=x.home_team_source_id.map(names).fillna(x.home_team)
            x['away_team']=x.away_team_source_id.map(names).fillna(x.away_team)
        x['candidate_competition']=label; x['country']=cfg['country']; x['competition_code']=cfg['code']; x['cohort_role']=cfg['role']
        x['candidate_cycle']=x.cycle; x['selection_source']=cfg['source']; x['selection_rationale']='pre-profile eligibility rule; regular-season completed scored result'
        x['date']=pd.to_datetime(x.date,errors='coerce').dt.strftime('%Y-%m-%d')
        pieces.append(x)
    out=pd.concat(pieces,ignore_index=True)
    out['home_goals']=pd.to_numeric(out.home_goals).astype(int); out['away_goals']=pd.to_numeric(out.away_goals).astype(int)
    out['candidate_period']=''
    for label,cfg in CONFIG.items():
        cycles=cfg['cycles']; mapping=dict(zip(cycles,period_map(len(cycles))))
        m=out.candidate_competition.eq(label); out.loc[m,'candidate_period']=out.loc[m,'candidate_cycle'].map(mapping)
    out['match_key']=out.source.astype(str)+'|'+out.source_match_id.astype(str)
    out['provider_match_id']=out.source_match_id.astype(str)
    return out.sort_values(['candidate_competition','candidate_cycle','date','source_match_id']).reset_index(drop=True)


def audit_candidates(candidates:pd.DataFrame)->pd.DataFrame:
    rows=[]
    for (comp,cyc),g in candidates.groupby(['candidate_competition','candidate_cycle'],sort=True):
        cfg=CONFIG[comp]; teams=set(g.home_team)|set(g.away_team)
        pairs=g[['home_team','away_team']].drop_duplicates()
        dup=int(g.duplicated(['date','home_team','away_team']).sum())
        appearances=pd.concat([g.home_team,g.away_team]).value_counts()
        pair_counts=g.assign(pair=g.apply(lambda r:tuple(sorted((r.home_team,r.away_team))),axis=1)).groupby('pair').size()
        row=dict(competition=comp,cycle=cyc,period=g.candidate_period.iloc[0],source=g.source.iloc[0],
                 expected_regular_fixtures=cfg['expected'][cyc],retained_matches=len(g),teams=len(teams),
                 directed_home_away_pairs=len(pairs),unique_undirected_pairs=len(pair_counts),pair_repetition_min=int(pair_counts.min()),pair_repetition_max=int(pair_counts.max()),
                 connected_components=connected_components(g),duplicate_fixtures=dup,
                 self_fixtures=int(g.home_team.eq(g.away_team).sum()),
                 invalid_dates=int(pd.to_datetime(g.date,errors='coerce').isna().sum()),
                 score_missing=int(g[['home_goals','away_goals']].isna().any(axis=1).sum()),
                 appearances_min=int(appearances.min()),appearances_max=int(appearances.max()),first_date=g.date.min(),last_date=g.date.max(),
                 distinct_home_teams=g.home_team.nunique(),distinct_away_teams=g.away_team.nunique())
        row['slot_difference_after_documented_exclusions']=row['expected_regular_fixtures']-row['retained_matches']
        rows.append(row)
    return pd.DataFrame(rows)


def profile_development(candidates:pd.DataFrame):
    dev=candidates[candidates.candidate_period.eq('development')].copy()
    dev['league']=dev.candidate_competition; dev['competition']=dev.candidate_competition; dev['season']=dev.candidate_cycle; dev['source_season']=dev.candidate_cycle
    dev['date']=pd.to_datetime(dev.date)
    dev['home_goals']=dev.home_goals.astype(int); dev['away_goals']=dev.away_goals.astype(int)
    dev['full_time_home_goals']=dev.home_goals; dev['full_time_away_goals']=dev.away_goals
    base=scoring_profiles(dev,by_season=False).drop(columns=['goals_rank','dc_rank'],errors='ignore')
    per=scoring_profiles(dev,by_season=True).drop(columns=['goals_rank','dc_rank'],errors='ignore')
    dev['home_win'] = dev.home_goals.gt(dev.away_goals)
    dev['away_win'] = dev.home_goals.lt(dev.away_goals)
    home=(dev.groupby('candidate_competition').agg(home_win_pct=('home_win',lambda z:100*z.mean()),
          away_win_pct=('away_win',lambda z:100*z.mean()),home_goal_advantage=('home_goals',lambda z:z.mean())).reset_index()
          .rename(columns={'candidate_competition':'league'}))
    away=dev.groupby('candidate_competition').away_goals.mean().rename('avg_away_goals').reset_index().rename(columns={'candidate_competition':'league'})
    base=base.merge(home,on='league',validate='one_to_one')
    base['home_goal_advantage']=base.avg_home_goals-base.avg_away_goals
    per=per.rename(columns={'season':'cycle'})
    var=per.groupby('league').agg(development_cycles=('cycle','nunique'),between_season_sd_total_goals=('avg_total_goals','std'),
        min_cycle_avg_total_goals=('avg_total_goals','min'),max_cycle_avg_total_goals=('avg_total_goals','max'),
        between_season_sd_home_goals=('avg_home_goals','std'),between_season_sd_away_goals=('avg_away_goals','std')).reset_index()
    return base,per,var


def compare_sources(staged:pd.DataFrame)->pd.DataFrame:
    # Exact fixture key, with a transparent conservative team-name normalization.
    old=pd.read_csv(ROOT/'results/tables/womens_football_data_audit/source_comparisons.csv')
    rows=[dict(comparison=r.comparison,source=r.source,source_rows=r.source_rows,other_source_rows=r.statsbomb_rows,
               matched_fixtures=r.matched_fixtures,score_agreements=r.score_agreements,
               source_date_offsets_days=r.source_date_offsets_days,comparison_scope='Task 21 independent match-index check; source rows not merged')
          for r in old.itertuples()]
    def key(v):
        z=unicodedata.normalize('NFKD',str(v)).encode('ascii','ignore').decode().casefold()
        z=re.sub(r'[^a-z0-9]','',z)
        for token in ('women','ladies','wfc','lfc','fc','footballclub','futbolclub','dam'):
            z=z.replace(token,'')
        z=z.replace('utd','united')
        aliases={'courage':'northcarolinacourage','thorns':'portlandthorns','current':'kansascitycurrent',
                 'redstars':'chicagoredstars','louisville':'racinglouisville','gotham':'nynygotham',
                 'gothamfc':'nynygotham','vaxjodff':'vaxjo','goteborg':'bkhacken',
                 'reign':'seattlereign','spirit':'washingtonspirit','pride':'orlandopride',
                 'olreign':'seattlereign','dash':'houstondash','wave':'sandiegowave','bay':'bayfc',
                 'aikfotboll':'aik','eskilstunauniteddff':'eskilstunaunited','vaxjodff':'vaxjo'}
        z=aliases.get(z,z)
        return z.removesuffix('w')
    def fixtures(source,competition,cycle_map=None):
        z=staged[(staged.source==source)&(staged.competition==competition)&staged.home_goals.ne('')&staged.away_goals.ne('')].copy()
        if source=='worldfootballR':
            z=z[z.competition_stage.isin(['regular_season','regular_candidate'])]
        if source=='EWF': z=z[z.competition_stage.eq('regular_candidate') & ~z.cycle.eq('2017 Spring Series')]
        if source=='nwslR': z=z[z.competition_stage.eq('regular_candidate')]
        if source=='HF' and competition=='Damallsvenskan': z=z[z.competition_stage.eq('regular_candidate')]
        z['cycle_key']=z.cycle.astype(str)
        if cycle_map: z['cycle_key']=z.cycle.astype(str).map(cycle_map)
        if source=='nwslR':
            tm=pd.read_csv(ROOT/'data/raw/womens/nwsl_teams.csv',dtype={'external_team_id':str})
            names=tm.set_index('external_team_id').team_name.to_dict()
            z['home_team']=z.home_team_source_id.map(names).fillna(z.home_team)
            z['away_team']=z.away_team_source_id.map(names).fillna(z.away_team)
        z['h']=z.home_team.map(key); z['a']=z.away_team.map(key)
        z['day']=pd.to_datetime(z.date,errors='coerce').dt.strftime('%Y-%m-%d')
        return z
    overlaps=[
        ('Damallsvenskan HF vs worldfootballR','HF','Damallsvenskan','worldfootballR','Damallsvenskan',None),
        ('WSL EWF vs worldfootballR','EWF',"Women's Super League",'worldfootballR','WSL',lambda s:s.split('-')[-1]),
        ('NWSL nwslR vs worldfootballR','nwslR','NWSL','worldfootballR','NWSL',None),
    ]
    for label,sa,ca,sb,cb,cycle_map in overlaps:
        a=fixtures(sa,ca); b=fixtures(sb,cb)
        if cycle_map: a['cycle_key']=a.cycle.astype(str).map(cycle_map)
        common=set(a.cycle_key)&set(b.cycle_key); n_a=n_b=matched=score=0; date_adj=0
        for cyc in sorted(common):
            aa=a[a.cycle_key.eq(cyc)]; bb=b[b.cycle_key.eq(cyc)]; n_a+=len(aa); n_b+=len(bb)
            lookup={(r.day,r.h,r.a):r for r in bb.itertuples()}
            for r in aa.itertuples():
                other=lookup.get((r.day,r.h,r.a))
                if other is None:
                    # Permit one-day source date conventions, recording the offset.
                    for offset in (-1,1):
                        day=(pd.Timestamp(r.day)+pd.Timedelta(days=offset)).strftime('%Y-%m-%d')
                        other=lookup.get((day,r.h,r.a))
                        if other is not None: date_adj+=1; break
                if other is not None:
                    matched+=1
                    if int(float(r.home_goals))==int(float(other.home_goals)) and int(float(r.away_goals))==int(float(other.away_goals)): score+=1
        rows.append(dict(comparison=label,source=sa,source_rows=n_a,other_source_rows=n_b,matched_fixtures=matched,
                         source_only_unmatched=max(0,n_a-matched),other_only_unmatched=max(0,n_b-matched),
                         identity_date_score_conflicts=matched-score,score_agreements=score,source_date_offsets_days=f'±1 allowed; {date_adj} matched by adjacent date',
                         comparison_scope='overlap diagnostic only; candidate source retained without row merging'))
    return pd.DataFrame(rows)


def team_continuity(candidates:pd.DataFrame)->pd.DataFrame:
    rows=[]
    for comp,g in candidates.groupby('candidate_competition'):
        cycles=CONFIG[comp]['cycles']; previous=None
        for cycle in cycles:
            x=g[g.candidate_cycle.eq(cycle)]; teams=set(x.home_team)|set(x.away_team)
            if previous is None: entrants=exits=0; overlap=len(teams)
            else: entrants=len(teams-previous); exits=len(previous-teams); overlap=len(teams&previous)
            rows.append(dict(competition=comp,cycle=cycle,teams=len(teams),previous_cycle_teams_in_common=overlap,
                             entrants_by_exact_source_name=entrants,exits_by_exact_source_name=exits,
                             exact_name_continuity_pct=(100*overlap/len(teams) if teams else 0)))
            previous=teams
    return pd.DataFrame(rows)


def men_reference()->pd.DataFrame:
    m=pd.read_csv(MEN); m=m[m.research_status.eq('new')]
    fields=['avg_total_goals','avg_home_goals','avg_away_goals','draw_pct','score_0_0_pct','score_1_0_pct','score_0_1_pct','score_1_1_pct','dc_low_score_pct']
    return pd.DataFrame([dict(metric=k,competitions=len(m),mean=m[k].mean(),median=m[k].median(),minimum=m[k].min(),maximum=m[k].max(),
        male_period='Study 3 pretest profile; 2020–2024 five source cycles; development plus validation') for k in fields])


def configurations()->pd.DataFrame:
    specs={
      'Spain — Liga F': {6:('2020/21;2021/22;2022/23;2023/24;2024/25;2025/26','complete; 18-team cycle then five 12-team cycles'),5:('2021/22;2022/23;2023/24;2024/25;2025/26','stable 12-team double round robin'),4:('2022/23;2023/24;2024/25;2025/26','stable 12-team double round robin')},
      'England — WSL': {6:('','latest six blocked by COVID-shortened 2019/20; separate older 2011–16 block has six completed seasons'),5:('2020/21;2021/22;2022/23;2023/24;2024/25','stable 12-team double round robin'),4:('2021/22;2022/23;2023/24;2024/25','stable 12-team double round robin')},
      'Sweden — Damallsvenskan': {6:('2020;2021;2022;2023;2024;2025','complete; 12-team then 14-team double round robin'),5:('2021;2022;2023;2024;2025','complete; format expands 12 to 14 teams'),4:('2022;2023;2024;2025','stable 14-team double round robin')},
      'USA — NWSL': {6:('','no latest six: 2020 has cup/fall-series special formats; earlier 2013–19 block has seven completed WFR seasons'),5:('','no latest five: 2020 special formats break the block'),4:('2021;2022;2023;2024','complete regular seasons; field expands 10 to 14 teams')},
      'Brazil — Brasileirão Feminino A1': {6:('','source history shorter than six cycles'),5:('','source history shorter than five cycles'),4:('2019;2020;2021;2022','stable 16-team single round robin regular stage')},
      'Germany — Frauen-Bundesliga': {6:('2017;2018;2019;2020;2021;2022','six complete 12-team double round-robin seasons; later 2022/23 archive is incomplete'),5:('2018;2019;2020;2021;2022','five complete seasons'),4:('2019;2020;2021;2022','four complete seasons')},
      'Norway — Toppserien': {6:('2017;2018;2019;2020;2021;2022','six complete regular stages; team count changes 12 to 10; 2022 later split stages excluded'),5:('2018;2019;2020;2021;2022','five complete regular stages; team count change and 2022 split stages flagged'),4:('2019;2020;2021;2022','four complete regular stages; split stages excluded')},
      'Australia — A-League Women': {6:('','source history shorter than six cycles'),5:('','source history shorter than five cycles'),4:('2019;2020;2021;2022','all listed regular matches scored and connected; unbalanced schedules, team count 9 then 10')},
    }
    rows=[]
    for comp,by_n in specs.items():
      for n in (6,5,4):
        cycles,assessment=by_n[n]; window=cycles.split(';') if cycles else []
        rows.append(dict(competition=comp,cycle_count=n,available=bool(window),cycles=cycles,
          development_cycles=max(n-2,0) if window else 0,validation_cycle=window[-2] if window else '',test_cycle=window[-1] if window else '',
          assessment=assessment,volume_screen='diagnostic only; no automatic exclusion'))
    return pd.DataFrame(rows)


def additional_historical_windows()->pd.DataFrame:
    return pd.DataFrame([
      dict(competition='England — WSL',source='EWF',cycles='2011-2011 through 2016-2016',cycle_count=6,
           status='complete older alternative; not contiguous with the latest 2020/21–2024/25 block',
           development_matches=224,validation_matches=56,test_matches=72,
           notes='56,56,56,56,56,72 scored regular-season rows; eight teams in 2011–15 and nine in 2016; double round robin; 2017 Spring Series/transition follows.'),
      dict(competition='USA — NWSL',source='worldfootballR',cycles='2013–2019',cycle_count=7,
           status='complete older alternative; not contiguous with latest 2021–2024 nwslR block',
           development_matches=506,validation_matches=108,test_matches=108,
           notes='88,108,90,100,120,108,108 scored regular-season rows; club workloads are uniform within each season, but opponent repetitions vary and historical cross-provider identity reconciliation is partial.'),
    ])


def reviewed_decisions()->pd.DataFrame:
    rows=[
      ('Spain — Liga F','eligible','2020/21–2025/26',6,'Six complete double-round-robin cycles; 2020/21 expands to 18 teams/306 matches, a format flag rather than an incompleteness exclusion.'),
      ('England — WSL','eligible','2020/21–2024/25',5,'Latest five cycles; one awarded 2020/21 score excluded. Older 2011–16 block also has six complete cycles.'),
      ('Sweden — Damallsvenskan','eligible','2020–2025',6,'All six regular seasons are complete; 12-to-14-team expansion flagged.'),
      ('USA — NWSL','eligible','2021–2024',4,'Latest four ordinary regular seasons; 2020 cup/fall series excluded. Older 2013–19 WFR block has seven complete seasons but remains an alternative.'),
      ('Brazil — Brasileirão Feminino A1','eligible','2019–2022',4,'Complete 120-match single round-robin regular stages; knockout rounds excluded.'),
      ('Germany — Frauen-Bundesliga','eligible','2017–2022',6,'Six complete 12-team double round robins; later incomplete 2022/23 does not erase this block.'),
      ('Norway — Toppserien','eligible','2017–2022',6,'Six complete regular stages; field changes 12 to 10 teams. Promotion ties and 2022 split groups excluded.'),
      ('Australia — A-League Women','eligible','2019–2022',4,'All regular-stage rows scored, connected, and club workloads exactly 12/14; schedules are unbalanced, not incomplete.'),
      ('France — Première Ligue','excluded','2021–2022',2,'Latest contiguous full-score run has two cycles; 2020 is COVID-incomplete and 2023 is 30/132 scored.'),
      ('Italy — Serie A Femminile','excluded','2021–2022',2,'2020 is incomplete; 2022/23 archive cycle is incomplete, so 2023/24 StatsBomb cannot form a four-cycle block.'),
      ('Netherlands — Eredivisie Vrouwen','excluded','2021–2022',2,'2020 interrupted, 2023 is 24/110 scored; split formats are separable but do not supply four cycles.'),
      ('Japan — WE League','excluded','2022',1,'Only five of 110 listed rows have scores.'),
      ('Denmark — Kvindeligaen','excluded','2020–2021',2,'Later cycles have missing scores and split-stage structure.'),
      ("Switzerland — Women's Super League",'excluded','2022',1,'2023 archive cycle is incomplete.'),
      ('Portugal / Finland / Iceland / Scotland','excluded','none',0,'No women’s first-tier rows in the acquired archives.'),
    ]
    return pd.DataFrame(rows,columns=['competition','eligibility','latest_usable_block','complete_cycles','reason'])


def figures(profile:pd.DataFrame, per:pd.DataFrame):
    from html import escape
    FIG.mkdir(parents=True,exist_ok=True)
    x=profile.sort_values('avg_total_goals')
    colors=['#243b53','#4c8c8a','#d29b53','#a65d57']
    def frame(title,subtitle,body):
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{145+len(x)*62}" viewBox="0 0 1000 {145+len(x)*62}"><rect width="100%" height="100%" fill="#ffffff"/><text x="30" y="42" font-size="25" font-family="Arial" font-weight="bold">{escape(title)}</text><text x="30" y="70" font-size="14" font-family="Arial" fill="#445">{escape(subtitle)}</text>{body}</svg>'
    body=''
    for i,r in enumerate(x.itertuples()):
        y=112+i*62; value=float(r.avg_total_goals); width=650*value/4.0
        body+=f'<text x="30" y="{y+18}" font-size="15" font-family="Arial">{escape(r.league)}</text><rect x="310" y="{y}" width="{width:.1f}" height="28" rx="3" fill="#277c85"/><text x="{320+width:.1f}" y="{y+19}" font-size="14" font-family="Arial">{value:.2f}</text>'
    (FIG/'01_development_goals_per_match.svg').write_text(frame('Women’s candidate scoring intensity','Goals per match · development cycles only',body))
    body=''; cols=['score_0_0_pct','score_1_0_pct','score_0_1_pct','score_1_1_pct']; labels=['0–0','1–0','0–1','1–1']
    for tick in range(0,41,10):
        xpos=310+tick*10; body+=f'<line x1="{xpos}" y1="105" x2="{xpos}" y2="{112+len(x)*62}" stroke="#d9e2ec"/><text x="{xpos-5}" y="103" font-size="11" font-family="Arial" fill="#445">{tick}</text>'
    for i,r in enumerate(x.itertuples()):
        y=112+i*62; body+=f'<text x="30" y="{y+18}" font-size="15" font-family="Arial">{escape(r.league)}</text>'; left=310
        for col,color in zip(cols,colors):
            value=float(getattr(r,col)); width=10*value
            body+=f'<rect x="{left}" y="{y}" width="{width:.1f}" height="28" fill="{color}"/><title>{escape(col)} {value:.2f}%</title>'; left+=width
    for j,(label,color) in enumerate(zip(labels,colors)):
        xpos=310+j*80
        body+=f'<rect x="{xpos}" y="80" width="12" height="12" fill="{color}"/><text x="{xpos+18}" y="91" font-size="12" font-family="Arial">{label}</text>'
    (FIG/'02_low_scorelines.svg').write_text(frame('Low scoreline composition','Share of development matches (%) · 0–0, 1–0, 0–1 and 1–1',body))


def build():
    OUT.mkdir(parents=True,exist_ok=True)
    staged=pd.read_csv(STAGING,keep_default_na=False,low_memory=False)
    cand=selected_rows(staged)
    audit=audit_candidates(cand)
    for r in audit.itertuples():
        if r.retained_matches!=r.expected_regular_fixtures and not (r.competition=='England — WSL' and r.cycle=='2020-2021' and r.retained_matches==r.expected_regular_fixtures-1):
            raise ValueError(f'cycle count unresolved {r.competition} {r.cycle}: {r.retained_matches}/{r.expected_regular_fixtures}')
        if r.connected_components!=1 or r.duplicate_fixtures or r.self_fixtures or r.invalid_dates or r.score_missing:
            raise ValueError(f'candidate structure unresolved {r.competition} {r.cycle}')
        if r.competition=='Brazil — Brasileirão Feminino A1' and (r.unique_undirected_pairs!=120 or r.pair_repetition_min!=1 or r.pair_repetition_max!=1 or (r.appearances_min,r.appearances_max)!=(15,15)):
            raise ValueError(f'Brazil regular-stage schedule grid unresolved {r.cycle}')
        if r.competition in ('Spain — Liga F','England — WSL','Sweden — Damallsvenskan','Germany — Frauen-Bundesliga','Norway — Toppserien'):
            n=r.teams; expected_pairs=n*(n-1)//2
            admin_exception=(r.competition=='England — WSL' and r.cycle=='2020-2021' and r.retained_matches==r.expected_regular_fixtures-1)
            if r.unique_undirected_pairs!=expected_pairs or r.pair_repetition_max!=2 or (r.pair_repetition_min!=1 if admin_exception else r.pair_repetition_min!=2) or (r.appearances_min<2*(n-1)-1 if admin_exception else r.appearances_min!=2*(n-1)) or r.appearances_max!=2*(n-1):
                raise ValueError(f'double round-robin grid unresolved {r.competition} {r.cycle}')
        if r.competition=='USA — NWSL':
            appearances={10:24,12:22,14:26}[r.teams]
            if (r.appearances_min,r.appearances_max)!=(appearances,appearances):
                raise ValueError(f'NWSL workload unresolved {r.cycle}')
        if r.competition=='Australia — A-League Women':
            appearances={9:12,10:14}[r.teams]
            if (r.appearances_min,r.appearances_max)!=(appearances,appearances) or r.connected_components!=1:
                raise ValueError(f'A-League workload/connectivity unresolved {r.cycle}')
    cand.to_csv(CANDIDATES,index=False,lineterminator='\n')
    audit.to_csv(OUT/'candidate_cycle_audit.csv',index=False)
    cfg=configurations(); cfg.to_csv(OUT/'configuration_assessment.csv',index=False)
    additional_historical_windows().to_csv(OUT/'additional_historical_windows.csv',index=False)
    reviewed_decisions().to_csv(OUT/'eligibility_decisions.csv',index=False)
    p,per,var=profile_development(cand); p.to_csv(OUT/'development_profiles.csv',index=False); per.to_csv(OUT/'development_profiles_by_cycle.csv',index=False); var.to_csv(OUT/'between_season_variability.csv',index=False)
    men_reference().to_csv(OUT/'mens_reference_summary.csv',index=False)
    compare_sources(staged).to_csv(OUT/'source_reconciliation.csv',index=False)
    team_continuity(cand).to_csv(OUT/'team_continuity.csv',index=False)
    counts=cand.groupby(['candidate_competition','candidate_period']).size().unstack(fill_value=0).reset_index(); counts.to_csv(OUT/'period_match_counts.csv',index=False)
    figures(p,per)
    return cand,p,audit

if __name__=='__main__': build()
