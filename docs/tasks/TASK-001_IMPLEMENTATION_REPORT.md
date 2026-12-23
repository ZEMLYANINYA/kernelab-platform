# TASK-001 implementation report

Implementer: Claude. Date: 2026-12-23. **Verdict: BLOCKED** on container verification; the application and guard are ready to be read and audited.

The task dispatch assigned implementation to Claude, while AGENTS.md (D5) names Codex as implementer and Claude as auditor. AUDIT-001 must therefore be done by someone other than this implementer. Nothing here is a self-approval.

## 1. Base and final SHA

Base: `75d3044f14dfa31911c3783f2966e84f2abdc06e` (equal to `origin/main` when the branch was created). Branch: `feat/task-001-platform-spike`. The final SHA is the head of this branch; this file cannot contain its own commit id. The draft pull request could not be created by the implementer (GitHub returned 403 "Resource not accessible by integration"); the owner can open it from the branch. The last commit that changes runtime files is `d406dac`.

## 2. Architecture

Django 5.2 + Wagtail 7.4 + PostgreSQL 17, served by gunicorn with WhiteNoise. Apps: `accounts` (email-login user), `cms` (home and article pages), `publication` (policy, guard, audit, review screen). Compose has `web` (loopback :8000) and `db` (no published port).

## 3. Changed files

`git diff --stat 75d3044...HEAD`. Groups: `accounts/`, `cms/`, `publication/`, `kernelab/`, `tests/`, `static/`, `scripts/`, Dockerfile, compose.yaml, requirements.in/.lock, .env.example, .dockerignore, .gitattributes, .gitignore, README.md, three TASK-001 documents. No license was added.

## 4. Dependency verification

| Component | Version | Support end (as published) | Source |
|---|---|---|---|
| Python | 3.13.18 | October 2029 | devguide.python.org/versions |
| Django | 5.2.20 LTS | April 2028 | djangoproject.com/download |
| Wagtail | 7.4.5 LTS | 2 November 2027 | github.com/wagtail/wagtail/wiki/Release-schedule |
| PostgreSQL | 17.12 | 8 November 2029 | postgresql.org/support/versioning |

Wagtail's compatibility table lists 7.4 LTS with Django 5.2 and Python 3.10-3.14. Python 3.14.6: locked install, `uv pip check`, `manage.py check` and 55 tests passed. Upgrade plan: keep 3.13 for the spike; move the base image to 3.14 after a container build and full test run. Wagtail ends first: plan the next LTS before November 2027.

`requirements.lock` is hash-locked (universal resolution for 3.13). `uv pip check`: compatible (36 packages). `pip check` runs in the Dockerfile and has not run yet. Licenses: see TASK-001_LICENSES.md (psycopg is LGPL-3.0; certifi is MPL-2.0).

Image digests were read from the Docker Hub tag API, **not** confirmed by a pull:
- `python:3.13.18-slim-trixie@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534`
- `postgres:17.12-trixie@sha256:1b1eb5b6a5814539681da4115da7c68dba070af277f94e0a771b05d3b2ff4b3a`

## 5. Authorization design and path coverage

See TASK-001_PUBLICATION_PATHS.md (paths, layers, tests, locking, limits).

Behaviour worth auditing: when Wagtail republishes, it writes back `first_published_at` truncated to milliseconds. The trigger keeps the stored value instead of refusing; setting it to NULL is refused.

## 6. Test results

Environment: Ubuntu 24.04 sandbox, 2 vCPU, 8 GB, PostgreSQL 17.12 binaries from the third-party npm package `@embedded-postgres/linux-x64@17.12.0-beta.19` (not the official image).

| Command | Result |
|---|---|
| `python manage.py test tests` (clean clone, 3.13) | exit 0, 55 tests OK |
| same, 3.14 | exit 0, 55 tests OK |
| same, after the last template change (3.13) | 55 tests OK |
| `manage.py check`, `makemigrations --check --dry-run` | no issues, no changes |
| `docker compose config -q` | exit 0 |
| `docker pull postgres:17.12` | **failed**: registry-1.docker.io refused by the sandbox network policy (403) |
| `scripts/new-env.sh`, `new-env.ps1` (PowerShell 7.4.6 on Linux) | wrote five 64-hex-character values; second run refused |

