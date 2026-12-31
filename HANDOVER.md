# ART-025 lab handover

## Status

**Lab validation is complete.** The latest source revision passed the hosted 21-trial CI matrix. The existing EC2 VM completed a real Docker 21-trial matrix on the preceding experiment revision and a four-scenario smoke on the latest revision. Unit tests, Compose validation, cleanup checks, and independent matrix verification passed.

The package is ready for a separate content-production stage. This handover does not authorize article drafting, WordPress changes, or publication. No article work was performed.

Repository `tinkerbrief/docker-compose-healthcheck-recovery` remains public. Latest source revision is `764e77832fb538d4ab18c6289e6a2f4fbea109ad`.

## Canonical rules

The latest canonical rules were checked in the clean local checkout of `gntrr/tinkerbrief-content-writer`, head `1f31111c5991dde1426d1f8d90c0b87e61ffb7a8`. `references/laboratory-standards.md` was last changed at `74b6b0bf11544ac6a61b9bbe227b5619cac6e28e`, blob `6823d5ba6d29ffa025c5dec87ca21c5fb8e7f11f`, content SHA-256 `04d01308c68951d42caf3555471b36e04ba9e36dde4a6085aebe66c08d6ba45c`. Cross-harness commit conventions are in `references/git-conventions.md`, added at canonical commit `1f31111c5991dde1426d1f8d90c0b87e61ffb7a8`, SHA-256 `388af8a2d21633b338e52a6df0a3dbd3fe084adb71737253ead56921263596d6`.

The former manifest hash `b02bd260ac9075a162175e14d718c9fcdac2c05acf1c36bbf762bddf182916e7` was from a stale bundled policy snapshot. The manifest records the canonical file hash and commit separately.

## Source review and remediation

The independent audit covered the Compose services and resource limits, pinned base image, health and work probes, recovery policy, dependency outage behavior, interruption handling, cleanup, metrics verifier, CI workflow, and experimental protocol.

Work observations now originate from the lab host and target the container on its isolated Compose bridge. The HTTP endpoint and one-second sampling cadence remain unchanged. This avoids launching a Python observation client inside the target's 0.5-CPU quota. Health checks and fault injection remain container-local.

Cleanup verification fails closed when Docker inspection commands return nonzero status. SIGINT and SIGTERM preserve trial evidence and proceed through scoped cleanup. A signal during finalization is deferred until evidence writing and cleanup finish. Source revision collection now uses an explicit Git safe-directory setting and fails closed when source identity cannot be recorded.

The new source-metadata regression tests are included in the 31-test suite. Code commits used Conventional Commit subjects, including `fix(lab): probe work endpoint from host` and `fix(lab): record source revision under SSM`.

## Hosted CI result on the latest source

