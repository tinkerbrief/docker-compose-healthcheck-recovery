"""Independent descriptive recomputation and full-matrix evidence checks."""
import argparse
import csv
import json
from pathlib import Path

CASES = ("healthy", "unhealthy_alive", "process_exit", "transient",
         "guarded_recovery", "persistent_dependency", "recurring_failure")
REQUIRED = ("case", "repeat", "elapsed_s", "sample_s", "health", "running",
            "dependency", "engine_restart_count", "started_at", "work_status",
            "action", "controller_attempts")
# Docker inspection and recovery actions block the sequential sampler. The
# 34-second guarded trial produced 25-26 rows and the 65-second recurring
# trial produced 47-48 rows on the slower repeat. Floors retain about 65% of
# nominal one-second observations while allowing the measured blocking gaps.
MIN_SAMPLES = {"healthy": 8, "guarded_recovery": 22, "recurring_failure": 42}


def summarize(directory):
    report = []
    for path in sorted(directory.glob("*/samples.csv")):
        with path.open(newline="") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            missing = [field for field in REQUIRED if field not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"missing sample columns {missing}: {path}")
        if not rows:
            raise ValueError(f"no sample rows: {path}")
        try:
            timestamps = [float(r["elapsed_s"]) for r in rows]
            statuses = [int(r["work_status"]) for r in rows]
            sample_durations = [float(r["sample_s"]) for r in rows]
            repeats = {int(r["repeat"]) for r in rows}
            cases = {r["case"] for r in rows}
            attempts = [int(r["controller_attempts"]) for r in rows]
            restart_counts = [int(r["engine_restart_count"]) for r in rows]
        except (TypeError, ValueError) as exc:
            raise ValueError(f"invalid numeric sample value: {path}: {exc}") from exc
        if any(b < a for a, b in zip(timestamps, timestamps[1:])):
            raise ValueError(f"non-monotonic samples: {path}")
        if any(v < 0 for v in timestamps + sample_durations + attempts + restart_counts):
            raise ValueError(f"negative measurement value: {path}")
        if len(repeats) != 1 or len(cases) != 1 or path.parent.name != f"{next(iter(repeats)):02d}-{next(iter(cases))}":
            raise ValueError(f"trial identity mismatch: {path}")
        failed = [i for i, status in enumerate(statuses) if status != 200]
        recovery = None
        if failed:
            next_good = next((i for i in range(failed[0]+1, len(rows)) if statuses[i] == 200), None)
            if next_good is not None:
                recovery = round(timestamps[next_good]-timestamps[failed[0]], 4)
        case = next(iter(cases))
        result_path = path.parent / "result.json"
        if not result_path.exists():
            raise ValueError(f"missing result metadata: {result_path}")
        result = json.loads(result_path.read_text())
        if result.get("case") != case or result.get("repeat") != next(iter(repeats)):
            raise ValueError(f"result identity mismatch: {result_path}")
        if result.get("sample_count") != len(rows):
            raise ValueError(f"result/sample count mismatch: {result_path}")
        report.append({"trial": path.parent.name, "case": case, "repeat": next(iter(repeats)),
                       "samples": len(rows), "successful_probes": sum(s == 200 for s in statuses),
                       "failed_or_unavailable_probes": len(failed),
                       "unhealthy_samples": sum(r["health"] == "unhealthy" for r in rows),
                       "dependency_unhealthy_samples": sum(r["dependency"] == "unhealthy" for r in rows),
                       "controller_restart_decisions": sum(r["action"] == "restart" for r in rows),
                       "max_controller_attempts": max(attempts),
                       "engine_restart_count_first": restart_counts[0],
                       "engine_restart_count_last": restart_counts[-1],
                       "first_failed_to_next_success_observed_s": recovery,
                       "max_sample_gap_s": max((round(b-a, 4) for a, b in zip(timestamps, timestamps[1:])), default=None),
                       "observed_duration_s": round(timestamps[-1] - timestamps[0], 4),
                       "result_status": result.get("status"), "cleanup": result.get("cleanup"),
                       "result_controller_attempts": result.get("controller_attempts"),
                       "result_observed_restart": result.get("observed_restart"),
                       "result_end_work_healthy": result.get("end_work_healthy"),
                       "result_ever_unhealthy": result.get("ever_unhealthy"),
                       "result_initial_restart_count": (result.get("initial") or {}).get("count"),
                       "result_final_restart_count": (result.get("final") or {}).get("count"),
                       "recovery_action_rows": sum(r["action"] == "inject_recovery" for r in rows),
                       "restart_action_rows": sum(r["action"] == "restart" for r in rows),
                       "cap_action_rows": sum(r["action"] == "cap" for r in rows)})
    if not report:
        raise ValueError("no raw sample files")
    return report


