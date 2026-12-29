# V8 Continuous Integration, Test Classification & Portfolio Readiness — AdaptiveVision Visual Retrieval & Review

**Date:** 30 December 2026
**Track:** Separate application track (*AdaptiveVision Visual Retrieval & Review*) — **not** resumed PatchCore `S4`–`S14`
**Status:** Local-only milestone complete (`V0`–`V8`, local commits only, not pushed). **Remote GitHub-hosted CI execution has NOT been verified** (no push performed). **Not approved for remote hosting or public deployment** (`V9` not started).
**Baseline:** Parent commit `b01de69774060efc7b186b608d392ced844e3c96` (`V7`); `origin/main` `2d740014c29d78c5e10d23e25d2a1224cf5539d9`; S0 tag `protocol-v0.9-pre-data` (`f64e66184af18bc60179e95278fa84b3fdbee47e` → `bee219ee021d26dfe0fa1236ebe1795b91919a16`) unchanged.

---

## 1. GitHub Actions CI Workflow (`.github/workflows/ci.yml`)

- **Triggers:** `push` (`main`), `pull_request` (`main`), `workflow_dispatch`.
- **Permissions & concurrency:** least-privilege `permissions: contents: read`; per-ref concurrency cancellation (`cancel-in-progress: true`); `persist-credentials: false` on every checkout.
- **Runner:** pinned `ubuntu-24.04` (avoids floating `ubuntu-latest`).
- **Pinned third-party actions (full 40-char commit SHAs verified via `gh api` read-only):**
  - `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1` (`v7.0.1`)
  - `actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` (`v7.1.0`)
  - `actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce` (`v7.2.0`)
  - `actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9` (`v7.0.2`)
- **Zero external state assumptions:** CI never accesses `$DATA_ROOT`, user-specific paths, downloaded model weights, uncommitted files, or secrets. All four Python lockfiles (`requirements.lock`, `requirements-dev.lock`, `requirements-visual-review.lock`, `requirements-visual-review-dev.lock`) are multi-platform hash-pinned (`--require-hashes --no-deps`) with zero OS/platform pins.

| Job | Runtime & Install | Executed Checks | Artifacts |
|---|---|---|---|
| `repo-hygiene` | Python `3.12.16` (stdlib only) | `python3 scripts/check_repo_hygiene.py --verify-checksums` (extensions, UTF-8/LF, whitespace, home paths, secrets, emails, relative Markdown links, `package-lock.json` registry URLs, `SHA256SUMS.txt`) | None |
| `backend` | Python `3.12.16`, separate `${RUNNER_TEMP}/venv-s1` & `${RUNNER_TEMP}/venv-app` (`pip` cache keyed on lockfiles) | `pip check` + S1 suite (`tests/test_config.py tests/test_atomic_cache.py`); `pip check` + model-independent V2–V7 suite (`tests/visual_review --ignore=tests/visual_review/test_dinov2_worker.py`) | `backend-junit-reports` (7d retention) |
| `frontend` | Node `22.19.0` (`npm` cache keyed on `package-lock.json`) | `npm ci`, `npm run typecheck`, `npm test`, `npm run build` | None |
| `browser-e2e-ci` | Python `3.12.16` (`venv-app`) + Node `22.19.0` + Playwright Chromium | `npm run test:e2e:ci` (`e2e/ci_smoke.spec.ts` with `AV_E2E_NO_MODEL=1` against real FastAPI + SQLite + built `dist/`, zero mock retrieval) | `playwright-ci-failure-artifacts` on failure (7d) |

**Local syntax & structural validation:** `PyYAML` verified `.github/workflows/ci.yml` (`permissions == {'contents': 'read'}`, triggers, `ubuntu-24.04` runners, `timeout-minutes`, 40-char action SHAs). `actionlint` and `yamllint` are not installed locally, and **remote GitHub Actions execution remains unverified** because V8 does not push.

*Historical allowlist in `scripts/check_repo_hygiene.py`:* Two immutable historical records are narrowly allowlisted (without modifying them): `docs/prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md` (historical home path) and `docs/01_PROJECT_CHARTER.md` (Markdown two-space hard line breaks).

---

## 2. Deterministic Local Verification Script

Run one command from the repository root:

```bash
# Default: CI-compatible checks only (fast, zero model weights)
./scripts/verify_local.sh

# Full local verification: also runs DINOv2 worker smoke test + model-backed Playwright E2E
./scripts/verify_local.sh --with-model-e2e
```

