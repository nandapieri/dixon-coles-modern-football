# Study 3 · Internal freeze 1.0.0

Created 16 December 2026 on the 15 December 2026 audited snapshot, following Task 15 commit 67547034ea6dd4c8cd79250d2c0ea5670b89b4cd. This is an internal protocol freeze. No public preregistration is claimed. Researcher review and explicit approval are pending. A passing preflight alone does not authorize Task 17.

European predictive results were already known and Argentina had previously been examined. International development and validation profiles had been inspected. International test results were available for data integrity auditing. No predictive performance for the 19 new competitions had been examined before this freeze. No changes were made to the sample or historical files.

## Frozen inputs

The [configuration](../config/study3_protocol.json) and [76-file manifest](../results/tables/study3_protocol/frozen_data_manifest.csv) identify this version. The [validator](../scripts/validate_study3_protocol.py) pins the manifest separately to avoid self-reference. The manifest includes the four substantive protocol documents, seven input registries, Task 15 tables, European references, numerical implementations and dependency lock. The notebook and validation report are downstream evidence. The staging digest remains recorded in the Task 15 manifest. The analytical input is the local candidate CSV.

|File|SHA-256|
|---|---|
|Protocol configuration|63027dd4b7e4182b05000ce4d066d24000476f1c8a117d08a9c328d002881741|
|Manifest|b1cd66e4c0cdebfe986a1776e798f2d4476da328e41d4a6d6694093168d0781d|
|Candidate matches|88cd29671301a03b36842911e13cee35f761df83c41d2b869d30bc22fa57aec7|
|Selection inputs|3e046986c157c603a004383190e877ab65178e246e9110c683686fe1e257a0fd|
|Candidate selection|c2cef3a92a4441d5c84ccca9cbc60417b53657556b7dd320ec529cd6fe01ba15|
|Candidate period assignments|bbd444f3e174a789f6aafba5cec5d6cf47ae393f651c8d9c38c54e33e35727c7|
|International pre-test profiles|99d770d41c4ad476e819f53545f4bddd3241602264bb9f99d16fe0d3fde4f1eb|

Run from the root with the locked environment before any future predictive execution.

```sh
python scripts/validate_study3_protocol.py
python -m pytest -q
python -m nbconvert --to notebook --execute --inplace notebooks/13_study3_protocol_validation.ipynb
```

A missing input, changed digest, altered count, date or cohort discrepancy requires stopping for review. Never regenerate expected hashes merely to clear a failure. The [executed notebook](../notebooks/13_study3_protocol_validation.ipynb) and [validation report](../results/tables/study3_protocol/protocol_validation_results.csv) confirm 120 cycles, 30,533 primary and 3,176 supplementary fixtures. The 19 and 26 unseen-team cases exclude Argentina, which adds one and two respectively. No recovery or exclusion is authorized by these counts.

All 168 tests passed, including existing synthetic model integration tests. Six penaltyblog NumPy shape deprecation warnings remain. Local Jupyter reported unencrypted TCP kernel transport. SHA-256 checks confirmed preservation of 3,974 previous files including archived forecasts.

## Approval checklist

Review the [research protocol](study3_research_protocol.md), [hypotheses](study3_hypotheses.md), [statistical plan](study3_statistical_analysis_plan.md) and [sensitivity plan](study3_sensitivity_analysis_plan.md). Explicit design choices include a common Monday origin of 26 August 2024, separate six-test robustness families, a descriptive +0.30 H1 compatibility benchmark without a decision threshold, and the reduced-history continuity criteria. No all-league common test interval exists. No essential conflict with Study 2 was identified. Record approval with reviewer, date, version and manifest digest before proceeding.

For each amendment retain this version, issue a new version and dated change log with justification, affected records and analyses, and explicitly label whether international predictive results had been inspected. Record the previous and replacement digests, rerun validation, and obtain renewed approval. Label changes informed by observed performance as exploratory.
