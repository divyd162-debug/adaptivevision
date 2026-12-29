# V9 Release Candidate Audit & Publication Readiness Decision — AdaptiveVision Visual Retrieval & Review

**Date:** 30 December 2026
**Track:** Separate application track (*AdaptiveVision Visual Retrieval & Review*) — **not** resumed PatchCore `S4`–`S14`
**Audited commit range:** `origin/main` (`2d740014c29d78c5e10d23e25d2a1224cf5539d9`) → `HEAD` (`7a3a39231bef44134037de1b937b71ba5c2d6d26`, `10` commits ahead, `0` behind)
**Preserved S0 tag:** `protocol-v0.9-pre-data` (`f64e66184af18bc60179e95278fa84b3fdbee47e` → `bee219ee021d26dfe0fa1236ebe1795b91919a16`, unchanged locally & remotely)
**Status:** Audit complete, committed locally only (**not pushed**). **`V10` has NOT started.**

---

## 1. Release-Gate Verdict

> ### **`CONDITIONAL GO` — for a controlled portfolio source publication only**
>
> **Scope:** Authorizes recommending the `V0`–`V8` codebase strictly as *"a human-in-the-loop visual retrieval and review system"* for local portfolio review or an owner-authorized GitHub push.
> **Does NOT authorize or claim:** production readiness, multi-user security, remote hosting, automatic physical-unit identity detection, physical-unit identity accuracy, or Python vulnerability-free status.
> **Decision authority:** This audit does **not** push, publish, tag, or change repository visibility on the owner's behalf.

**Conditions attached to portfolio publication:**
1. Explicit owner authorization to push `main` and confirmation of `OD-22` visibility (currently observed `PUBLIC`).
2. Confirm GitHub-hosted CI (`.github/workflows/ci.yml`) succeeds on `ubuntu-24.04` on the authorized push/PR (*remote execution is currently unverified*).
3. Keep the unperformed Python vulnerability scan, historical pre-Playwright V5 SBOM status, and Target C physical-unit ground-truth gap prominently disclosed — or execute a separately authorized `pip-audit`/`osv-scanner` pass beforehand.

---

## 2. Commit-Range & Tracked-Artifact Audit (`origin/main..HEAD`)

- **Commits reviewed (`10`):** `7a1a646` (`V0`), `72382e0` (`V1`), `c45a113` (`V2`), `035a486` (`V3`), `58fb928` (`V4`), `0f9a17b` (`V5`), `dbf4774` (`V5.1`), `2dee14d` (`V6`), `b01de69` (`V7`), `7a3a392` (`V8`) — conventional commit messages, linear history, zero merge/fixup noise.
- **Path inventory:** `117` paths touched (`112` added, `5` modified: `.gitignore`, `README.md`, `SHA256SUMS.txt`, `docs/00_DOCUMENT_MAP.md`, `docs/implementation/01_IMPLEMENTATION_ROADMAP.md`).
- **Historical & S1 preservation:** `0` edits to `OD-01`–`OD-31` (`01_DECISION_REGISTER.md`), `04_SOURCE_REGISTER.md`, `05_OPTION_B_SCOPE_PIVOT_AMENDMENT.md`, `01_PROJECT_CHARTER.md`, `02_ALGORITHM_SPECIFICATION.md`, `01_RESEARCH_PROTOCOL_DRAFT.md`, `pyproject.toml`, `requirements*.lock` (S1/bdup), or `src/adaptivevision/{config,provenance}/`.
- **Binary & size scan (`154` tracked files including `SHA256SUMS.txt`):** `0` binary files (`b"\x00"` check clean). Only file `>200 KB` is pre-existing `docs/planning/DRAFT_INTEGRATED_MASTER_PLAN_REVIEW.md` (`203,950` bytes).
- **Privacy & secret scan:**
  - Across `origin/main..HEAD` added lines: `0` real secrets/tokens/keys, `0` real emails (regex matched Python decorators `@pytest.fixture` / `@router.get`), `0` Mac hostnames/serials, `1` intentional negative test vector (`192.168.1.5` in `tests/visual_review/test_v7_security.py`), `1` regex literal (`scripts/check_repo_hygiene.py:60`).
  - Across all tracked files: `0` secrets, `0` emails, `0` private IPs (excluding test vector), `0` Mac hostnames; `1` pre-existing historical home-path line on `origin/main` (`docs/prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md:15`, unmodified by governance policy).
  - No SQLite files, `.npy`, model weights, demo images, Playwright reports, or dataset contents are tracked.
  - External `$HOME/Datasets/AdaptiveVision/visual_review` does not exist; `DINOv2-small` checkpoint SHA-256s verified read-only (`config.json` `1809f83e...`, `model.safetensors` `ae1e99fc...`, `preprocessor_config.json` `14e780d8...`).