Properties:
- `set -euo pipefail`, stops immediately on unexpected failure, preserves exit code, and prints a stage-by-stage `[PASS]` / `[FAIL]` / `[NOT RUN]` summary.
- Uses `mktemp -d` for temporary scratch state and cleans up only its own directory via `trap`.
- Never installs/updates dependencies, modifies global config, or writes to `$DATA_ROOT`.
- Never reports excluded model-backed checks as passing when run without `--with-model-e2e`.

---

## 3. Test Classification & Coverage Matrix

| Test / Command | Category | Runtime Env | Model Checkpoint | Browser | Persistence | Runs in CI? | Local Result |
|---|---|---|---|---|---|---|---|
| `tests/test_config.py`, `tests/test_atomic_cache.py` (`53` tests) | S1 unit/regression | `.venv` / CI `venv-s1` | No | No | `tmp_path` only | **Yes** (`backend`) | Passed (`53/53`) |
| `tests/visual_review --ignore=tests/visual_review/test_dinov2_worker.py` (`75` tests) | V2–V7 backend unit/API/security/migration | `.runtime/visual-review-venv` / CI `venv-app` | No *(optional branch in `test_v6_demo_diagnostics_history.py` runs only if local model dir exists)* | No | `tmp_path` only | **Yes** (`backend`) | Passed (`75/75`, `1` `StarletteDeprecationWarning`) |
| `tests/visual_review/test_dinov2_worker.py` (`1` test) | Local model-backed worker integration | `.runtime/visual-review-venv` + `.runtime/bdup-venv` | **Yes** (`$DATA_ROOT/models/facebook_dinov2-small`) | No | `tmp_path` only | **No** (local only) | Passed (`1/1`) |
| `apps/visual_review_web`: `npm run typecheck`, `npm test` (`9` tests), `npm run build` | Frontend static + Vitest/RTL + build | Node `22.19.0` | No | No (`jsdom`) | `dist/` (gitignored) | **Yes** (`frontend`) | Passed (`0` TS errors, `9/9`, build clean) |
| `npm run test:e2e:ci` (`e2e/ci_smoke.spec.ts`, `1` test) | Browser E2E (model-free real stack) | Node `22.19.0` + `venv-app` + Chromium | No (`AV_E2E_NO_MODEL=1`) | **Yes** (Chromium) | `TemporaryDirectory` (deleted on teardown) | **Yes** (`browser-e2e-ci`) | Passed (`1/1`) |
| `npm run test:e2e` (`e2e/visual_review.spec.ts`, `1` test) | Browser E2E (full model-backed stack) | Node `22.19.0` + `.runtime/visual-review-venv` + `.runtime/bdup-venv` + Chromium | **Yes** (`$DATA_ROOT/models/facebook_dinov2-small`) | **Yes** (Chromium) | `TemporaryDirectory` (deleted on teardown) | **No** (local only) | Passed (`1/1`) |
| `python -m adaptivevision.visual_review.evaluation.benchmark` | Synthetic offline retrieval benchmark (`synthetic_retrieval_bench_v1_1`) | `.runtime/visual-review-venv` + `.runtime/bdup-venv` | **Yes** | No | Isolated temp dir | **No** (local only) | Historical V5.1 verified (`c538389d...`); not re-run in V8 |
| `python -m adaptivevision.visual_review.demo.cli --self-test` | Ephemeral 40-image demo CLI | `.runtime/visual-review-venv` + `.runtime/bdup-venv` | **Yes** | No | `TemporaryDirectory` (deleted on exit) | **No** (local only) | Historical V6 verified; not re-run in V8 |
| `python3 scripts/check_repo_hygiene.py --verify-checksums` | Repo hygiene + `SHA256SUMS.txt` | Python 3 stdlib | No | No | Read-only | **Yes** (`repo-hygiene`) | Passed |

**Why full DINOv2-backed tests are excluded from CI:**
- Downloading `facebook/dinov2-small` weights inside CI violates the project's no-unapproved-model-download boundary and adds hundreds of MB of network/storage dependency plus PyTorch (`requirements-bdup.lock`) installation cost per run.
- No mock or stub retrieval backend is substituted in CI — `e2e/ci_smoke.spec.ts` exercises the genuine `INDEX_MISSING` UX on Search and real manual pair comparison, review ontology, supersession, history, and JSONL export against the unmodified FastAPI + SQLite stack.

---

## 4. Dependency Audit Status (Separate JS vs. Python)

