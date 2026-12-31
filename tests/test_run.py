import io
import json
from pathlib import Path
import signal
import subprocess
import tempfile
import unittest
import urllib.error
from unittest.mock import patch

from lab import run


class FakeClock:
    def __init__(self):
        self.value = 0

    def monotonic(self):
        self.value += 1
        return float(self.value)


class FakeLab:
    def __init__(self, interruptions=None, signal_during_cleanup=False, cleanup_error=None):
        self.interruptions = interruptions
        self.signal_during_cleanup = signal_during_cleanup
        self.cleanup_error = cleanup_error
        self.probe_count = 0

    def compose(self, *args, **kwargs):
        return subprocess.CompletedProcess(args, 0, stdout="compose logs", stderr="")

    def inspect(self, service):
        return {"health": "healthy", "running": True, "count": 0,
                "started_at": "stable-start", "image_id": "sha256:test",
                "ip_address": "172.29.0.4"}

    def probe(self, service, action, ip_address=None):
        self.probe_count += 1
        if self.interruptions and self.probe_count == 1 and not self.signal_during_cleanup:
            self.interruptions.handle(signal.SIGINT, None)
        return 200

    def cleanup(self):
        if self.signal_during_cleanup:
            self.interruptions.handle(signal.SIGTERM, None)
        return subprocess.CompletedProcess([], 0, stdout="", stderr="")

    def remaining_resources(self):
        if self.cleanup_error:
            raise RuntimeError(self.cleanup_error)
        return "", ""


