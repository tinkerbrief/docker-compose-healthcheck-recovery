# Pre-lab handover

Scope remains source-code development for O9 and proposed ART-025. The pre-lab source package is public. No tracker lifecycle change, AWS provisioning, full experimental matrix, article production, or publication of experimental results is authorized. No cloud or performance outcomes have been captured.

## Canonical standards

Reviewed the TinkerBrief writer policy v2 laboratory standards. SHA-256 `b02bd260ac9075a162175e14d718c9fcdac2c05acf1c36bbf762bddf182916e7` matches its canonical source index and the ART-008 lab and merge-check copies. The working writer checkout contains a different hash, so that copy was not treated as canonical.

## Independent review and fixes

Reviewed the Compose services, container-local fault controls, bounded recovery policy, trial runner, sample schema, independent summary, workflow, safety controls, and proposed protocol. The study separates unhealthy-but-running processes from process exits, requires sustained target health failure and a healthy dependency before intervention, and caps restart attempts. Results remain synthetic and are not performance claims.

The summary checker previously accepted a header-only CSV as a zero-observation report and lacked tests. It now rejects empty rows, missing required columns, non-monotonic times, and missing sample files. Five summary-checker tests cover those cases and recomputed counts.

The first CI run also surfaced an HTTP response cleanup warning. The probe client and dependency health checker now close HTTP error responses, and the service tests cover a failed probe. Workflow actions were upgraded to Node 24-compatible major versions.

## Verified checks

- 14 unit and integration tests passed locally on Python 3.14.11 with no `ResourceWarning`.
- Python compilation and `docker compose config --quiet` passed locally.
- CI run #2 passed on commit `9302f328d6aae6aacdc20a60e7224a9dd07998c2`. Unit tests, Compose validation, four-case isolated CI smoke, and artifact upload all succeeded.
- CI run #1 also passed on the prior source revision. Its logs showed the HTTP response and Node runtime warnings fixed before run #2.
- GitHub documents standard hosted runners in public repositories as free. The workflow uses `ubuntu-latest`, so the CI run did not use paid runner minutes. See [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions).
- CI artifacts contain synthetic smoke observations and are publicly accessible from this public repository. Run #1 uploaded 8,971 bytes and run #2 uploaded 8,865 bytes. Both have 14-day retention and expire on 2027-01-13. These are CI smoke artifacts, not Lab VM or benchmark evidence.
- The dedicated disposable Linux Lab VM smoke remains pending. CI success does not substitute for that next-stage check.
- Bash syntax was not checked locally because the available `bash` command points to WSL without an installed `/bin/bash` runtime.

## Repository and revisions

Repository `tinkerbrief/docker-compose-healthcheck-recovery` is public. Source commit `9302f328d6aae6aacdc20a60e7224a9dd07998c2` is recorded in the manifest and was confirmed on `origin/main` before this metadata-only handover update.

## Next laboratory stage

1. Run and inspect the isolated smoke on an authorized disposable Linux Lab VM. Preserve raw observations and failures before any matrix.
2. Reconcile article ownership and ID through the authorized tracker workflow.
3. Separately approve any AWS preflight, credentials, billing plan, and eventual matrix. No EC2 resources or account changes are assumed.

The full matrix, article, and publication of experimental results remain out of scope.
