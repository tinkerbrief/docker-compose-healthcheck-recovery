# ART-025 pre-lab validation evidence

Canonical rules were synchronized from `gntrr/tinkerbrief-content-writer` head `1f31111c5991dde1426d1f8d90c0b87e61ffb7a8`. The laboratory standards file remains SHA-256 `04d01308c68951d42caf3555471b36e04ba9e36dde4a6085aebe66c08d6ba45c`. Cross-harness commit rules were added at that head.

## Successful run

- GitHub Actions run: [52755898852](https://github.com/tinkerbrief/docker-compose-healthcheck-recovery/actions/runs/52755898852)
- Mode: manual full matrix on `ubuntu-24.04`
- Exact source revision: `309e32bdcfa485fb0b883576cbb69dc9d1aeb67f`
- Recorded environment: Linux x86_64, Docker Engine 28.0.4, Compose 2.38.2, Python 3.12.3, four vCPUs, 16,759,267,328 bytes Docker-reported memory
- CI job: unit tests passed, `docker compose config --quiet` passed, all 21 Docker trials passed, independent matrix verifier passed, artifact upload passed
- Local tests on the same source: 19/19 passed on Python 3.14.11. Local Compose configuration validation passed.
- The earlier standalone four-scenario smoke run `52703738007` passed on source revision `9302f328d6aae6aacdc20a60e7224a9dd07998c2`. The current source revision was covered by the full matrix below, without a separate same-revision smoke workflow dispatch.

## Recomputed matrix

The raw artifact was downloaded and recomputed locally with `python -m lab.summarize --matrix`. The resulting JSON was semantically equal to the verifier JSON uploaded by CI. Coverage was 21/21, exclusions were 0, all 21 result records passed, and all 21 scoped cleanup records passed.

| Scenario | Trial sample counts | Successful work probes | Failed or unavailable probes | Controller restarts | Maximum controller attempts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Healthy | 10, 10, 10 | 30 | 0 | 0 | 0 |
| Unhealthy while running | 31, 31, 31 | 0 | 93 | 0 | 0 |
| Internal process exit | 31, 31, 31 | 90 | 3 | 0 | 0 |
| Transient failure | 30, 30, 31 | 70 | 21 | 0 | 0 |
| Guarded recovery | 26, 26, 26 | 54 | 24 | 3 | 1 |
| Persistent dependency outage | 32, 31, 31 | 0 | 94 | 0 | 0 |
| Recurring target failure | 48, 48, 49 | 42 | 103 | 6 | 2 |
| **Total** | **624** | **286** | **338** | **9** | **2** |

The process-exit scenario had one engine restart per repetition. Guarded recovery had one controller restart per repetition. Recurring failure had two controller restarts per repetition and reached the cap. The dependency outage suppressed all controller restarts. All cleanup checks passed.

The observed first-failed-probe to next-successful-probe intervals were 1.0001 seconds in each process-exit repetition, 7.7084–7.8967 seconds for transient recovery, 11.7737–14.9182 seconds for guarded recovery, and 11.8891–14.874 seconds for recurring failure. These figures are differences between observations. They do not claim exact continuous downtime. Scenarios designed to remain failed did not have a next successful probe.

## Artifact checksums

Successful artifact ID `18245780185`, file name `docker-matrix-observations`, size 45,295 bytes, created 2026-12-30 13:33:37 UTC, expiry 2027-01-29 13:33:37 UTC.

| Evidence item | SHA-256 |
| --- | --- |
| Downloaded artifact ZIP | `a61b3d43f628f687bc00960cfc0e552339ad398d9619257d71febf691e00c659` |
| `environment.json` | `ba040ad43d88185cfb63567f2a9b4b6ee20d3520d9b70da25ef0657350fade2e` |
| `matrix-recomputed.json` | `2d50f477a2bc261d1d50c2693b9c6c65866382d13c1a5d2e4eeac11107317926` |
| `summary.json` | `2ed4a1cf64d87e7a96d6dbc6d83c70a2e87c8cf4be32195f1232dc0cd18a010e` |

Because the repository is public, the artifact is also public. It contains synthetic lab observations, not production or customer data. Standard GitHub-hosted runners for public repositories are free under GitHub's [Actions billing rules](https://docs.github.com/en/billing/concepts/product-billing/github-actions). The workflow used a standard `ubuntu-24.04` runner and no AWS services.

## Preserved unsuccessful runs

| Run | Verifier result | Artifact checksum |
| --- | --- | --- |
| [52713484061](https://github.com/tinkerbrief/docker-compose-healthcheck-recovery/actions/runs/52713484061) | The verifier found 54 recurring-failure samples below the then-current floor of 55. The `tee` pipeline masked the nonzero verifier status. The workflow was corrected to use `pipefail`. | Artifact `18226497379`, SHA-256 `1b0e5d8b3d20fc2629d4eec14d7d43630d7fa7ac6ea7622533e69bd91714c36e` |
| [52744849885](https://github.com/tinkerbrief/docker-compose-healthcheck-recovery/actions/runs/52744849885) | The verifier correctly rejected 25 guarded-recovery samples below 28. Independent review also found 47–48 recurring-failure samples below 50. All trial outcomes and cleanup records passed. | Artifact `18240925264`, SHA-256 `e32919629d78288544547d004df5c2b92807046fd200803accae7e71ab89698a` |

The minimum sample floors were updated from these retained raw observations. Regression tests cover both action-heavy thresholds. The successful run above is the acceptance evidence. Hosted CI validates this package only. It does not substitute for a dedicated lab VM or future EC2 evidence.
