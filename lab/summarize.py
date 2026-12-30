"""Independent descriptive recomputation from sample rows; no fabricated downtime."""
import argparse
import csv
import json
from pathlib import Path

def summarize(directory):
    report = []
    for path in sorted(directory.glob("*/samples.csv")):
        with path.open() as f:
            rows = list(csv.DictReader(f))
        if not rows:
            raise ValueError(f"no sample rows: {path}")
        missing = [field for field in ("elapsed_s", "work_status", "health", "action")
                   if field not in rows[0]]
        if missing:
            raise ValueError(f"missing sample columns {missing}: {path}")
        timestamps = [float(r["elapsed_s"]) for r in rows]
        if any(b < a for a, b in zip(timestamps, timestamps[1:])):
            raise ValueError(f"non-monotonic samples: {path}")
        statuses = [int(r["work_status"]) for r in rows]
        failed = [i for i, status in enumerate(statuses) if status != 200]
        recovery = None
        if failed:
            next_good = next((i for i in range(failed[0]+1, len(rows)) if statuses[i] == 200), None)
            if next_good is not None:
                recovery = round(timestamps[next_good]-timestamps[failed[0]], 4)
        report.append({"trial": path.parent.name, "samples": len(rows),
                       "successful_probes": sum(s == 200 for s in statuses),
                       "failed_or_unavailable_probes": len(failed),
                       "unhealthy_samples": sum(r["health"] == "unhealthy" for r in rows),
                       "controller_restart_decisions": sum(r["action"] == "restart" for r in rows),
                       "first_failed_to_next_success_observed_s": recovery,
                       "max_sample_gap_s": max((round(b-a,4) for a,b in zip(timestamps,timestamps[1:])), default=None)})
    if not report:
        raise ValueError("no raw sample files")
    return report

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run_directory", type=Path)
    print(json.dumps(summarize(p.parse_args().run_directory), indent=2))