def validate_matrix(directory):
    report = summarize(directory)
    expected = {(case, repeat) for case in CASES for repeat in range(1, 4)}
    actual = {(r["case"], r["repeat"]) for r in report}
    if len(report) != 21 or actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise ValueError(f"matrix coverage mismatch: got {len(report)}, missing={missing}, extra={extra}")
    for r in report:
        if r["result_status"] != "passed" or r["cleanup"] != "passed":
            raise ValueError(f"trial did not pass or clean up: {r['trial']}")
        minimum = MIN_SAMPLES.get(r["case"], 28)
        if r["samples"] < minimum:
            raise ValueError(f"insufficient samples for {r['trial']}: {r['samples']} < {minimum}")
        if r["case"] in ("guarded_recovery", "recurring_failure") and r["max_controller_attempts"] > 2:
            raise ValueError(f"restart cap exceeded: {r['trial']}")
        if r["case"] == "persistent_dependency" and r["controller_restart_decisions"]:
            raise ValueError(f"restart was admitted during dependency outage: {r['trial']}")
        if r["case"] == "healthy" and (r["failed_or_unavailable_probes"] or r["unhealthy_samples"] or r["restart_action_rows"]):
            raise ValueError(f"healthy control had failure or restart observations: {r['trial']}")
        if r["case"] == "unhealthy_alive" and (not r["unhealthy_samples"] or not r["failed_or_unavailable_probes"] or r["result_observed_restart"]):
            raise ValueError(f"unhealthy-running control outcome mismatch: {r['trial']}")
        if r["case"] == "process_exit" and (r["result_final_restart_count"] <= r["result_initial_restart_count"] or not r["result_end_work_healthy"]):
            raise ValueError(f"internal-exit recovery outcome mismatch: {r['trial']}")
        if r["case"] == "transient" and (not r["recovery_action_rows"] or r["result_controller_attempts"] != 0 or not r["result_end_work_healthy"]):
            raise ValueError(f"transient-recovery outcome mismatch: {r['trial']}")
        if r["case"] == "guarded_recovery" and (r["restart_action_rows"] != 1 or r["result_controller_attempts"] != 1 or not r["result_end_work_healthy"]):
            raise ValueError(f"guarded-recovery outcome mismatch: {r['trial']}")
        if r["case"] == "persistent_dependency" and (not r["dependency_unhealthy_samples"] or r["result_controller_attempts"] != 0):
            raise ValueError(f"persistent-dependency outcome mismatch: {r['trial']}")
        if r["case"] == "recurring_failure" and (r["result_controller_attempts"] != 2 or r["cap_action_rows"] < 1 or r["restart_action_rows"] != 2):
            raise ValueError(f"recurring-failure restart-limit outcome mismatch: {r['trial']}")
    return {"validation": "passed", "expected_trials": 21, "observed_trials": len(report),
            "excluded_trials": 0, "exclusions": [], "cases": list(CASES),
            "repetitions_per_case": 3, "trials": report}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run_directory", type=Path)
    parser.add_argument("--matrix", action="store_true", help="require and validate all 21 trials")
    args = parser.parse_args()
    output = validate_matrix(args.run_directory) if args.matrix else summarize(args.run_directory)
    print(json.dumps(output, indent=2))
