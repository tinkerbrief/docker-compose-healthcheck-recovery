"""Bounded isolated Compose experiment. Refuses non-local Docker endpoints."""
import argparse
import csv
import datetime as dt
import ipaddress
import json
import os
from pathlib import Path
import platform
import re
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from lab.policy import Policy

ROOT = Path(__file__).resolve().parents[1]
CASES = ("healthy", "unhealthy_alive", "process_exit", "transient",
         "guarded_recovery", "persistent_dependency", "recurring_failure")
FIELDS = ["case", "repeat", "elapsed_s", "sample_s", "health", "running",
          "dependency", "engine_restart_count", "started_at", "work_status",
          "action", "controller_attempts"]


class InterruptController:
    """Capture a stop request and defer later signals during evidence finalization."""
    def __init__(self):
        self.pending_signal = None
        self.signal_phase = None
        self.finalizing = False
        self.phase = "between_trials"

    def begin_trial(self):
        if self.pending_signal is not None:
            raise InterruptedError(f"received signal {self.pending_signal}; stopping before next trial")
        self.phase = "trial"
        self.finalizing = False

    def begin_finalization(self):
        self.phase = "finalization"
        self.finalizing = True

    def finish_trial(self):
        if self.pending_signal is None:
            self.phase = "between_trials"
            self.finalizing = False

    def handle(self, signum, _frame):
        if self.pending_signal is None:
            self.pending_signal = signum
            self.signal_phase = self.phase
        if self.finalizing:
            return
        self.begin_finalization()
        raise InterruptedError(f"received signal {signum}; preserving trial evidence")

    def mark_interrupted(self, result):
        if self.pending_signal is None:
            return
        try:
            name = signal.Signals(self.pending_signal).name
        except ValueError:
            name = str(self.pending_signal)
        result["status"] = "failed"
        result["interruption"] = {"signal": name, "phase": self.signal_phase}


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def cmd(arguments, timeout=30, check=True):
    p = subprocess.run(arguments, cwd=ROOT, text=True, capture_output=True,
                       timeout=timeout)
    if check and p.returncode:
        raise RuntimeError(f"{arguments[0]} command failed ({p.returncode}): {p.stderr[-1500:]}")
    return p

def source_metadata():
    safe_directory = f"safe.directory={ROOT}"
    revision = cmd(["git", "-c", safe_directory, "rev-parse", "HEAD"], check=False)
    dirty = cmd(["git", "-c", safe_directory, "status", "--porcelain"], check=False)
    if revision.returncode:
        raise RuntimeError(f"could not record source revision: {revision.stderr[-1000:]}")
    if dirty.returncode:
        raise RuntimeError(f"could not inspect source worktree: {dirty.stderr[-1000:]}")
    return revision.stdout.strip(), bool(dirty.stdout.strip())

def local_docker():
    if os.getenv("DOCKER_HOST") or os.getenv("DOCKER_CONTEXT"):
        raise RuntimeError("unset DOCKER_HOST and DOCKER_CONTEXT; use a dedicated local daemon")
    value = cmd(["docker", "context", "inspect", "--format", "{{json .Endpoints.docker.Host}}"]).stdout
    endpoint = json.loads(value)
    if endpoint not in ("unix:///var/run/docker.sock", "npipe:////./pipe/docker_engine"):
        raise RuntimeError(f"unsupported Docker endpoint: {endpoint}")
    info = cmd(["docker", "info", "--format", "{{.ServerVersion}}|{{.OSType}}|{{.Architecture}}|{{.MemTotal}}|{{.NCPU}}"])
    parts = info.stdout.strip().split("|")
    if len(parts) != 5 or parts[1] != "linux" or parts[2] != "x86_64":
        raise RuntimeError(f"expected Linux x86_64 Docker Engine, got {info.stdout.strip()!r}")
    return parts