---

## 3. Public Portfolio Accuracy Audit

| Claim Area | Status Classification | Evidence / Notes |
|---|---|---|
| Multi-channel visual retrieval (raw SHA-256, `canonical_rgb_v1`, S3-exact `dHash`/`pHash`) | Implemented, tested locally, CI-covered | `tests/visual_review/test_fingerprints.py`, `test_exact_search_and_hybrid.py` |
| Offline CPU `DINOv2-small` CLS embedding worker | Implemented, tested locally **only** | `test_dinov2_worker.py` (`1/1`), `visual_review.spec.ts` (`1/1`); **not run in CI** (no weight download) |
| Exact blocked Top-K cosine (`exact_blocked_cosine_fp64acc_v1`) & `rrf_k60_v1` display fusion | Implemented, tested locally, CI-covered | Explicitly labeled non-confidence display ordering |
| Immutable index generations (`0002_index_generations.sql`, `indexing.cli`) | Implemented, tested locally, CI-covered | Circular-import bug fixed in V7; verified in fresh subprocess |
| Pairwise 4-D human review (`VR-ADR-018`), append-only triggers, supersession, idempotency | Implemented, tested locally, CI-covered | `0003_pairwise_reviews.sql` `BEFORE UPDATE`/`BEFORE DELETE` triggers verified |
| Authoritative `is_current` history & targeted lookup past `200` reviews | Implemented, tested locally, CI-covered | V5.1 + V6 backend & Vitest tests (`205`–`207` events) |
| Sanitized `review_audit_export_v1` JSONL export + `content_sha256` | Implemented, tested locally, CI-covered | Verified in backend, Vitest, model-free & model-backed Playwright E2E |
| Synthetic benchmark (`synthetic_retrieval_bench_v1_1`, `c538389d...`) | Implemented, tested locally (V5.1 historical) | `40` synthetic images, `source_group_id` ≠ physical-unit identity; not re-run in V8/V9 |
| Browser E2E (model-free CI smoke vs. full model-backed) | Both implemented & tested locally | `ci_smoke.spec.ts` CI-compatible; `visual_review.spec.ts` local-only |
| GitHub-hosted CI execution (`.github/workflows/ci.yml`) | **Not tested remotely** | Local `PyYAML` + macOS worktree repro only |
| Automatic physical-unit identity detection / Target C accuracy | **Unsupported** | VisA physical-unit eval not completed; TWIN has operational construct limits |
| Production readiness / multi-user security / remote hosting | **Unsupported / Planned (gated)** | Local-only loopback MVP |

**Documentation corrections made in V9:**
- Fixed stale `V0.4`, `V0.5`, `V0.7`, and `V8.1` status cells in [`docs/00_DOCUMENT_MAP.md`](../00_DOCUMENT_MAP.md) (previously still listed V5 counts, `V6 next, not started`, and `VR-ADR-001`–`VR-ADR-026`) and explicitly labeled `v5_sbom_cyclonedx.json` as a historical pre-Playwright V5 snapshot.
- Left historical milestone reports (`V1`–`V8`) and frozen spec snapshots (`00`–`05`) untouched to preserve audit history.
- Verified `README.md`, `V7`, and `V8` contain **zero** overclaims (all matches for `"production-ready"` / `"zero Python vulnerabilities"` were explicit prohibitions/negations).

---

## 4. Security & Privacy Release Gate