| Ecosystem | Manifest / Lockfile | Status (30 December 2026) | Notes |
|---|---|---|---|
| **JavaScript (V5 historical)** | `apps/visual_review_web/package-lock.json` (pre-Playwright) | `npm audit`: `0` vulnerabilities | Recorded in V5 prior to adding `@playwright/test@1.66.1`. |
| **JavaScript (V8 current)** | `apps/visual_review_web/package-lock.json` (includes `@playwright/test@1.66.1`, `playwright@1.66.1`, `playwright-core@1.66.1`, all `Apache-2.0`) | **`npm audit`: `0` vulnerabilities** (`162` total deps: `10` prod, `153` dev, `50` optional; exit code `0`) | Re-run against the current committed lockfile on `2026-12-30` with no version changes. Does **not** cover Python dependencies. |
| **Python** | `requirements.lock`, `requirements-dev.lock`, `requirements-visual-review.lock`, `requirements-visual-review-dev.lock` | **NOT performed** | `pip-audit`, `osv-scanner`, `cyclonedx-py`, `syft`, and `safety` are not installed locally. No global installs or scanner downloads were performed. **Do NOT claim zero Python vulnerabilities.** |

**Exact command for a separately authorized Python vulnerability audit** (inside an isolated audit environment):

```bash
pip-audit -r requirements-visual-review.lock -r requirements-visual-review-dev.lock
pip-audit -r requirements.lock -r requirements-dev.lock
# or:
osv-scanner --lockfile=requirements-visual-review.lock --lockfile=requirements-visual-review-dev.lock
```

---

## 5. Portfolio Evidence & Screenshot Procedure

Committed binary PNG screenshots are **intentionally omitted** to avoid relaxing `.gitignore` (`*.png` stays ignored), triggering `check_repo_hygiene.py` forbidden-extension rules, or committing stale UI binaries.

To capture representative **synthetic-only** screenshots into a temporary directory outside Git for a live presentation or README draft:

```bash
# 1. Start the ephemeral synthetic demo locally (loopback only, auto-cleaned on exit)
PYTHONPATH=src .runtime/visual-review-venv/bin/python -m adaptivevision.visual_review.demo.cli \
  --serve --port 8765 \
  --worker-python .runtime/bdup-venv/bin/python \
  --model-dir "$HOME/Datasets/AdaptiveVision/models/facebook_dinov2-small"

# 2. Capture these 6 screens using your browser into a temp folder outside the repo:
#    - Collections overview   (/)
#    - Retrieval results      (/collections/<id>/search)
#    - Side-by-side compare   (/collections/<id>/compare)
#    - Human review form      (/collections/<id>/compare — ontology + confirmation modal)
#    - Review history         (/collections/<id>/history — All immutable events tab)
#    - Audit export           (/collections/<id>/export — generated checksum summary)
```

Verify every captured frame shows synthetic fixture images only and contains no personal filenames, host paths, tokens, or VisA/TWIN images.

---

## 6. Carried-Forward Security & Release Blockers

All V7 blockers remain **OPEN** (none were silently closed in V8):

1. Exact scheme/host/port `Origin` enforcement (currently hostname-only loopback match) and per-session CSRF tokens.
2. Real authentication, RBAC, and session handling (replacing self-reported `reviewer_label`).
3. TLS and hardened reverse-proxy deployment.
4. PostgreSQL migration / multi-writer concurrency and automated encrypted backup design.
5. Containerized / resource-limited worker isolation and rate limiting.
6. Python vulnerability scan (`pip-audit`/`osv-scanner`) and periodic refresh of `npm audit` + SBOM (`v5_sbom_cyclonedx.json` remains historical pre-Playwright V5 snapshot).
7. CSP `style-src 'unsafe-inline'` tightening and optional ESLint setup.
8. Dependency and release review prior to any public tag or announcement.
9. `OD-22` repository visibility decision (observed `PUBLIC`, unchanged).
10. Target C physical-unit identity ground-truth gap (VisA/TWIN limitations remain unchanged; no automatic physical-unit identity classifier exists).

---

## 7. Out-of-Scope Confirmations

- V8 performed **no** push, release tag, remote deployment, auth/TLS/PostgreSQL work, repository visibility change, dataset/model download, VisA/TWIN ingestion, persistent `$DATA_ROOT/visual_review/` write, Python/JS dependency version bump, or edits to `OD-01`–`OD-31` / `protocol-v0.9-pre-data`.
- **`V9` has not started.**
