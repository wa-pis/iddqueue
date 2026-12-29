# Dependency maintenance

Use the pinned uv 0.14.0 toolchain. The existing [compatibility matrix](https://github.com/wa-pis/iddqueue/blob/main/SUPPORT.md)
and [release gate](release.md) remain required for dependency PRs. Updates need
maintainer review and manual merge; repository auto-merge is disabled.

## Audits

`Dependency audit` runs every Monday at **07:23 UTC**, on dependency-related
pushes/PRs, and by manual dispatch. It uses read-only access and no PostgreSQL.
Run the same check locally with Python 3.11+ (the workflow uses 3.15):

```sh
uv run --no-project --python 3.15 python scripts/audit_dependencies.py
```

The helper audits the universal `uv.lock`, including all extras/groups, both
SQLAlchemy branches and optional HTTP dependencies. It clears inherited
`UV_NO_DEV`, `UV_NO_GROUP` and `UV_NO_DEFAULT_GROUPS` exclusions, as well as
`UV_PROJECT` and `UV_WORKING_DIR` overrides that could select another lock.
It separately audits the running uv and its bundled uv_build version against
`build-system.requires`, using a temporary PEP 723 manifest. No permanent second
lock or runtime dependency is added. The project lock remains unchanged.

Vulnerabilities, adverse statuses, service errors and unknown/malformed reports
fail the check. Native preview warnings remain visible. When updating uv,
check its JSON report schema and bundled backend against the project build
requirements; a mismatch requires a reviewed toolchain change.

The scanner uses OSV; Git-only advisories may not map to PyPI. It does not audit
the npm/OpenSpec graph, operating-system packages, or arbitrary third-party
sdist build environments. Review upstream advisories and Actions changes too.
For a finding, confirm the affected version, feature and actual usage, including
HTTPX/AnyIO in optional examples. Record applicability in the OpenSpec change;
fix confirmed issues rather than adding blanket ignores or hiding warnings.
An unavailable service or an unrecognised report requires investigation, not
an exception to obtain a green check.

## Grouped updates

Dependabot checks uv and GitHub Actions monthly at **07:23 UTC**, with one open
routine PR per ecosystem. Direct/transitive patch and minor updates are grouped;
routine major updates require a separate decision. Security updates use their
own groups and are not held for the monthly schedule or the routine PR limit.
No semver restriction or major-ignore applies to those security groups.

Review changes to Python minimums, conditional SQLAlchemy constraints, optional
profiles, build tools and lock format. Keep Actions pinned to full SHA with a
release comment, preserve minimum permissions, and inspect the upstream diff.
The managed uv updater has limitations around conditional manifest markers;
the independent universal audit and Python 3.10 CI remain necessary.
Run the audit and full release gate on a disposable database, then require all
nine compatibility jobs, Documentation and Dependency audit before manual merge.
An automated update PR is a proposal, not publication or evidence of acceptance.
The Tests workflow runs on every PR; its push trigger excludes the reserved `dependabot/`
branch namespace to avoid a duplicate matrix. Ordinary branch/tag pushes and
manual runs remain enabled. Existing branches need the updated workflow from
main to use this rule; their older commits retain their original triggers.

The [independent review of grouped PR #7](https://github.com/wa-pis/iddqueue/blob/main/openspec/changes/archive/2026-12-29-review-dependabot-python-updates/review.md)
records all 19 version decisions, Python minimums and advisory applicability.
AnyIO, HTTPX and Platformdirs have remaining upstream reports; the affected
usage paths were not found in this project. A clean OSV audit alone does not
resolve them. Reassess before using subprocess helpers, external HTTP responses,
or additional directory APIs. Dependency bounds and public APIs are unchanged.

PR #4 originally proposed Certifi 2026.10.18; main already retains the newer
2026.11.20 bundle. Its [independent review](https://github.com/wa-pis/iddqueue/blob/main/openspec/changes/archive/2026-12-30-review-superseded-certifi-update/review.md)
records the superseded update, CA changes and security applicability. Updating
an old bot branch must preserve current lock versions and markers.

PR #5 proposed OpenTelemetry API 1.45.2; main already retains 1.46.2.
Its [review](https://github.com/wa-pis/iddqueue/blob/main/openspec/changes/archive/2026-12-30-review-superseded-opentelemetry-update/review.md)
checks parsing fixes and Logs compatibility. This dependency comes through
optional FastAPI, whose native telemetry may activate with configured providers.
Adding providers, SDKs or exporters requires a separate configuration review.

## Returning after inactivity

GitHub may disable scheduled workflows in a public repository after 60 days
without repository activity; schedules can also be delayed. Re-enable and run:

```sh
gh workflow enable audit.yml --repo wa-pis/iddqueue
gh workflow run audit.yml --repo wa-pis/iddqueue --ref main
gh run list --repo wa-pis/iddqueue --workflow audit.yml
gh run watch RUN_ID --repo wa-pis/iddqueue --exit-status
```

Check Dependabot's update logs/configuration in GitHub as well. A configured
schedule is not evidence that a future scheduled run or PR has happened.
No keepalive commits, automatic merges, tags or package publication are needed.

Reference: [Dependabot options](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference),
[security updates](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/configure-security-updates),
[GitHub schedule limits](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule),
[uv audit](https://docs.astral.sh/uv/reference/cli/#uv-audit).
