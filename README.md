# Docker Compose healthcheck and guarded recovery

Pre-lab reproduction package for TinkerBrief opportunity O9. This is a synthetic reliability experiment, not a production auto-healing tool. No cloud results have been captured yet.

## Safety
Run only on a disposable, dedicated Docker host. No production daemon, data or credentials. No ports are published, no Docker socket is mounted, and the synthetic fault control listener is container-loopback only. Docker host access is privileged; the controller runs from the authorized operator host and checks the dedicated Compose project plus explicit opt-in label. All trial projects have a unique `tb025-` prefix. Never use global prune commands. AWS provisioning and account changes are intentionally out of scope.

## Prerequisites
Linux x86-64, Python 3.10+, Docker Engine and Docker Compose v2 with `up --wait` support. The validation workflow pins Ubuntu 24.04. The synthetic service image is pinned to the linux/amd64 manifest digest `sha256:2986c55feb36e6cae00fa1fefb454283e4b33f35e75ff8bdd123b134130be301`. Each service is limited to 128 MiB, 0.5 CPU and 64 PIDs. Internet access is needed to pull the pinned image.

```sh
bash scripts/preflight.sh
python3 -m lab.run --confirm-isolated-lab --mode smoke
# Full matrix, three repeats for each of seven cases
python3 -m lab.run --confirm-isolated-lab --mode matrix
```

The smoke starts four isolated trial projects. The full matrix covers seven cases, three repetitions, and alternating order. On an interrupted run, the current trial writes its CSV, Compose log, result metadata and cleanup status before exit. Cleanup only uses that trial's unique Compose project and verifies that its containers and labeled network are gone. Never delete unrelated resources.

## Experiment scope

| Scenario | Hypothesis (not observed yet) |
|---|---|
| Healthy | No intervention |
| Running but unhealthy | Engine restart policy does not restart an alive unhealthy process |
| Internal process exit | Engine restarts the container under unless-stopped |
| Transient health failure | A self-recovering failure needs no restart |
| Guarded recovery | Sustained target unhealthy state with healthy dependency admits one controlled restart |
| Persistent dependency outage | Dependency-aware guard suppresses a pointless target restart |
| Recurring target fault | Re-inject failure after recovery to test cooldown and two-restart cap |

The controller samples health state rather than treating an HTTP error as proof a restart is desirable. It requires 3 consecutive unhealthy observations, healthy dependency, 12s cooldown and at most 2 controller attempts per trial. The in-memory demo policy is not durable across controller crashes. The transient case intentionally injects recovery upon observing unhealthy state; it is not a claim about arbitrary natural transient timing.

## Evidence
Each run writes environment.json, per-trial samples.csv, compose.log and result.json, and a summary.json. Samples distinguish process state, Docker health, internal work probe result, engine restart count, start timestamp and controller attempts. A deliberate restart need not increment the engine's automatic restart counter. Samples are approximately 1-second cadence and may take longer during Docker operations. Use timestamps and observation gaps when deriving recovery time or failed-probe exposure; these are not exact continuous service downtimes or external network measurements. Keep failed trials and do not extrapolate results to all Docker releases. No latency or performance benchmark is claimed.

Run the independent summary checker against each captured run before interpreting it. The manual GitHub Actions matrix uploads synthetic observations as a workflow artifact. Since this repository is public, that artifact is publicly accessible. It contains no user or production data. Review and preserve the run and artifact before its configured 30-day expiry. No article or benchmark claim is produced from this CI validation.

The GitHub Actions workflow is manual-only to avoid automatically consuming private-repository runner minutes. Check quota before dispatch. Recompute descriptive metrics with `python3 -m lab.summarize results/<run-directory>`.

See [methodology](docs/methodology.md) and [handover](HANDOVER.md).