class Lab:
    def __init__(self, project, directory):
        if not re.fullmatch(r"tb025-[a-z0-9-]+", project):
            raise ValueError("invalid isolated project")
        self.project, self.directory = project, directory
        self.base = ["docker", "compose", "-p", project, "-f", str(ROOT / "compose.yaml")]

    def compose(self, *args, **kwargs):
        return cmd(self.base + list(args), **kwargs)

    def inspect(self, service):
        cid = self.compose("ps", "-a", "-q", service).stdout.strip()
        if not re.fullmatch(r"[0-9a-f]{12,64}", cid):
            raise RuntimeError("expected exactly one lab container")
        data = json.loads(cmd(["docker", "inspect", cid]).stdout)[0]
        labels = data["Config"]["Labels"]
        if (labels.get("com.docker.compose.project") != self.project
                or labels.get("com.docker.compose.service") != service):
            raise RuntimeError("container/project identity mismatch")
        if service == "target" and labels.get("io.tinkerbrief.lab.recovery") != "true":
            raise RuntimeError("target missing opt-in label")
        network_name = f"{self.project}_default"
        network = data.get("NetworkSettings", {}).get("Networks", {}).get(network_name)
        if not network:
            raise RuntimeError(f"container missing isolated project network {network_name}")
        try:
            address = ipaddress.ip_address(network.get("IPAddress", ""))
        except ValueError as exc:
            raise RuntimeError(f"container has invalid IPv4 address on {network_name}") from exc
        if address.version != 4:
            raise RuntimeError(f"container has no IPv4 address on {network_name}")
        state = data["State"]
        return {"health": state.get("Health", {}).get("Status", "unknown"),
                "running": state["Running"], "count": data["RestartCount"],
                "started_at": state["StartedAt"], "image_id": data["Image"],
                "ip_address": str(address)}

    def probe(self, service, action, ip_address=None):
        if action in ("health", "work"):
            if ip_address is None:
                ip_address = self.inspect(service)["ip_address"]
            path = "healthz" if action == "health" else "work"
            request = urllib.request.Request(f"http://{ip_address}:8000/{path}")
            try:
                with urllib.request.urlopen(request, timeout=2) as response:
                    return response.status
            except urllib.error.HTTPError as exc:
                try:
                    return exc.code
                finally:
                    exc.close()
            except (OSError, urllib.error.URLError):
                return 0
        p = self.compose("exec", "-T", service, "python", "-m", "app.probe", action,
                         check=False, timeout=8)
        try:
            status = json.loads(p.stdout.strip())["status"]
        except (ValueError, KeyError):
            raise RuntimeError(f"fault action failed: {action}")
        if p.returncode or status not in (200, 202):
            raise RuntimeError(f"fault action failed: {action} ({status})")
        return status

    def wait_health(self, service, desired, timeout=40):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.inspect(service)["health"] == desired:
                return
            time.sleep(0.5)
        raise TimeoutError(f"{service} did not reach {desired}")

    def cleanup(self):
        return self.compose("down", "--remove-orphans", timeout=60, check=False)

    def remaining_resources(self):
        containers_result = self.compose("ps", "-a", "-q", check=False)
        if containers_result.returncode:
            detail = containers_result.stderr.strip() or "no stderr output"
            raise RuntimeError(
                f"docker compose ps cleanup verification failed "
                f"({containers_result.returncode}): {detail[-1000:]}"
            )
        networks_result = cmd(["docker", "network", "ls", "--filter",
                               f"label=com.docker.compose.project={self.project}", "-q"], check=False)
        if networks_result.returncode:
            detail = networks_result.stderr.strip() or "no stderr output"
            raise RuntimeError(
                f"docker network ls cleanup verification failed "
                f"({networks_result.returncode}): {detail[-1000:]}"
            )
        return containers_result.stdout.strip(), networks_result.stdout.strip()