Layer check on an earlier 53-test suite: with the admin allowlist disabled, 15 tests failed; with the triggers migration emptied, 32 failed or errored (that migration also records provenance, so not all of these are independent guard failures).

Smoke test (gunicorn, DEBUG=False): `/` 302, `/healthz/` 200, `/en/` 200, article 200, `/admin/` 302, static CSS 200.

**Not executed:** image build, `docker compose up`, container healthchecks, README commands inside containers, anything on Windows.

## 7. Resource measurements

Native gunicorn, 2 sync workers; load generator and PostgreSQL on the same host. Not container figures and not a production estimate.

| Measure | Value |
|---|---|
| Idle gunicorn RSS (master + 2 workers) | 216 MiB (summed, shared pages counted more than once) |
| Idle gunicorn CPU over 30 s | 0 ticks |
| Load: 5 clients, 60 s, `/en/` and article | 4504 OK, 0 errors, 75.1 req/s |
| Latency p50 / p95 / p99 / max | 64.9 / 92.1 / 104.8 / 159.5 ms |
| Under load | 219 MiB RSS, about 68 CPU-seconds |

PostgreSQL CPU and RSS were not measured.

## 8. Security findings

| Id | Severity | Finding |
|---|---|---|
| S1 | Medium, open | pip-audit: Pillow 13.0.0, CVE-2026-137940 (GHSA-rr9w-vmjp-9cg9), crash in ImageMath divide/modulo. Fix is listed as 13.1.0, which was not on PyPI. Uploads are disabled and a search of installed packages outside PIL found no `ImageMath` use. Upgrade when released. |
| S2 | Medium, open | The app uses the database owner role; see "Where the guard stops". Required before any deployment. |
| S3 | Low, open | No login rate limit. |
| S4 | Info | Local HTTP only: no TLS, HSTS or secure-cookie settings. |

MFA evaluation: not implemented. It should be required for editor and superuser accounts before any non-loopback exposure; it needs a new dependency and its own review.

CSP evaluation: a report-only header is sent; there is no report endpoint and no violations were collected, so no conclusion about enforcement. Public templates contain no scripts; the Wagtail admin was not measured.

## 9. Rollback

Commands are in README.md. Executed here:
- database snapshot with `CREATE DATABASE ... TEMPLATE`, then a withdraw, then restore: the article was live again with the same revision, audit count and 13 triggers, and a direct update was still refused;
- `migrate publication 0001` removed all 13 triggers and `migrate` restored them;
- reverting all commits on a throwaway clone gave a tree identical to the base.

The documented `pg_dump`/`pg_restore` commands were **not** executed: the only client available was 16 against server 17.

## 10. Known limitations

- Container stack unverified (above).
- One locale, two page types, no uploads, images, privacy restrictions, aliases, moves, scheduling or autosave.
- The Wagtail admin still shows some buttons that return 403.
- Published pages cannot change slug or position at all.
- The test run needs a database user that can create databases.
- The web healthcheck checks database connectivity, not applied migrations.

## 11. Comparison with the alternative stack

Desk comparison only; no alternative was built. Alternative considered: a static-site generator or Django without Wagtail, with git-based review.

- Wagtail gives revisions, workflow, permissions and an editor UI. Its many publication paths are the cost: a strict policy needed an allowlist, a custom review screen and database triggers, all coupled to Wagtail internals.
- Plain Django would have far fewer paths to guard, but editor, revisions and previews would be written by us.
- Static + git review has a very small runtime surface, but no in-app roles for contributors and editors.

The spike suggests Wagtail is workable if the triggers stay and upgrades are re-audited. The decision is the owner's, after AUDIT-001.

## 12. Readiness for AUDIT-001

Ready for code and policy review. Not READY on acceptance as a whole until someone with Docker Hub access runs the README sequence on a clean host (Linux and PowerShell 7), records `pip check`, healthchecks, digests, the load test and the `pg_dump` restore.

Suggested audit focus: the column list in `kl_guard_page`; approval conflict rules; admin allowlist route names; the database role; the `maintenance` ticket.
