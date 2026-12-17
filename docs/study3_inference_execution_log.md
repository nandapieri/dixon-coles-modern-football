# Study 3 · Inference execution log

16–17 December 2026, Europe/Madrid. The protocol validator passed before and after execution for version 1.0.0, all 76 frozen files and 120 cycles. The input guard checked 109 archived entries, the primary roster, fixture index, European reference and approved registries. A separate before/after SHA-256 comparison matched all 25,470 prior files inventoried, including local forecasts, original decay and feature tables and European outputs.

Environment used macOS 14.6 arm64, eight CPUs, Python 3.12.12, NumPy 2.5.4, pandas 3.1.1, SciPy 1.18.1 and penaltyblog 1.13.1. Five fit workers and single-threaded numerical libraries were used. The bootstrap seed was 20261210 and permutation seed 20261211 with NumPy PCG64.

- Primary and prediction-reuse procedures created 1,319 checkpoints in 54.5 seconds of computation. Independent recalculation took 53.6 seconds.
- Alternate histories completed 31,599 date/configuration checkpoints from cold cache. Validation finished at 236.6 seconds and test at 388.4 seconds cumulative. These counts include failures. The 64 phase locks cover 32 feasible changes. Each alternative generated 66 statistical checkpoints, 660 in total.
- The independent run repeated the statistical calculations in separate directories using the same sealed forecasts. All 34 CSV files including the publication manifest matched byte for byte. Model refits were performed once. Cached notebook replay completed with all 12 figures. Figures were checked for 300 dpi. Concurrent timings exclude queue, reporting and notebook overhead.
- The complete suite passed 189 tests in 48.68 seconds. Six penaltyblog warnings concern deprecated NumPy array shape assignment. Jupyter warned about unencrypted local kernel TCP traffic.

## Run or resume

Use the locked environment from the repository root. Repeat a command after interruption. Preserve the local Study 3 data and checkpoints. Only histories fits models. The all step also consolidates partial statistical runs.

```sh
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MPLBACKEND=Agg
python scripts/validate_study3_protocol.py
python -m scripts.global_inference.base
python -m scripts.global_inference.run pooled
python -m scripts.global_inference.run h1
python -m scripts.global_inference.run secondary
python -m scripts.global_inference.run reuse
python -m scripts.global_inference.run all
python -m scripts.global_inference.histories --plan
python -m scripts.global_inference.histories --workers 5
python -m scripts.global_inference.report
python -m scripts.global_inference.figures
python -m scripts.global_inference.report --independent "$(mktemp -d)"
python -m pytest -q
python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 notebooks/16_international_statistical_inference.ipynb
```

Local files under data/processed/study3_inference contain separate statistical and alternative namespaces. Use only trusted local checkpoints. The report verifies sealed history outputs and refuses differing bytes at existing destinations. Investigate checksum failures against the original snapshot before proceeding.
