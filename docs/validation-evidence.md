# ART-025 pre-lab validation evidence

Canonical rules were synchronized from `gntrr/tinkerbrief-content-writer` head `1f31111c5991dde1426d1f8d90c0b87e61ffb7a8`. The laboratory standards file remains SHA-256 `04d01308c68951d42caf3555471b36e04ba9e36dde4a6085aebe66c08d6ba45c`. Cross-harness commit rules were added at that head.

## Successful run

- GitHub Actions run: [52779544939](https://github.com/tinkerbrief/docker-compose-healthcheck-recovery/actions/runs/52779544939)
- Mode: manual full matrix on `ubuntu-24.04`
- Exact source revision: `ec09c2775bf273af3e517a86ec042ebb8cf4cd08`
- Recorded environment: Linux x86_64, Docker Engine 28.0.4, Compose 2.38.2, Python 3.12.3, four vCPUs, 16,760,320,000 bytes Docker-reported memory
- CI job: unit tests passed, `docker compose config --quiet` passed, all 21 Docker trials passed, independent matrix verifier passed, artifact upload passed
- Local tests on the same source: 24/24 passed on Python 3.14.11. Local Compose configuration validation and Python compilation passed.
- Five runner regressions verify nonzero container/network inspection fails cleanup, the cleanup failure marks a trial failed, SIGINT during a trial preserves evidence, and SIGTERM during finalization is deferred until evidence and cleanup complete.
- The earlier standalone four-scenario smoke run `52703738007` passed on source revision `9302f328d6aae6aacdc20a60e7224a9dd07998c2`. The current source revision was covered by the full matrix below, without a separate same-revision smoke workflow dispatch.

## Recomputed matrix

The raw artifact was downloaded and recomputed locally with `python -m lab.summarize --matrix`. The resulting JSON was semantically equal to the verifier JSON uploaded by CI. Coverage was 21/21, exclusions were 0, all 21 result records passed, and all 21 scoped cleanup records passed.

| Scenario | Trial sample counts | Successful work probes | Failed or unavailable probes | Controller restarts | Maximum controller attempts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Healthy | 10, 10, 10 | 30 | 0 | 0 | 0 |
| Unhealthy while running | 33, 33, 33 | 0 | 99 | 0 | 0 |
| Internal process exit | 33, 32, 33 | 95 | 3 | 0 | 0 |
| Transient failure | 33, 32, 32 | 79 | 18 | 0 | 0 |
| Guarded recovery | 28, 28, 28 | 63 | 21 | 3 | 1 |
| Persistent dependency outage | 33, 33, 33 | 0 | 99 | 0 | 0 |
| Recurring target failure | 52, 52, 52 | 42 | 114 | 6 | 2 |
| **Total** | **663** | **309** | **354** | **9** | **2** |

The process-exit scenario had one engine restart per repetition. Guarded recovery had one controller restart per repetition. Recurring failure had two controller restarts per repetition and reached the cap. The dependency outage suppressed all controller restarts. All cleanup checks passed.

The observed first-failed-probe to next-successful-probe intervals were 1.0000–1.0001 seconds for process exit, 4.4029–7.3728 seconds for transient recovery, 11.2342–13.8939 seconds for guarded recovery, and 12.3856–14.4718 seconds for recurring failure. These figures are differences between observations. They do not claim exact continuous downtime. Scenarios designed to remain failed did not have a next successful probe.

## Artifact checksums

Successful artifact ID `18255292569`, file name `docker-matrix-observations`, size 45,679 bytes, created 2026-12-30 15:49:38 UTC, expiry 2027-01-29 15:49:37 UTC.

| Evidence item | SHA-256 |
| --- | --- |
| Downloaded artifact ZIP | `ea19e82dd71a9308cb0af69e29dabf150644b926dde86a399aedd945df8bcdc3` |
| `environment.json` | `1b6eef0badce796487c062863c61c90e3b6edf17071c2fde0dc5c3969e789b6f` |
| `matrix-recomputed.json` | `8d87443a0f4f47d68ed01ad9688e0a977ec334b53143f3e778b5efbcf0536fa7` |
| `summary.json` | `ad277c49ab430955a7ea00817d2195efb26e0544a30229cf657e3d4caf1ed5d4` |

Because the repository is public, the artifact is also public. It contains synthetic lab observations, not production or customer data. Standard GitHub-hosted runners for public repositories are free under GitHub's [Actions billing rules](https://docs.github.com/en/billing/concepts/product-billing/github-actions). The workflow used a standard `ubuntu-24.04` runner and no AWS services.

## Preserved unsuccessful runs

| Run | Verifier result | Artifact checksum |
| --- | --- | --- |
| [52713484061](https://github.com/tinkerbrief/docker-compose-healthcheck-recovery/actions/runs/52713484061) | The verifier found 54 recurring-failure samples below the then-current floor of 55. The `tee` pipeline masked the nonzero verifier status. The workflow was corrected to use `pipefail`. | Artifact `18226497379`, SHA-256 `1b0e5d8b3d20fc2629d4eec14d7d43630d7fa7ac6ea7622533e69bd91714c36e` |
| [52744849885](https://github.com/tinkerbrief/docker-compose-healthcheck-recovery/actions/runs/52744849885) | The verifier correctly rejected 25 guarded-recovery samples below 28. Independent review also found 47–48 recurring-failure samples below 50. All trial outcomes and cleanup records passed. | Artifact `18240925264`, SHA-256 `e32919629d78288544547d004df5c2b92807046fd200803accae7e71ab89698a` |

The minimum sample floors were updated from these retained raw observations. Regression tests cover both action-heavy thresholds. The successful run above is the acceptance evidence. Hosted CI validates this package only. It does not substitute for a dedicated lab VM or future EC2 evidence.

## Existing EC2 lab validation

The existing Ubuntu 24.04 lab VM was used for real Docker validation. No EC2 instance or EBS volume was created for this work. The instance was a four-vCPU `t3.xlarge` in `ap-southeast-1`. Its Docker runtime reported four CPUs, Docker Engine 29.1.3, Compose 2.40.3, and Python 3.12.3. Each experiment service retained the protocol limits of 128 MiB, 0.5 CPU, and 64 PIDs.

### Full EC2 matrix

- Run directory: `results/run-20261231T084709Z-5777e9b3`.
- The SSM preflight required exact source revision `e5881484afc3a42806c63ddc75269155eab950a2` before starting the matrix.
- Independent recomputation passed with 21/21 trials, zero exclusions, 21/21 passed outcomes, and 21/21 passed cleanups.
- The matrix produced 663 observations, 292 successful work probes, and 371 failed or unavailable probes.
- Controller restart actions totaled 9. Guarded recovery produced 3 actions, one per trial. Recurring failure produced 6 actions, two per trial, and reached the configured cap in each trial. Dependency outage suppressed all restart actions.
- Each process-exit trial ended with one Docker engine restart. The three isolated trials had independent restart counters.
- The archive in `evidence/ec2/art025-ec2-matrix-e5881484.tar.gz` has SHA-256 `c6c450fa2495b1ab99e082ac630a098ed3b08b2456bf121a56cce012de5e1cd3`.

| Scenario | Sample counts by repeat | Successful probes | Failed or unavailable probes | Controller restarts |
| --- | ---: | ---: | ---: | ---: |
| Healthy | 10, 10, 10 | 30 | 0 | 0 |
| Unhealthy while running | 33, 31, 32 | 0 | 96 | 0 |
| Internal process exit | 33, 31, 33 | 93 | 4 | 0 |
| Transient failure | 33, 31, 32 | 78 | 18 | 0 |
| Guarded recovery | 28, 27, 28 | 54 | 29 | 3 |
| Persistent dependency outage | 34, 33, 34 | 0 | 101 | 0 |
| Recurring target failure | 54, 53, 53 | 37 | 123 | 6 |
| **Total** | **663** | **292** | **371** | **9** |

The observed first-failed-probe to next-successful-probe intervals were 2.0003–2.3934 seconds for process exit, 4.7170–7.3731 seconds for transient recovery, 14.0510–15.4083 seconds for guarded recovery, and 13.9126–14.9801 seconds for recurring failure. These are differences between observations. They are not continuous-downtime measurements. Cases designed to remain failed had no subsequent successful probe.

The matrix archive preserves `environment.json` with `revision: null` and `worktree_dirty: null`. The preflight verified the source revision before invocation, and no source code changed during the matrix. This metadata gap was not silently rewritten. Source metadata collection was fixed in `764e77832fb538d4ab18c6289e6a2f4fbea109ad` and covered by regression tests.

### Current source revision smoke

On `764e77832fb538d4ab18c6289e6a2f4fbea109ad`, 31/31 unit and integration tests passed, Compose validation passed, and the four-scenario EC2 smoke passed with 4/4 cleanup checks. Its environment record correctly contains the source SHA and `worktree_dirty: false`. The archive `evidence/ec2/art025-ec2-smoke-764e778.tar.gz` has SHA-256 `e6fe26befd825284765da8f1bf93b26b0ac70ac983f23d23c541b599da74b01a`.

### Hosted CI on the current source

The final source revision `764e77832fb538d4ab18c6289e6a2f4fbea109ad` passed GitHub Actions run [52950421734](https://github.com/tinkerbrief/docker-compose-healthcheck-recovery/actions/runs/52950421734). The job used standard hosted `ubuntu-24.04`. Its 31 unit/integration tests, Compose configuration check, full 21-trial matrix, independent metrics and coverage verifier, and artifact upload all passed. The run lasted 27m 52s.

The uploaded artifact is ID `18325047707`, name `docker-matrix-observations`, size 46,876 bytes, SHA-256 `a4d42fb06203608f879997d9ccee41e7581c705db75551fd668593a384fbb454`, expiring 2027-01-30 11:12:49 UTC. The run checked out the exact source SHA above.

After validation, the VM was stopped and the temporary operator-only TCP/22 rule was revoked. The EBS volume and its contents were retained. GitHub-hosted standard Ubuntu runners on this public repository are free under the [GitHub Actions billing rules](https://docs.github.com/en/billing/concepts/product-billing/github-actions). AWS charges can still apply for elapsed instance and attached-volume usage. No new instance or volume was provisioned.
