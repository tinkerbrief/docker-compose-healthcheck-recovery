# ART-025 EC2 evidence

These archives contain synthetic observations from the existing Ubuntu 24.04 lab VM. They contain no customer data.

## Full 21-trial matrix

- Source revision verified by an SSM preflight immediately before the run: `e5881484afc3a42806c63ddc75269155eab950a2`.
- Run directory: `results/run-20261231T084709Z-5777e9b3`.
- Recomputed verification: 21 expected and observed trials, zero exclusions, 21 passed outcomes, and 21 passed cleanup checks.
- Sampling totals: 663 observations, 292 successful probes, 371 failed or unavailable probes.
- Controller restart actions: 9 total, three in guarded recovery and six in recurring failure. Each recurring-failure trial reached the configured two-attempt cap.
- The raw run's `environment.json` contains `revision: null` and `worktree_dirty: null`. The preflight verified the exact source SHA above before invocation, and no source code was changed during the run. The raw metadata is preserved as recorded. The source metadata capture was then fixed and regression-tested in `764e77832fb538d4ab18c6289e6a2f4fbea109ad`.
- Archive: `art025-ec2-matrix-e5881484.tar.gz`.
- SHA-256: `c6c450fa2495b1ab99e082ac630a098ed3b08b2456bf121a56cce012de5e1cd3`.

## Smoke on the source-metadata fix

- Source revision: `764e77832fb538d4ab18c6289e6a2f4fbea109ad`.
- Run directory: `results/run-20261231T101646Z-691fb4ca`.
- Unit tests: 31/31 passed. Compose validation passed. The healthy, unhealthy-running, process-exit, and guarded-recovery smoke cases passed, with cleanup passed for all four.
- `environment.json` recorded the source SHA and `worktree_dirty: false`.
- Archive: `art025-ec2-smoke-764e778.tar.gz`.
- SHA-256: `e6fe26befd825284765da8f1bf93b26b0ac70ac983f23d23c541b599da74b01a`.

The matrix and smoke used an existing four-vCPU VM with the experiment's per-container limit of 0.5 CPU, 128 MiB memory, and 64 PIDs. The matrix ran all seven scenarios three times. These results are lab-validation evidence, not production measurements.
