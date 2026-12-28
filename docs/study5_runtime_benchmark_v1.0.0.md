# Study 5 runtime benchmark v1.0.0

## Scope and method

After the protocol freeze at `2026-12-28T21:08:50Z`, a technical fit benchmark ran only on validation-cycle prediction dates. It used the earliest, middle-index and latest distinct fixture dates for Premier League, League One, MLS, Liga F, Damallsvenskan and A-League Women. All 20 registered configurations were represented: 360 configuration-date requests collapsed to 298 nonempty fingerprinted fit tasks, plus five empty-positive-support requests. The benchmark did not call a prediction method or calculate predictive accuracy.

The scratch directory was `/private/tmp/study5_runtime_benchmark_v1_0.0`, outside iCloud. Fits used the frozen model and optimizer settings. Sequential execution was intentionally stopped after 101 checkpointed tasks, then resumed in a fresh process. Separate two- and four-worker runs used atomic checkpoints.

## Results

- Sequential wall time: 17.78 seconds; 293 successful fits, five optimizer failures and five empty-positive-support requests. The five optimizer failures were all iteration-limit errors. They occurred for short uniform windows in Premier League, A-League Women, Liga F and Damallsvenskan. Failed forecasts were not retried.
- Two workers: 3.76 seconds, a 4.72x measured speedup over sequential execution.
- Four workers: 2.68 seconds, a 6.63x speedup over sequential execution and 1.40x over two workers.
- Fingerprint reuse: 57 of the 360 logical requests reused an identical nonempty fit; the 298 unique nonempty fingerprints were each fitted once per execution mode.
- Recovery: all 101 checkpointed tasks were read by the fresh resume process without refitting; the remaining 202 unique tasks were completed after resumption.
- Positive-weight training size ranged from 0 to 1,092 matches. Successful fit medians and p90s by configuration and training-size bin are in `runtime_benchmark/fit_runtime_by_configuration_size.csv`.
- Per-process RSS observations reached 963.8 MB; the largest post-fit RSS in the sequential run was 338.9 MB. Parallel post-fit maxima were 206.8 MB (two workers) and 202.5 MB (four workers). The aggregate process-tree sampler returned zero for each mode, so aggregate peak memory was not captured reliably. Treat the per-process observations as diagnostics, not a complete total-memory measurement.

The benchmark encountered one post-fit reporting error after all fit/checkpoint work completed: the runtime summary grouped by a training-size bin that was present in the fit detail but not copied to the logical request frame. A reporting-only correction added that derived column, and the benchmark resumed from its existing checkpoints. No completed fit was rerun on resumption. The benchmark manifest records the SHA-256 of the final script used for the successful report; the frozen protocol manifest remains unchanged.

## Production estimate and recommendation

Extrapolating the 321,637 unique production fingerprints in the workload matrix using benchmark median fit times gives approximately 1.30 hours sequentially, 16.6 minutes at the measured two-worker speedup, or 11.8 minutes at the measured four-worker speedup. This estimate covers fitting only and excludes forecast generation, output writing, inference, and additional process startup outside the measured phases.

Use two workers as the initial production setting because it delivered most of the measured speedup while limiting concurrent memory demand. Increase to four only after a short production checkpoint confirms available memory; the benchmark did not reliably measure aggregate process-tree peak memory. Keep atomic per-task checkpoints and resumable processing enabled.

## Artifacts and reproducibility

The detailed timing, cache mapping, selected dates, execution-mode summary, runtime estimate and benchmark manifest are under `results/tables/study5_research_protocol/v1.0.0/runtime_benchmark/`. The benchmark manifest records the exact input, output, loader, model package and final benchmark-script hashes, software versions, scratch location and execution design. The frozen protocol validation report and original v0.1/v0.2 artifacts remain preserved.
