# Study 3 · Task 17 execution log

16 December 2026 · Europe/Madrid · internal protocol 1.0.0. The [researcher approval](study3_researcher_approval.md) precedes fitting. The [preflight](../scripts/validate_study3_protocol.py) verified all 76 frozen files and counts. All versions in requirements.lock.txt matched. No network refresh, European estimation or earlier Argentine result reuse.

## Reproduction

Run at repository root in the locked Python 3.12 environment. The execution used /tmp/dc14b-venv/bin/python on macOS 14.6 arm64, eight logical CPUs, Python 3.12.12, penaltyblog 1.13.1, NumPy 2.5.4, pandas 3.1.1 and SciPy 1.18.1. Six workers process distinct competitions, dates ascend within each worker. One supplementary league uses one active worker. Set the same numerical environment before starting Python.

```sh
export PYTHONPATH=src MPLBACKEND=Agg
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python scripts/validate_study3_protocol.py
python -m scripts.international_eval preflight
python -m scripts.international_eval validation
python -m scripts.international_eval select
python -m scripts.international_eval test
python -m scripts.international_eval report
python -m scripts.international_eval validation --argentina
python -m scripts.international_eval select --argentina
python -m scripts.international_eval test --argentina
python -m scripts.international_eval report --argentina
python -m scripts.international_eval figures
python -m pytest -q
python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 notebooks/14_international_model_evaluation.ipynb
```

To resume validation run `python -m scripts.international_eval validation`. To resume test run `python -m scripts.international_eval test`. Append `--argentina` for the supplementary phase. Repeat the relevant select or report command after interrupted consolidation. Do not run competing writers for the same phase. The notebook verifies manifests and reconstructs and byte-checks existing CSVs from checkpoints. Its validation replay checks only validation data. No fitting occurs in the notebook.

## Checkpoints and integrity

Under data/processed/study3_execution each league/period/configuration/date has an atomic JSON envelope. Absent entries are pending. A .running marker without a final file identifies interruption. Valid final files take precedence, including completed optimizer failures. SHA-256 covers the payload. Each fit ID covers configuration, date, league, period, normalized environment and engine identity, frozen protocol, data and training digests. The ordered training fingerprint includes fixture IDs, dates, teams and goals. Incompatible, corrupt or missing required checkpoints stop consolidation. Restore the original environment and intact files before proceeding. No automatic retries of failed fits.

The [validation manifest](../results/tables/international_model_evaluation/validation_selection_manifest.csv) locks common IDs, predictions, fit records and selected parameters. The separate [feature manifest](../results/tables/international_model_evaluation/pretest_feature_manifest.csv) binds the pre-test table to that selection. Their digests are also stored in the ignored cache. The test command verifies both before loading choices. The [execution manifest](../results/tables/international_model_evaluation/execution_manifest.csv) seals the final reporting chain. Argentina requires completed primary execution and has separate seals. Keep local match-level files and caches together. Aggregate tables alone cannot reproduce a run.

The [engine](../scripts/international_eval/engine.py) uses the frozen adapters directly. Inputs are ordered by competition, actual date and stable match ID. ID order never determines within-day eligibility. Training ends before the forecast date. Each date enters later histories even after failures. One validation and test record per eligible fixture and configuration retains fit status separately from fixture availability. When unseen teams coincide with fit failures the fixture status prioritizes unseen identity. The fit table records the optimization outcome independently. The [analysis](../scripts/international_eval/analysis.py) stops on a nonfinite loss, missing required cohort, zero-decay disagreement or raw mass discrepancy above 1e−12.

The fixture_context table is an ancillary schedule crosswalk, derived from frozen labels and dates. Join it by match_id to prior appearances and prediction status in the prediction files. The context flags identify historical disruptions without removing fixtures or running alternative evaluations.

## Run accounting

|Sample|Phase|Fit attempts|Completed failures|New prediction rows|Wall seconds for fit command workers|
|---|---|---:|---:|---:|---:|
|Primary|Validation|14,472|156|41,320|146.70|
|Primary|Test|5,313|36|15,645|66.21|
|Argentina|Validation|1,096|0|3,840|44.27|
|Argentina|Test|411|15|1,440|50.95|

The four worker pools took 308.13 seconds combined, excluding preflight, consolidation, notebook replay and approval wait time. The cold run created 21,292 completed fit checkpoints with zero hits and zero interrupted fits. The primary selection was sealed on 4,921 IDs and Argentina on 479 IDs. The primary report preceded Argentina. An isolated development check with one league was rejected by the full-sample inventory guard as intended. No such subset entered the evaluation.

Optimizer iteration limits remain explicit numerical failures. The Chile grid rejection is described in the [report](international_model_evaluation.md). PyArrow reported restricted hardware cache and NEON queries in the sandbox. Jupyter warned about local unencrypted kernel transport. Six existing penaltyblog array-shape deprecation warnings occurred in the suite. All 177 tests passed. The repository ignore list now keeps international match-level files local in both output trees, consistent with earlier forecast archives.

The executed notebook read all 21,292 compatible checkpoints, including cached numerical failures. It reproduced both validation and reporting tables byte for byte with no new fits. All eight PNGs were checked at 300 dpi. Post-run verification passed for all 76 frozen files and for SHA-256 digests of 3,989 pre-existing data, results, documentation, notebook and paper files including archived predictions. No sensitivity run or inferential procedure was started.