class RunCleanupAndSignalTests(unittest.TestCase):
    def test_source_metadata_uses_explicit_safe_directory(self):
        revision = subprocess.CompletedProcess([], 0, stdout="e5881484" + "a" * 32, stderr="")
        clean = subprocess.CompletedProcess([], 0, stdout="", stderr="")
        with patch.object(run, "cmd", side_effect=[revision, clean]) as command:
            self.assertEqual(run.source_metadata(), ("e5881484" + "a" * 32, False))
        self.assertEqual(command.call_args_list[0].args[0][0:3],
                         ["git", "-c", f"safe.directory={run.ROOT}"])
        self.assertEqual(command.call_args_list[1].args[0][0:3],
                         ["git", "-c", f"safe.directory={run.ROOT}"])

    def test_source_metadata_fails_closed_when_revision_is_unavailable(self):
        failed = subprocess.CompletedProcess([], 128, stdout="", stderr="not a repository")
        with patch.object(run, "cmd", return_value=failed):
            with self.assertRaisesRegex(RuntimeError, "could not record source revision"):
                run.source_metadata()

    def test_inspect_returns_project_scoped_container_ipv4(self):
        lab = run.Lab("tb025-network-test", Path("."))
        container = {
            "Config": {"Labels": {
                "com.docker.compose.project": "tb025-network-test",
                "com.docker.compose.service": "target",
                "io.tinkerbrief.lab.recovery": "true",
            }},
            "State": {"Health": {"Status": "healthy"}, "Running": True,
                      "StartedAt": "stable-start"},
            "RestartCount": 0,
            "Image": "sha256:test",
            "NetworkSettings": {"Networks": {
                "tb025-network-test_default": {"IPAddress": "172.29.0.4"}
            }},
        }
        ps = subprocess.CompletedProcess([], 0, stdout="a" * 64, stderr="")
        inspected = subprocess.CompletedProcess([], 0,
                                                stdout=json.dumps([container]), stderr="")
        with patch.object(lab, "compose", return_value=ps), \
                patch.object(run, "cmd", return_value=inspected):
            state = lab.inspect("target")
        self.assertEqual(state["ip_address"], "172.29.0.4")

    def test_work_probe_uses_host_bridge_request(self):
        lab = run.Lab("tb025-probe-test", Path("."))

        class Response:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

        with patch.object(run.urllib.request, "urlopen", return_value=Response()) as urlopen, \
                patch.object(lab, "compose") as compose:
            self.assertEqual(lab.probe("target", "work", "172.29.0.4"), 200)
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://172.29.0.4:8000/work")
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 2)
        compose.assert_not_called()

    def test_work_probe_preserves_http_failure_status(self):
        lab = run.Lab("tb025-probe-test", Path("."))
        error = urllib.error.HTTPError("http://172.29.0.4:8000/work", 503,
                                       "unhealthy", {}, io.BytesIO(b"unhealthy"))
        with patch.object(run.urllib.request, "urlopen", side_effect=error):
            self.assertEqual(lab.probe("target", "work", "172.29.0.4"), 503)

    def test_work_probe_returns_zero_when_host_request_fails(self):
        lab = run.Lab("tb025-probe-test", Path("."))
        with patch.object(run.urllib.request, "urlopen",
                          side_effect=urllib.error.URLError("unreachable")):
            self.assertEqual(lab.probe("target", "work", "172.29.0.4"), 0)

    def test_inspect_rejects_container_outside_project_network(self):
        lab = run.Lab("tb025-network-test", Path("."))
        container = {
            "Config": {"Labels": {
                "com.docker.compose.project": "tb025-network-test",
                "com.docker.compose.service": "target",
                "io.tinkerbrief.lab.recovery": "true",
            }},
            "State": {"Health": {"Status": "healthy"}, "Running": True,
                      "StartedAt": "stable-start"},
            "RestartCount": 0,
            "Image": "sha256:test",
            "NetworkSettings": {"Networks": {"other_default": {"IPAddress": "172.29.0.4"}}},
        }
        ps = subprocess.CompletedProcess([], 0, stdout="a" * 64, stderr="")
        inspected = subprocess.CompletedProcess([], 0,
                                                stdout=json.dumps([container]), stderr="")
        with patch.object(lab, "compose", return_value=ps), \
                patch.object(run, "cmd", return_value=inspected):
            with self.assertRaisesRegex(RuntimeError, "missing isolated project network"):
                lab.inspect("target")

    def test_container_query_error_is_not_treated_as_empty_resources(self):
        lab = run.Lab("tb025-cleanup-test", Path("."))
        failed = subprocess.CompletedProcess([], 1, stdout="", stderr="daemon unavailable")
        with patch.object(lab, "compose", return_value=failed):
            with self.assertRaisesRegex(RuntimeError, "docker compose ps cleanup verification failed"):
                lab.remaining_resources()

    def test_network_query_error_is_not_treated_as_empty_resources(self):
        lab = run.Lab("tb025-cleanup-test", Path("."))
        ok = subprocess.CompletedProcess([], 0, stdout="", stderr="")
        failed = subprocess.CompletedProcess([], 1, stdout="", stderr="daemon unavailable")
        with patch.object(lab, "compose", return_value=ok), patch.object(run, "cmd", return_value=failed):
            with self.assertRaisesRegex(RuntimeError, "docker network ls cleanup verification failed"):
                lab.remaining_resources()

    def run_healthy_case(self, root, interruptions, fake_lab):
        clock = FakeClock()
        with patch.object(run, "Lab", return_value=fake_lab), \
                patch.object(run.time, "monotonic", side_effect=clock.monotonic), \
                patch.object(run.time, "sleep", return_value=None):
            return run.run_case("healthy", 1, root, interruptions)

    def test_cleanup_inspection_failure_fails_trial_and_is_recorded(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake_lab = FakeLab(cleanup_error="docker network ls cleanup verification failed (1)")
            result = self.run_healthy_case(Path(tmp), run.InterruptController(), fake_lab)
            self.assertEqual(result["status"], "failed")
            self.assertEqual(result["cleanup"], "failed")
            saved = json.loads((Path(tmp) / "01-healthy" / "result.json").read_text())
            self.assertEqual(saved["status"], "failed")
            self.assertIn("cleanup verification failed", saved["cleanup_error"])

    def test_sigint_during_trial_preserves_evidence_and_fails_trial(self):
        with tempfile.TemporaryDirectory() as tmp:
            interruptions = run.InterruptController()
            fake_lab = FakeLab(interruptions=interruptions)
            result = self.run_healthy_case(Path(tmp), interruptions, fake_lab)
            trial = Path(tmp) / "01-healthy"
            self.assertEqual(result["status"], "failed")
            self.assertEqual(result["interruption"], {"signal": "SIGINT", "phase": "trial"})
            self.assertTrue((trial / "samples.csv").exists())
            self.assertTrue((trial / "compose.log").exists())
            self.assertEqual(json.loads((trial / "result.json").read_text())["status"], "failed")

    def test_sigterm_during_finalization_is_deferred_and_fails_trial(self):
        with tempfile.TemporaryDirectory() as tmp:
            interruptions = run.InterruptController()
            fake_lab = FakeLab(interruptions=interruptions, signal_during_cleanup=True)
            result = self.run_healthy_case(Path(tmp), interruptions, fake_lab)
            trial = Path(tmp) / "01-healthy"
            self.assertEqual(result["status"], "failed")
            self.assertEqual(result["cleanup"], "passed")
            self.assertEqual(result["interruption"], {"signal": "SIGTERM", "phase": "finalization"})
            self.assertEqual(json.loads((trial / "result.json").read_text())["status"], "failed")


if __name__ == "__main__":
    unittest.main()