Code-level spot checks confirmed: zero `dangerouslySetInnerHTML`/`innerHTML`/`outerHTML`/`eval`/`exec`/`pickle`/`yaml.load`/`shell=True`/`CORSMiddleware`/wildcard CORS across `src/adaptivevision/visual_review/` and `apps/visual_review_web/src/`; `O_NOFOLLOW` single-fd SHA-256 verification and `0700`/`0600` permissions in `storage/image_store.py`; `shell=False`, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `local_files_only=True`, and timeout in `dinov2_client.py`/`dinov2_worker.py`; `BEFORE UPDATE`/`BEFORE DELETE` `RAISE(ABORT)` triggers in `0003_pairwise_reviews.sql`; UUID `Content-Disposition` filenames and zero `idempotency_key`/path leakage in `audit_export_service.py`; loopback `Host` allowlist, mutating `Origin` guard, `CSP`/`DENY`/`nosniff`/`no-referrer`/`CORP`/`COOP`, and `Cache-Control: no-store` on `/api/v1/diagnostics`.

| Severity | Remaining Issue | Impact | Remediation | Blocks Local Portfolio Demo? | Blocks Remote Deployment? |
|---|---|---|---|---|---|
| **P1** *(remote)* | No authentication, RBAC, or sessions (`reviewer_label` self-reported) | Anyone reaching the socket can read/write reviews | Add authN/authZ, HttpOnly/Secure/SameSite sessions | No (loopback only) | **Yes** |
| **P1** *(remote)* | No TLS / reverse proxy | Plaintext HTTP unsuitable over untrusted networks | Reverse proxy with TLS + HSTS + upload timeouts | No (loopback only) | **Yes** |
| **P2** *(remote)* | Single-writer SQLite & no automated encrypted backup daemon | Contention under concurrent users; local-only backup | PostgreSQL + scheduled encrypted backups | No | **Yes** |
| **P2** *(supply chain)* | **Python vulnerability scan NOT performed** | Unknown CVE exposure in Python lockfiles | Run `pip-audit`/`osv-scanner` in authorized isolated env | Conditional (disclose) | **Yes** |
| **P3** | `Origin` check matches loopback hostname, not exact scheme+port; no CSRF token | Local cross-port web page could target loopback API | Exact origin matching + CSRF tokens | No | **Yes** |
| **P3** | `CSP` allows `style-src 'unsafe-inline'` for React inline zoom styles | Slightly weaker XSS defense-in-depth | Move inline styles to CSS classes/nonces | No | **Yes** (harden) |
| **P3** | No container/cgroup sandbox or rate limiting on worker & uploads | Local disk/CPU exhaustion risk | Isolated resource-limited worker + quotas | No | **Yes** |
| **P3** | `StarletteDeprecationWarning` (`httpx` vs `httpx2`); no ESLint config; stale V5 SBOM | Maintenance debt only | Planned upgrade/lint/SBOM refresh | No | No (recommended) |

---

## 5. Supply-Chain & Dependency Review

- **JavaScript (`apps/visual_review_web/package-lock.json`):** `npm audit` re-run in V8 (`2026-12-30`, `npm 10.9.3`, `node v22.19.0`) against the current lockfile including `@playwright/test@1.66.1`, `playwright@1.66.1`, and `playwright-core@1.66.1` (`Apache-2.0`, `dev: true`): **`0` vulnerabilities** (`162` total deps: `10` prod, `153` dev, `50` optional; `0` missing licenses: `MIT` `111`, `Apache-2.0` `29`, `MPL-2.0` `12`, `MIT-0`/`BSD-2-Clause`/`ISC`/`BSD-3-Clause` `2` each, `BlueOak-1.0.0`/`CC0-1.0` `1` each). Note: `npm ci` on macOS arm64 installs `116` packages (skipping other-OS optional binaries).
- **Python (`requirements*.lock`):** **Vulnerability scan NOT performed** (`pip-audit`, `osv-scanner`, `cyclonedx-py`, `syft`, `safety` absent locally; no unauthorized downloads). `pip check` only verifies dependency resolution, **not** security.
- **SBOM ([`v5_sbom_cyclonedx.json`](v5_sbom_cyclonedx.json)):** `CycloneDX 1.5`, `185` components, `0` missing licenses, `timestamp: None`, **`0` Playwright entries — explicitly STALE / historical V5 snapshot** predating V7's addition of `@playwright/test@1.66.1`. Retained untouched for audit history; no new SBOM generator was downloaded.

---

## 6. Fresh-Checkout Reproducibility (Isolated Temporary `git worktree`)

Executed at `HEAD` (`7a3a392`) inside a detached temporary `git worktree` (never touching `.venv`, `.runtime/`, `node_modules/`, or `$DATA_ROOT`; cleaned up and verified removed on exit):