GitHub Actions run [52950421734](https://github.com/tinkerbrief/docker-compose-healthcheck-recovery/actions/runs/52950421734) passed on exact SHA `764e77832fb538d4ab18c6289e6a2f4fbea109ad` using a standard `ubuntu-24.04` hosted runner. It passed 31 unit and integration tests, Compose validation, all 21 Docker trials, the independent matrix verifier, and evidence upload. Duration was 27m 52s.

Artifact ID `18325047707` is `docker-matrix-observations`, 46,876 bytes, SHA-256 `a4d42fb06203608f879997d9ccee41e7581c705db75551fd668593a384fbb454`. It expires 2027-01-30 11:12:49 UTC.

GitHub documents standard hosted runner use as free for public repositories. The workflow used no larger runner.

## Existing EC2 lab result

The already-existing Ubuntu 24.04 `t3.xlarge` in `ap-southeast-1` was used. No EC2 instance or EBS volume was created. Runtime was Python 3.12.3, Docker Engine 29.1.3, Compose 2.40.3, four vCPUs. Each service remained capped at 128 MiB, 0.5 CPU, and 64 PIDs.

The full matrix in `results/run-20261231T084709Z-5777e9b3` passed independent recomputation with 21 expected and observed trials, zero exclusions, 21 passed outcomes, and 21 passed cleanups. It ran on source revision `e5881484afc3a42806c63ddc75269155eab950a2`, which an SSM preflight verified before invocation.

| Scenario | Samples by repeat | Successful probes | Failed or unavailable probes | Controller restarts |
| --- | --- | ---: | ---: | ---: |
| Healthy | 10, 10, 10 | 30 | 0 | 0 |
| Unhealthy while running | 33, 31, 32 | 0 | 96 | 0 |
| Internal process exit | 33, 31, 33 | 93 | 4 | 0 |
| Transient failure | 33, 31, 32 | 78 | 18 | 0 |
| Guarded recovery | 28, 27, 28 | 54 | 29 | 3 |
| Persistent dependency outage | 34, 33, 34 | 0 | 101 | 0 |
| Recurring target failure | 54, 53, 53 | 37 | 123 | 6 |
| **Total** | **663** | **292** | **371** | **9** |

Every process-exit trial recorded one engine restart. Guarded recovery recorded one controller restart per trial. Recurring failure recorded two controller restarts per trial and reached the configured limit. Dependency outage suppressed controller restarts. Observed first-failed-probe to next-successful-probe intervals were 2.0003–2.3934 seconds for process exit, 4.7170–7.3731 seconds for transient failure, 14.0510–15.4083 seconds for guarded recovery, and 13.9126–14.9801 seconds for recurring failure. These are observation-to-observation intervals rather than continuous downtime measurements.

The matrix archive is committed at `evidence/ec2/art025-ec2-matrix-e5881484.tar.gz`, SHA-256 `c6c450fa2495b1ab99e082ac630a098ed3b08b2456bf121a56cce012de5e1cd3`. Its raw `environment.json` contains null revision and worktree fields because SSM ran as root against an `ubuntu`-owned checkout. The preflight verified the exact revision, and no source code changed during the matrix. The raw metadata is preserved as recorded.

On latest source `764e77832fb538d4ab18c6289e6a2f4fbea109ad`, the existing EC2 VM passed 31/31 unit and integration tests, Compose validation, and all four smoke scenarios with 4/4 cleanup checks. Its environment metadata recorded the exact source revision and a clean worktree. The archive is `evidence/ec2/art025-ec2-smoke-764e778.tar.gz`, SHA-256 `e6fe26befd825284765da8f1bf93b26b0ac70ac983f23d23c541b599da74b01a`.

The latest source differs from the EC2 full-matrix source only in Git provenance capture and its regression tests. Measurement, timing, fault, recovery, and cleanup behavior did not change. The latest source passed a full 21-trial hosted matrix and an EC2 smoke.

## AWS and cost status

The existing VM is stopped. The temporary operator-only TCP/22 ingress rule was revoked. The attached EBS volume was retained. The SSM instance profile remains attached so the owner can resume management through Session Manager without reopening SSH.

No new AWS instance or volume was provisioned. Hosted CI used a free standard public-repository runner. A prior account preflight observed an active paid plan and approximately USD 99.9999 in credits. The final billing ledger was not re-read. The AWS VM's elapsed runtime can use account credits, and its attached EBS storage can continue to incur existing charges while the VM is stopped.

## Remaining limitations

- These are controlled synthetic Docker scenarios, not production reliability or performance measurements.
- The EC2 full matrix ran on `e588148`. The latest `764e778` source passed a full hosted CI matrix and an EC2 smoke. Its code delta is limited to source metadata collection and associated tests.
- The EC2 matrix's raw environment file has null Git metadata. The preflight source check and later exact-source smoke are recorded separately.
- Recovery-controller state remains in memory and is not durable across controller process restarts.
- The transient scenario is deterministic and does not model arbitrary natural failures.
- No article, WordPress update, publication, or master-tracker lifecycle change was made.

## Final assessment

ART-025 lab validation is complete. The reproduction package and evidence are ready for the next content-production stage. The lab results do not establish production behavior or an AWS production-readiness claim.
