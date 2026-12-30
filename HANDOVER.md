# Pre-lab handover

Scope remains source-code development for O9 and proposed ART-025. No tracker lifecycle change, AWS provisioning, full experimental matrix, article production, or public release is authorized. This is a synthetic reliability study. No cloud or performance outcomes have been captured.

## Canonical standards

Reviewed `audits/policy-v2-bundles/writer/references/laboratory-standards.md`, whose SHA-256 is `b02bd260ac9075a162175e14d718c9fcdac2c05acf1c36bbf762bddf182916e7`. This hash matches the writer bundle's `canonical-source-hashes.json` and the ART-008 lab and merge-check copies. The working `tinkerbrief-content-writer/references/laboratory-standards.md` copy has a different hash, so it was not used as the canonical revision.

## Independent review and change

Reviewed the Compose services, container-local fault controls, bounded recovery policy, trial runner, sample schema, summary recomputation, workflow, safety controls, and proposed protocol. The experiment distinguishes unhealthy-but-running processes from process exits, gates intervention on sustained target health failure and dependency health, and caps restart attempts. Results remain synthetic and do not claim workload performance.

Found that the independent summary checker accepted a header-only sample CSV as a zero-observation report and had no tests. It now rejects empty rows and missing required columns. Added tests for recomputed counts and observed recovery, empty files, missing columns, non-monotonic timestamps, and missing sample files. Failed or censored observations remain visible rather than receiving fabricated recovery times.

## Verified local checks

- 14 unit and integration tests passed on Python 3.12.16, including five summary-checker tests.
- `docker compose -f compose.yaml config --quiet` passed.
- Python compilation passed on Python 3.12.16.
- The isolated smoke runner was attempted but stopped in its safety preflight with `unsupported Docker endpoint: npipe:////./pipe/kiri`. `docker version` also reported that the named-pipe path does not exist. No containers or trial projects were launched. This Windows host does not satisfy the README's dedicated disposable Linux-host condition.
- Bash syntax validation was not run because the available `bash` command points to WSL and no `/bin/bash` runtime is installed.

## Repository and CI status

Created the private organization repository `tinkerbrief/docker-compose-healthcheck-recovery` with no starter files. Local Git identity is `Wima Alif <37034283+gntrr@users.noreply.github.com>`.

The organization's GitHub Free billing overview showed `$4.54` consumed usage and `$4.54` discounts, with `$0` billable usage. It did not expose an explicit remaining Actions-minute allowance. To honor the Rp0 additional-spending limit, CI was not dispatched. There is no CI result yet. Do not interpret the billing amounts as a verified remaining minute count.

The initial package source commit is `0ff64b0b5392674a8cd8f6f735d0b3cabe88e62c`, authored with the configured Git identity above. Its SHA is recorded in `manifest.json` and was confirmed in `origin/main` using `git ls-remote`. A metadata-only follow-up is also pushed. The GitHub connector returned 404 when asked to read this private organization repository, so browser visibility and the successful authenticated Git push/remote ref were used for verification.

## Remaining blockers and next laboratory stage

1. Push the verified local commit to the private repository and confirm its remote SHA.
2. Obtain an explicit Actions quota or remaining-minutes reading before any manual CI dispatch. If that cannot be verified at zero additional cost, leave CI undispatched.
3. Run the isolated smoke on an authorized disposable Linux Docker host after the repository commit is verified. Inspect and retain raw observations, including failures, before any full matrix.
4. Reconcile article ownership and ID through the authorized tracker workflow.
5. Separately approve any AWS preflight, credentials, billing plan, and eventual matrix. No EC2 resources or account changes are assumed.

The full matrix, article, publication, and cloud provisioning remain out of scope.