- **Actually executed & passed:**
  - Fresh S1 venv (`CPython 3.12.16` base, `requirements-bootstrap.lock` → `requirements-build.lock` → `requirements.lock` → `-e .` → `requirements-dev.lock`): `pip check` clean, **`53 passed in 0.40s`**.
  - Fresh app venv (`requirements-visual-review.lock` + `requirements-visual-review-dev.lock`, `--require-hashes --no-deps`): `pip check` clean, **`75 passed, 1 warning in 11.06s`** (`StarletteDeprecationWarning`). *(Harmless pip `25.0.1 -> 26.3.1` notice printed.)*
  - Fresh `npm ci --prefer-offline --no-audit --no-fund`: `added 116 packages in 1s`.
  - Fresh `npm run typecheck` (`0` errors), `npm test` (`9/9` in `1.80s`), `npm run build` (`384ms`).
  - Fresh model-free Playwright E2E (`AV_E2E_NO_MODEL=1 npm run test:e2e:ci`): **`1 passed (3.6s)`** (test `2.8s`, using cached local Chromium).
  - Fresh `python3 scripts/check_repo_hygiene.py --verify-checksums`: **`HYGIENE_OK mode=hygiene+checksums files=153`**.
- **Reviewed only (not re-run inside temp worktree):**
  - Local model-backed `test_dinov2_worker.py` and `visual_review.spec.ts` (last passed in V8 `verify_local.sh --with-model-e2e`).
  - `demo.cli --serve` / `--self-test` (`--help` verified flags match docs verbatim; runtime last verified in V6).
  - `evaluation.benchmark` (`synthetic_retrieval_bench_v1_1`, last verified in V5.1).

---

## 7. CI Workflow & Portfolio Demo Readiness

- **`.github/workflows/ci.yml`:** Verified triggers (`push`/`pull_request` on `main`, `workflow_dispatch`), `permissions: contents: read`, concurrency cancellation, `ubuntu-24.04` runners, timeouts (`5m`/`15m`/`10m`/`15m`), full 40-char SHA pins on all 4 actions, `persist-credentials: false`, hash-pinned pip installs, `npm ci`, model-free `AV_E2E_NO_MODEL=1` smoke E2E, failure-only artifact upload (7d), and zero secrets/`DATA_ROOT`/home paths. `actionlint`/`yamllint` absent locally.
- **> GitHub-hosted CI execution remains unverified until an authorized push or pull request occurs.**
- **Portfolio demo script ([`V8_PORTFOLIO_DEMO_SCRIPT.md`](V8_PORTFOLIO_DEMO_SCRIPT.md)):** Covers all 10 interviewer points (problem, hash/similarity limits, architecture, DINOv2 role, evidence ranking, non-confidence framing, 4-D ontology, immutable history/supersession, sanitized export, limitations/future work). Manual synthetic-only 6-screen capture instructions retained; zero binary PNGs committed.

---

## 8. Categorized Remaining Items

- **Portfolio publication blockers / conditions:** (1) Owner push authorization & `OD-22` visibility confirmation (`PUBLIC`, unchanged); (2) verify remote GitHub Actions CI run after authorized push; (3) disclose unperformed Python vulnerability scan (or run authorized scan first).
- **Optional improvements:** Refresh CycloneDX SBOM to include V7 Playwright packages, add ESLint, migrate `httpx` → `httpx2` to clear `StarletteDeprecationWarning`, run `actionlint` if installed later, capture temporary demo screenshots for live interviews.
- **Remote deployment blockers:** Auth/RBAC/sessions, TLS/reverse proxy, exact-origin CSRF tokens, PostgreSQL/concurrency & encrypted backups, containerized worker isolation & rate limits, CSP `style-src` tightening, Python vuln scan.
- **Research / data limitations:** VisA physical-instance identity eval incomplete; TWIN operational construct limits unchanged; Target C physical-unit ground-truth dataset not held; original PatchCore `S4`–`S14` paused.

---

## 9. Out-of-Scope Confirmations

V9 performed **no** push, release tag, deployment, repository visibility change, auth/TLS/PostgreSQL implementation, dataset/model download, global tool install, `OD-01`–`OD-31` edit, or `protocol-v0.9-pre-data` edit. **`V10` has not started.**
