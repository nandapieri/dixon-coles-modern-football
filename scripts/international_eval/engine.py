"""Study 3 date checkpoints. Model code is imported unchanged."""
import hashlib
import json
import os
import platform
import tempfile
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from importlib.metadata import version
from pathlib import Path

import pandas as pd
from dixon_coles_modern.models import fit_model, ModelSpec
from dixon_coles_modern.extended_evaluation import BASE, VALIDATION_SPECS, score_prediction
from scripts.validate_study3_protocol import ROOT, DATA, CONFIG, MANIFEST, validate, require

CACHE = ROOT / "data/processed/study3_execution"
TABLES = ROOT / "results/tables/international_model_evaluation"
PROFILE = ROOT / "results/tables/international_scoring_profiles"
APPROVAL = ROOT / "docs/study3_researcher_approval.md"
PROTOCOL = "63027dd4b7e4182b05000ce4d066d24000476f1c8a117d08a9c328d002881741"
MANIFEST_HASH = "b1cd66e4c0cdebfe986a1776e798f2d4476da328e41d4a6d6694093168d0781d"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(path):
    return digest(path.read_bytes())


def encode(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    os.replace(f.name, path)


def preflight():
    check = validate()
    approval = APPROVAL.read_text()
    require(check["verified_files"] == 76 and sha(ROOT / CONFIG) == PROTOCOL in approval
            and sha(ROOT / MANIFEST) == MANIFEST_HASH in approval, "Approval mismatch")
    for line in (ROOT / "requirements.lock.txt").read_text().splitlines():
        name, pin = line.split("==")
        require(version(name) == pin, "Restore locked " + name)
    return dict(protocol="1.0.0", protocol_sha256=PROTOCOL, manifest_sha256=MANIFEST_HASH,
                candidate_sha256=sha(ROOT / DATA), engine_sha256=sha(Path(__file__)),
                python=platform.python_version(), platform=platform.platform(),
                **{name:version(name) for name in ("penaltyblog","numpy","scipy","pandas")})


def sample(arg=False):
    a = pd.read_csv(ROOT / DATA, keep_default_na=False, low_memory=False)
    a = a[a.code.eq("ARG") == arg].copy()
    a["date"] = pd.to_datetime(a.match_date)
    a["league"] = a.code
    a["full_time_home_goals"] = a.regulation_home_goals
    a["full_time_away_goals"] = a.regulation_away_goals
    return a.sort_values(["league","date","match_id"]).reset_index(drop=True)


def destination(arg):
    return TABLES / "argentina" if arg else TABLES


def compute(info, history, today, spec):
    diagnostics = dict(fit_status="ok", fit_error="", rho=None, iterations=None, termination="")
    try:
        model = fit_model(history, today.date.iloc[0], spec)
    except (ValueError, RuntimeError, ArithmeticError) as error:
        # The frozen adapter raises before returning the failed model.
        trace = error.__traceback__
        while trace:
            result = getattr(trace.tb_frame.f_locals.get("self"), "_res", None)
            if result is not None:
                diagnostics["iterations"] = int(result.nit)
            trace = trace.tb_next
        diagnostics.update(fit_status="fit_failed", fit_error=str(error), termination=str(error))
    else:
        result = model._res
        diagnostics.update(rho=model.get_params().get("rho"), iterations=int(result.nit),
                           termination=str(result.message))
    prior = Counter(history.home_team)
    prior.update(history.away_team)
    records = []
    for m in today.itertuples():
        h, a = m.home_team, m.away_team
        unknown = [x for x in (h,a) if not prior[x]]
        row = dict(match_id=m.match_id, home_prior=prior[h], away_prior=prior[a],
                   status=diagnostics["fit_status"], error=diagnostics["fit_error"])
        if unknown:
            row.update(status="unseen_team", error=" | ".join(unknown))
        elif row["status"] == "ok":
            try:
                row.update(score_prediction(model,h,a,True))
            except (ValueError, ArithmeticError, RuntimeError) as error:
                message = str(error)
                reason = "invalid_grid" if "grid" in message.lower() else (
                    "invalid_probabilities" if "probab" in message.lower() else "numerical_failure")
                row.update(status=reason, error=message)
        records.append(row)
    return dict(info=info, diagnostics=diagnostics, records=records)


def checkpoint(path, info, producer=None):
    if path.exists():
        entry = json.loads(path.read_bytes())
        payload = entry["payload"]
        require(entry["sha256"] == digest(encode(payload)) and payload["info"] == info,
                f"Incompatible checkpoint {path}")
        return payload, True
    require(producer is not None, f"Pending or interrupted {path}")
    marker = path.with_suffix(".running")
    atomic(marker, encode(info))
    payload = producer()
    atomic(path, encode(dict(payload=payload, sha256=digest(encode(payload)))))
    marker.unlink(missing_ok=True)
    return payload, False


def jobs(frame, phase, specs, meta):
    code = frame.league.iloc[0]
    require(frame.date.is_monotonic_increasing and frame.league.nunique()==1, "Invalid ordering")
    fingerprint = hashlib.sha256()
    start = 0
    for day, today in frame[frame.period.eq(phase)].groupby("date",sort=True):
        end = int(frame.date.searchsorted(day, side="left"))
        history = frame.iloc[:end]
        require(end and history.date.max() < day, "History leakage")
        for r in frame.iloc[start:end].itertuples():
            fingerprint.update(encode([r.match_id,r.match_date,r.home_team,r.away_team,
                                       r.full_time_home_goals,r.full_time_away_goals]))
        start = end
        for spec in specs:
            info = dict(**meta,league=code,period=phase,date=str(day.date()),model=spec.model,
                        configuration=spec.name,decay_xi=spec.decay_xi,n_training=end,
                        training_sha256=fingerprint.hexdigest(),training_last_date=history.match_date.iloc[-1])
            info["fit_id"] = digest(encode(info))
            path = CACHE / code / phase / spec.name / (info["date"]+".json")
            yield path, info, history, today, spec


def run_league(frame, phase, specs, meta):
    start = time.monotonic()
    hits = failed = interrupted = 0
    total = frame.loc[frame.period.eq(phase),"date"].nunique()*len(specs)
    for i,(path,info,h,t,s) in enumerate(jobs(frame,phase,specs,meta),1):
        interrupted += int(not path.exists() and path.with_suffix(".running").exists())
        payload, hit = checkpoint(path,info,lambda: compute(info,h,t,s))
        hits += hit
        failed += payload["diagnostics"]["fit_status"] != "ok"
        if i%100==0 or i==total:
            print(info["league"],phase,i,"done",total-i,"left",hits,"cached",failed,"failed",
                  interrupted,"resumed",round(time.monotonic()-start,1),"s",flush=True)
    return total,hits,failed


def specifications(phase, choice=None):
    if phase == "validation":
        return VALIDATION_SPECS
    require(phase=="test" and choice in [s.decay_xi for s in VALIDATION_SPECS[2:]],"Missing selection")
    return (*BASE,ModelSpec("dixon_coles_weighted",float(choice)))


def execute(phase, arg=False, workers=6):
    meta = preflight()
    from .locks import authorize
    choices = authorize(phase,arg)
    frame = sample(arg)
    start = time.monotonic()
    totals = [0,0,0]
    with ProcessPoolExecutor(workers) as pool:
        groups = sorted(frame.groupby("league"),key=lambda x:-x[1].loc[x[1].period.eq(phase),"date"].nunique())
        tasks = [pool.submit(run_league,g,phase,specifications(phase,choices.get(c)),meta) for c,g in groups]
        for task in as_completed(tasks):
            totals = [a+b for a,b in zip(totals,task.result())]
    print(phase,"ARG" if arg else "primary","fits, hits, failed",totals,"seconds",time.monotonic()-start)


def retrieve(phase,arg,choices):
    meta = preflight()
    frame = sample(arg)
    fits, records = [], []
    for code,g in frame.groupby("league"):
        specs = specifications(phase,choices.get(code))
        for path,info,h,t,s in jobs(g,phase,specs,meta):
            payload,_ = checkpoint(path,info)
            require([r["match_id"] for r in payload["records"]]==list(t.match_id),"Checkpoint IDs")
            fits.append(info | payload["diagnostics"])
            records.extend(dict(**r,fit_id=info["fit_id"]) for r in payload["records"])
    fits = pd.DataFrame(fits)
    fields = ["match_id","competitive_cycle_id","competition_stage","country","region","division_level",
              "venue_context","neutral_venue","home_team","away_team","full_time_home_goals",
              "full_time_away_goals","observed_result","research_status","resolution","source","locator"]
    predictions = pd.DataFrame(records).merge(fits, on="fit_id",validate="many_to_one").merge(
        frame[fields], on="match_id",validate="many_to_one").rename(columns={"observed_result":"observed_outcome"})
    n = (480 if arg else (5165 if phase=="validation" else 5215))
    unseen = (1 if arg else 19) if phase=="validation" else (2 if arg else 26)
    require(len(predictions)==n*len(specs) and predictions.loc[predictions.status.eq("unseen_team"),
            "match_id"].nunique()==unseen,"Fixture inventory mismatch")
    return predictions,fits