def run_case(case, repeat, root, interruptions=None):
    interruptions = interruptions or InterruptController()
    interruptions.begin_trial()
    project = "tb025-" + uuid.uuid4().hex[:12]
    directory = root / f"{repeat:02d}-{case}"
    directory.mkdir()
    lab = Lab(project, directory)
    result = {"case": case, "repeat": repeat, "status": "failed", "project": project,
              "started_utc": now(), "cleanup": "pending"}
    policy = Policy()
    rows = []
    try:
        lab.compose("up", "-d", "--build", "--wait", "--wait-timeout", "60", timeout=240)
        initial = lab.inspect("target")
        result["initial"] = initial
        result["dependency_initial"] = lab.inspect("dependency")
        if lab.probe("target", "work", initial["ip_address"]) != 200:
            raise RuntimeError("functional baseline failed")
        # Let the restart policy's successful-start interval elapse.
        time.sleep(11)
        start = time.monotonic()
        if case in ("unhealthy_alive", "transient", "guarded_recovery", "recurring_failure"):
            lab.probe("target", "fail")
        elif case == "process_exit":
            lab.probe("target", "exit")
        elif case == "persistent_dependency":
            lab.probe("dependency", "fail")
        transient_recovered = False
        ever_unhealthy = False
        duration = 65 if case == "recurring_failure" else (34 if case != "healthy" else 10)
        reinjected_after = 0
        guarded = case in ("transient", "guarded_recovery", "persistent_dependency", "recurring_failure")
        while time.monotonic() - start < duration:
            sample_start = time.monotonic()
            target = lab.inspect("target")
            dep = lab.inspect("dependency")
            status = lab.probe("target", "work", target["ip_address"]) if target["running"] else 0
            elapsed = sample_start - start
            action = "observe"
            if target["health"] == "unhealthy":
                ever_unhealthy = True
            if case == "transient" and ever_unhealthy and not transient_recovered:
                lab.probe("target", "recover")
                transient_recovered = True
                policy.consecutive = 0
                action = "inject_recovery"
            elif case == "recurring_failure" and target["health"] == "healthy" and policy.attempts > reinjected_after:
                lab.probe("target", "fail")
                reinjected_after = policy.attempts
                action = "reinject_recurring_failure"
            elif guarded:
                action = policy.observe(elapsed, target["health"], dep["health"], target["running"])
                if action == "restart":
                    # Recheck identity/opt-in immediately before calling Compose.
                    lab.inspect("target")
                    lab.compose("restart", "--timeout", "5", "target", timeout=20)
            row = [case, repeat, round(elapsed, 4), round(time.monotonic()-sample_start, 4),
                   target["health"], target["running"], dep["health"], target["count"],
                   target["started_at"], status, action, policy.attempts]
            rows.append(dict(zip(FIELDS, row)))
            time.sleep(max(0, 1 - (time.monotonic()-sample_start)))
        final = lab.inspect("target")
        result["final"] = final
        observed_restart = final["started_at"] != initial["started_at"]
        work_ok = lab.probe("target", "work", final["ip_address"]) == 200
        expected = {
            "healthy": not observed_restart and work_ok and not ever_unhealthy,
            "unhealthy_alive": ever_unhealthy and not observed_restart and final["running"] and not work_ok,
            "process_exit": observed_restart and final["count"] > initial["count"] and work_ok,
            "transient": ever_unhealthy and transient_recovered and work_ok and policy.attempts == 0,
            "guarded_recovery": ever_unhealthy and observed_restart and work_ok and policy.attempts == 1,
            "persistent_dependency": ever_unhealthy and not observed_restart and not work_ok and policy.attempts == 0,
            "recurring_failure": ever_unhealthy and observed_restart and not work_ok and policy.attempts == 2 and any(r["action"] == "cap" for r in rows),
        }[case]
        result.update(status="passed" if expected else "failed", observed_restart=observed_restart,
                      end_work_healthy=work_ok, ever_unhealthy=ever_unhealthy,
                      controller_attempts=policy.attempts, sample_count=len(rows))
        interruptions.begin_finalization()
    except Exception as exc:
        result["error"] = str(exc)
        interruptions.begin_finalization()
    finally:
        interruptions.begin_finalization()
        try:
            with (directory / "samples.csv").open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows(rows)
        except Exception as exc:
            result["samples_write_error"] = str(exc)
            result["status"] = "failed"
        try:
            logs = lab.compose("logs", "--no-color", timeout=20, check=False)
            (directory / "compose.log").write_text(logs.stdout + logs.stderr)
        except Exception as exc:
            result["log_error"] = str(exc)
        try:
            cleaned = lab.cleanup()
            remaining_containers, remaining_networks = lab.remaining_resources()
            result["cleanup"] = "passed" if cleaned.returncode == 0 and not remaining_containers and not remaining_networks else "failed"
            result["remaining_containers"] = remaining_containers.splitlines() if remaining_containers else []
            result["remaining_networks"] = remaining_networks.splitlines() if remaining_networks else []
        except Exception as exc:
            result["cleanup"] = "failed"
            result["cleanup_error"] = str(exc)
        if result["cleanup"] != "passed":
            result["status"] = "failed"
        interruptions.mark_interrupted(result)
        result["ended_utc"] = now()
        try:
            (directory / "result.json").write_text(json.dumps(result, indent=2)+"\n")
        except Exception as exc:
            result["result_write_error"] = str(exc)
            result["status"] = "failed"
    return result

