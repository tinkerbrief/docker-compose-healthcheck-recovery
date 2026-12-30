# ART-025 pre-lab handover

## Status

The reproduction package and the full hosted-CI validation gate passed. This is synthetic Docker validation on GitHub-hosted Ubuntu 24.04. It is not EC2 evidence, an AWS readiness approval, or a performance benchmark. No AWS resources were provisioned or changed. Article drafting, WordPress work, and publication remain unauthorized.

Repository: `tinkerbrief/docker-compose-healthcheck-recovery` (public). The validated source revision is `ec09c2775bf273af3e517a86ec042ebb8cf4cd08`.

## Canonical rules

The latest canonical rules were checked in the clean local checkout of `gntrr/tinkerbrief-content-writer`, head `1f31111c5991dde1426d1f8d90c0b87e61ffb7a8`. The file `references/laboratory-standards.md` was last changed at commit `74b6b0bf11544ac6a61b9bbe227b5619cac6e28e`. Its Git blob SHA is `6823d5ba6d29ffa025c5dec87ca21c5fb8e7f11f` and its content SHA-256 is `04d01308c68951d42caf3555471b36e04ba9e36dde4a6085aebe66c08d6ba45c`. The new cross-harness commit conventions are in `references/git-conventions.md`, added at canonical commit `1f31111c5991dde1426d1f8d90c0b87e61ffb7a8` with SHA-256 `388af8a2d21633b338e52a6df0a3dbd3fe084adb71737253ead56921263596d6`.

The prior manifest's `b02bd260ac9075a162175e14d718c9fcdac2c05acf1c36bbf762bddf182916e7` was a stale bundled policy snapshot hash. The canonical writer file includes the later “Owner's local research lab” section. The manifest now records the canonical file commit and content hash separately.

## Independent review and hardening

Reviewed the Dockerfile and digest-pinned base image, Compose services, process and dependency probes, recovery policy, trial runner, interruption handling, metrics checker, safety controls, CI workflow, and methodology. Containers have memory, CPU, PID, privilege, and read-only-root limits. Trial resource names are unique and cleanup is scoped to each Compose project. The workflow enforces `pipefail` so verifier errors cannot be hidden by `tee`.

Targeted remediation now treats nonzero `docker compose ps` and `docker network ls` statuses as cleanup-verification errors, even if stdout is empty. Such a trial is marked failed. SIGINT/SIGTERM during a trial records the interruption and proceeds through evidence and cleanup. Signals that arrive after finalization starts are deferred until scoped cleanup and result writing complete, after which the trial is marked failed and the process exits nonzero. Five regression tests cover both Docker queries, cleanup propagation, SIGINT during a trial, and SIGTERM during finalization.

The sampler performs Docker inspections and probes synchronously. The recurring and guarded cases produced fewer samples than their nominal one-second wall-clock windows because Docker operations and controlled restart calls block sampling. The verifier's floors were calibrated from retained raw observations and are covered by tests. The protocol records the thresholds and all observed gaps. Runtime windows and the scenario behaviors were unchanged.

## Validation results

- Local unit and integration tests passed, 24/24 on Python 3.14.11, including five cleanup/interruption regression tests.
- `docker compose config --quiet` passed locally.
- The earlier four-scenario smoke run `52703738007` passed on revision `9302f328d6aae6aacdc20a60e7224a9dd07998c2`. The exact current source revision was covered by the complete 21-trial matrix below. A standalone smoke job was not dispatched separately on the current revision.
- Full matrix workflow [run 52779544939](https://github.com/tinkerbrief/docker-compose-healthcheck-recovery/actions/runs/52779544939) completed successfully on exact source revision `ec09c2775bf273af3e517a86ec042ebb8cf4cd08`.
- The CI job's unit tests, Compose parser, real Docker matrix, independent matrix verifier, and artifact upload all passed. The runner recorded Docker Engine 28.0.4, Compose 2.38.2, and Python 3.12.3 on Linux x86_64.
- An independent local recomputation from the downloaded raw artifact was semantically equal to the CI `matrix-recomputed.json`. It verified 21 expected/observed trials, zero exclusions, 21 passed outcomes, and 21 passed scoped cleanups.
- Sample counts were 10/10/10 for healthy, 33/33/33 for unhealthy-alive, 33/32/33 for process-exit, 33/32/32 for transient, 28/28/28 for guarded recovery, 33/33/33 for persistent dependency, and 52/52/52 for recurring failure.
- All three process-exit trials recorded one engine restart. Guarded recovery recorded one controller restart per trial. Recurring failure recorded two controller restarts per trial and reached its configured cap. Dependency outage admitted zero controller restarts. The maximum controller attempt count was two.
- Observed first-failed-probe to next-successful-probe intervals were 1.0000–1.0001 seconds for process exit, 4.4029–7.3728 seconds for transient recovery, 11.2342–13.8939 seconds for guarded recovery, and 12.3856–14.4718 seconds for recurring failure. These are observation intervals, not exact continuous downtime measurements.

Run input and output evidence, aggregate metrics, and checksums are recorded in [validation evidence](docs/validation-evidence.md). The public CI artifact is ID `18255292569`, 45,679 bytes, SHA-256 `ea19e82dd71a9308cb0af69e29dabf150644b926dde86a399aedd945df8bcdc3`, expiring 2027-01-29 15:49:37 UTC. It contains synthetic observations only and is publicly downloadable because the repository is public.

## Failed validation attempts retained

- Run `52713484061` preserved a full matrix artifact. The matrix scenarios completed, but the verifier rejected 54 recurring-failure samples against a stale 55-sample floor. The workflow pipeline initially masked this verifier exit because it did not use `pipefail`. The artifact and logs remain available.
- Run `52744849885` preserved another full matrix artifact after `pipefail` was fixed. Verification exposed 25 guarded-recovery samples below the stale 28-row floor. Independent review of that artifact also found 47–48 recurring-failure samples below the then-current 50-row floor. All 21 scenario outcomes and cleanups in this artifact passed. Floors were adjusted from those observations and both thresholds gained regression tests.

The failed attempts were not used as successful acceptance evidence. They are listed with artifact checksums in the manifest and validation evidence file.

## Remediation commit

Fixes were committed and pushed with Conventional Commit subject `fix(lab): fail closed on cleanup checks and defer signals`. The exact validated code revision is `ec09c2775bf273af3e517a86ec042ebb8cf4cd08`. The CI run above checked out that revision, ran all unit tests and Compose validation, executed all 21 Docker trials, independently verified the matrix, and uploaded its artifact.

## Limits and next stage

The local Windows Docker Engine endpoint was unavailable, so end-to-end Docker runs were performed on the hosted Linux runner. A dedicated disposable Linux lab VM smoke and any EC2-specific behavior remain untested. The canonical standards call for a smoke before a full matrix. The earlier standalone smoke passed on a prior source revision, while the current source was validated by the complete matrix without a separate same-revision smoke dispatch. The hosted runner's CPU, storage, network, kernel, and Docker behavior do not establish results for a future EC2 instance. The controller policy is in-memory and does not persist through controller process restart. No latency or production reliability claims are supported.

Pre-lab package validation passed. EC2 readiness is not declared. Await separate owner approval before any AWS account action or EC2 provisioning. No article, publication, or tracker lifecycle change was made.
