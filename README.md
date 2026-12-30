# Docker Compose healthcheck and guarded recovery

Pre-lab reproduction package for TinkerBrief opportunity O9. This is a synthetic reliability experiment, not a production auto-healing tool. No cloud results have been captured yet.

## Safety
Run only on a disposable, dedicated Docker host. No production daemon, data or credentials. No ports are published, no Docker socket is mounted, and the synthetic fault control listener is container-loopback only. Docker host access is privileged; the controller runs from the authorized operator host and checks the dedicated Compose project plus explicit opt-in label. All trial projects have a unique `tb025-` prefix. Never use global prune commands. AWS provisioning and account changes are intentionally out of scope.

## Prerequisites
Linux x86-64, Python 3.10+, Docker Engine and Docker Compose v2 with `up --wait` support. Proposed target: Ubuntu 24.04 LTS, 2 vCPU/2 GiB. Internet access is needed to pull the version-tagged base image. Record the actual image ID; resolve and lock the registry digest before the final cloud experiment. Do not treat a tag as immutable.

```sh
bash scripts/preflight.sh
python3 -m lab.run --confirm-isolated-lab --mode smoke
# Only after smoke evidence is reviewed and full lab execution is approved:
python3 -m lab.run --confirm-isolated-lab --mode matrix
```

The local smoke starts four isolated trial projects. The full matrix covers seven cases, three repetitions, and alternating order. It takes several minutes; image builds, timeouts and cleanup add time. On an interrupted run use the exact project printed in result metadata (or identify it from its Compose project labels); verify that it belongs to this lab before running `docker compose -p <verified-project> -f compose.yaml down --remove-orphans`. Never delete unrelated resources.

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

Run the independent summary checker against each captured run before interpreting it. Keep raw artifacts private until sanitized, preserve commit provenance, and do not publish unreviewed observations.

The GitHub Actions workflow is manual-only to avoid automatically consuming private-repository runner minutes. Check quota before dispatch. Recompute descriptive metrics with `python3 -m lab.summarize results/<run-directory>`.

See [methodology](docs/methodology.md) and [handover](HANDOVER.md).