def _run_experiment(args, interruptions):
    docker_info = local_docker()
    out = Path(args.output) / ("run-" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8])
    out.mkdir(parents=True)
    cases = ("healthy", "unhealthy_alive", "process_exit", "guarded_recovery") if args.mode == "smoke" else CASES
    repeats = 1 if args.mode == "smoke" else 3
    order = [list(cases if repeat % 2 else tuple(reversed(cases))) for repeat in range(1, repeats + 1)]
    revision, worktree_dirty = source_metadata()
    metadata = {"started_utc": now(), "mode": args.mode, "revision": revision,
                "worktree_dirty": worktree_dirty,
                "os": platform.platform(), "python": platform.python_version(), "cpu_count": os.cpu_count(),
                "docker": docker_info[0], "docker_os": docker_info[1], "docker_architecture": docker_info[2],
                "docker_memory_bytes": int(docker_info[3]), "docker_cpu_count": int(docker_info[4]),
                "compose": cmd(["docker", "compose", "version", "--short"]).stdout.strip(),
                "github_run_id": os.getenv("GITHUB_RUN_ID"), "github_run_attempt": os.getenv("GITHUB_RUN_ATTEMPT"),
                "runner_name": os.getenv("RUNNER_NAME"), "trial_plan": order,
                "sampling_interval_s": 1, "resource_limits": {"memory": "128m", "cpus": 0.5, "pids": 64}}
    (out/"environment.json").write_text(json.dumps(metadata, indent=2)+"\n")
    results = []
    for repeat in range(1, repeats+1):
        for case in order[repeat - 1]:
            print(f"{repeat}: {case}", flush=True)
            result = run_case(case, repeat, out, interruptions)
            interruptions.mark_interrupted(result)
            trial_path = out / f"{repeat:02d}-{case}" / "result.json"
            if result.get("interruption"):
                trial_path.write_text(json.dumps(result, indent=2)+"\n")
            results.append(result)
            (out/"summary.json").write_text(json.dumps(results, indent=2)+"\n")
            if interruptions.pending_signal is not None:
                return 128 + int(interruptions.pending_signal)
            if result["status"] != "passed":
                print(f"FAILED: {out}; inspect result before continuing", file=sys.stderr)
                return 1
            interruptions.finish_trial()
    print(f"Raw observations saved in {out}")
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm-isolated-lab", action="store_true", required=True)
    parser.add_argument("--mode", choices=["smoke", "matrix"], default="smoke")
    parser.add_argument("--output", default="results")
    args = parser.parse_args()
    interruptions = InterruptController()
    signal.signal(signal.SIGINT, interruptions.handle)
    signal.signal(signal.SIGTERM, interruptions.handle)
    try:
        return _run_experiment(args, interruptions)
    except InterruptedError as exc:
        print(str(exc), file=sys.stderr)
        return 128 + int(interruptions.pending_signal or signal.SIGINT)


if __name__ == "__main__":
    raise SystemExit(main())
