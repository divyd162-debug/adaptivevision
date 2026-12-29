# V7 Security Hardening, Browser E2E & Release Readiness — AdaptiveVision Visual Retrieval & Review

**Date:** 29 December 2026
**Track:** Separate application track (*AdaptiveVision Visual Retrieval & Review*) — **not** resumed PatchCore `S4`–`S14`
**Status:** Local-only milestone complete (`V0`–`V7`, local commits only, not pushed). **Not approved for remote hosting or public deployment** — remote deployment / public release remains a separate future owner gate (`V8` not started).
**Baseline:** Parent commit `2dee14da8c1911b782afb2d6f17cb6e7937f21fc` (`V6`); `origin/main` `2d740014c29d78c5e10d23e25d2a1224cf5539d9`; S0 tag `protocol-v0.9-pre-data` (`f64e66184af18bc60179e95278fa84b3fdbee47e` → `bee219ee021d26dfe0fa1236ebe1795b91919a16`) unchanged.

---

## 1. Threat Model & Trust Boundaries

The local MVP operates as a **single-user, loopback-only** application:

| Boundary | Enforcement Mechanism | Residual Risk (Local vs. Remote) |
|---|---|---|
| Network binding | `VisualReviewAppConfig.bind_host` restricted to `Literal["127.0.0.1", "::1"]`; `demo.cli` and Vite dev server bind `127.0.0.1` only. | Local processes on the same OS account can reach the loopback port (no user auth in MVP). |
| Browser → API | `Host`-header allowlist (`127.0.0.1`, `::1`, `localhost`), `Origin` check on `POST`/`PUT`/`PATCH`/`DELETE`, zero wildcard CORS, defensive security headers (`CSP`, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy: no-referrer`, `CORP`, `COOP`). | `Origin` validates loopback hostname rather than exact scheme+port; insufficient for multi-origin / remote hosting. |
| Untrusted image uploads | Fail-closed Pillow decode + magic-byte sniffing, `25 MiB` / `10,000×10,000` / `25M` px limits, JPEG/PNG/WebP non-animated only, no archives, copy-only UUID paths (`0700`/`0600`), never executes uploaded content. | Local disk exhaustion if user repeatedly uploads valid images; no per-user quota or rate limiting. |
| SQLite & review history | Stdlib `sqlite3`, parameterized queries only, `PRAGMA foreign_keys=ON`, `BEGIN IMMEDIATE`, `BEFORE UPDATE`/`BEFORE DELETE` append-only triggers on `review_events`, forward-only migrations (`0001`–`0003`). | Single-writer contention precludes concurrent multi-user remote traffic. |
| Object & SPA file serving | Resolved path containment checks (`is_relative_to`), `O_NOFOLLOW` single-`fd` reads with SHA-256 verification before streaming; SPA fallback refuses `/api/*` and symlink targets. | No encrypted-at-rest layer or automated off-host backup daemon. |
| Model inference worker | Separate subprocess in `.runtime/bdup-venv`, `shell=False`, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `local_files_only=True`, pinned `model.safetensors`/`config.json`/`preprocessor_config.json` SHA-256 checks, no `pickle` loads. | Relies on OS-level isolation; no container/seccomp sandbox. |
| Diagnostics & exports | `GET /api/v1/diagnostics` omits absolute host paths, env vars, and internal config and sends `Cache-Control: no-store`. JSONL export omits filesystem paths and `idempotency_key`; `Content-Disposition` uses UUID filename. | `reviewer_label` is self-reported metadata, not authenticated identity. |
| Frontend rendering | React JSX auto-escaping; zero `dangerouslySetInnerHTML`, zero dynamic HTML/script injection, zero external CDN/font requests. | `CSP` allows `style-src 'unsafe-inline'` for React inline style props (zoom transforms). |

---

## 2. Security Audit Findings & Corrections

| Severity | Finding | Resolution / Status |
|---|---|---|
| **P0** | None identified across SQL, file storage, subprocess invocation, upload validation, append-only triggers, export sanitization, or JSX rendering. | Confirmed by code review & regression tests. |
| **P1** | Missing HTTP `Host`-header allowlist exposed the loopback server to DNS-rebinding requests from attacker-controlled hostnames. | **Fixed** in `src/adaptivevision/visual_review/api/app.py` (`_extract_hostname`, `allowed_hosts=("127.0.0.1", "::1", "localhost")`). Rejects `evil.example`, `0.0.0.0:8000`, `192.168.1.5`, `testserver`, `user@127.0.0.1`, and empty/malformed hosts with `400 INVALID_HOST`. |
| **P1** | Missing `Origin` verification on mutating HTTP methods (`POST`, `PUT`, `PATCH`, `DELETE`) permitted cross-origin browser requests to loopback. | **Fixed** in `app.py`: non-loopback, malformed, or `null` `Origin` headers receive `403 CROSS_ORIGIN_REJECTED`. |
| **P1** | Missing defensive browser response headers (`CSP`, `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`, `CORP`, `COOP`, and `Cache-Control: no-store` on `/api/v1/diagnostics`). | **Fixed** in `app.py` (`_apply_security_headers` runs on both normal and middleware-rejected responses). |
| **P2** | **Real circular import bug** in `python -m adaptivevision.visual_review.indexing.cli` when launched in a fresh Python process (`indexing/index_builder.py` → `services/__init__.py` → `diagnostics.py`/`retrieval_service.py` → `index_builder.py`), caught by Playwright E2E. | **Fixed:** moved `compute_source_manifest_digest` import inside `build_startup_diagnostics()` in `services/diagnostics.py`, removed the upward `services.collection_service.utc_now_iso` import from `indexing/index_builder.py`, and defined local `_utc_now_iso()` (`%Y-%m-%dT%H:%M:%S.%fZ`). Verified via fresh-subprocess `indexing.cli --help` test in `tests/visual_review/test_v7_security.py`. |
| **P2** | `runpy` `RuntimeWarning` caused by eager CLI import in `src/adaptivevision/visual_review/demo/__init__.py`. | **Fixed** by removing the eager import; verified with `python -W error::RuntimeWarning -m adaptivevision.visual_review.demo.cli --help`. |
| **P2** | Unbounded CLI flags `--port` and `--max-images` in `src/adaptivevision/visual_review/demo/cli.py`. | **Fixed:** validates `--port` in `1..65535` and `--max-images >= 2` via `parser.error(...)`. |
| **P3** | `Origin` check compares loopback hostname rather than exact scheme+port. | Documented trade-off for local dev ergonomics; tighten to exact origin + CSRF tokens before any multi-user/remote deployment. |
| **P3** | `CSP` includes `style-src 'self' 'unsafe-inline'` for React inline style props. | Documented trade-off; refactor to CSS classes/nonces before remote hosting. |
| **P3** | `StarletteDeprecationWarning` (`httpx` vs `httpx2` in `fastapi.testclient`). | Intentionally retained; avoids unrequested churn in hash-pinned `requirements-visual-review*.lock`. |
| **P3** | No ESLint config in `apps/visual_review_web/`. | Documented trade-off; strict `tsc --noEmit`, Vitest/RTL, and Playwright E2E remain active. |

All backend test modules and `demo/cli.py` pass `base_url="http://127.0.0.1"` to `TestClient` because production middleware now rejects Starlette's synthetic `testserver` host.

---

## 3. Browser-Driven End-to-End Testing (Playwright)

Added `@playwright/test@1.66.1` (dev-only) in `apps/visual_review_web/package.json` and `package-lock.json` (transitive `playwright@1.66.1` and `playwright-core@1.66.1`; all `Apache-2.0`, fetched from `registry.npmjs.org` with SHA-512 integrity). Headless Chromium (`chromium_headless_shell-1260`) is stored in the local user Playwright cache outside Git. `apps/visual_review_web/vite.config.ts` excludes `e2e/**` from Vitest; `.gitignore` excludes `apps/*/test-results/` and `apps/*/playwright-report/`.

**Architecture:** `apps/visual_review_web/e2e/server.py` launches the real FastAPI app bound to `127.0.0.1:0` (`access_log=False`), serving the real built `apps/visual_review_web/dist/` SPA against a real SQLite database inside `TemporaryDirectory(prefix="av_v7_e2e_")`, wired to the real `.runtime/bdup-venv` offline `DINOv2-small` worker and verified local checkpoint (`$DATA_ROOT/models/facebook_dinov2-small`). Zero backend mocks are used; only deterministic generated PNG/GIF fixtures are created in a temporary directory.

**Scenarios verified in `apps/visual_review_web/e2e/visual_review.spec.ts` (`1 passed`, `7.4s` test / `8.1s` total):**

1. Diagnostics readiness (`status=ready`, `worker.status=ready`, `offline_only=true`), zero absolute path leakage, defensive response headers + `Cache-Control: no-store`, and cross-origin `POST` rejection (`403`).
2. Empty Collections listing.
3. Collection creation via UI form.
4. Empty Collection overview + missing-index notice.
5. Batch upload: `4` valid PNGs (including `1` exact-byte duplicate), `1` rejected GIF, `1` corrupt PNG (`UNSUPPORTED_MEDIA_TYPE: unrecognized or unsupported image file`), duplicate candidate feedback (`1`).
6. Search screen with missing index (`INDEX_MISSING` error alert + `indexing.cli` command hint).
7. Real immutable index build using `python -m adaptivevision.visual_review.indexing.cli` + offline CPU `DINOv2-small` worker.
8. Search reload (`Index ready`), hybrid retrieval results, separated `DINOv2 cosine` channel display, and explicit `NOT identity confidence` banner.
9. Side-by-side comparison viewport + zoom controls (`200%`, `Fit (100%)`).
10. Ontology validation: rejects `physical_unit=same` + `product_model=different` with alert banner.
11. Valid review creation (`different` unit / `same` model → `"Same product model, different physical units"`), confirmation modal dismissal via `Escape`, then submit Event 1.
12. Superseding correction (`insufficient_image_quality` → Event 2), `SUPERSEDED` status visible.
13. History screen reload, `All immutable events (2)` tab, authoritative `CURRENT` / `SUPERSEDED` badges, and `Supersession timeline (2 event(s))` pair detail route.
14. Sanitized JSONL audit export + real browser file download + `SHA-256` verification against `manifest.content_sha256` (`record_count=2`, zero temp paths, zero `idempotency_key`).
15. Nonexistent collection UUID error state (`COLLECTION_NOT_FOUND` alert + `Refresh` retry button), zero `pageerror` exceptions, zero CSP violations, and verified deletion of `workspace_root` on server teardown.

*Coverage note:* Pagination and authoritative status past `200` reviewed pairs are covered by V5.1/V6 backend and Vitest/RTL tests rather than repeating 200+ UI submissions inside the single Playwright flow.

---

## 4. Dependency Vulnerability Audit (Separate Python vs. JavaScript)

- **Python (`requirements-visual-review.lock`, `requirements-visual-review-dev.lock`, `requirements.lock`, `requirements-dev.lock`):**
  - **Scan status: NOT performed.** No local vulnerability scanner (`pip-audit`, `osv-scanner`, `cyclonedx-py`, `syft`, or `safety`) is installed in the existing environments, and no unauthorized global installs or downloads were performed.
  - **Do NOT claim zero Python vulnerabilities.** `npm audit` does **not** cover Python dependencies.
  - **Exact command for a separately authorized audit** (inside an isolated audit environment with network access or local advisory DB):
    ```bash
    pip-audit -r requirements-visual-review.lock -r requirements-visual-review-dev.lock
    # or:
    osv-scanner --lockfile=requirements-visual-review.lock --lockfile=requirements-visual-review-dev.lock
    ```
  - Existing Python lockfiles (`requirements*.lock`) and `pyproject.toml` were **not** modified in V7.
- **JavaScript (`apps/visual_review_web/package.json`, `package-lock.json`):**
  - V5 recorded `npm audit`: `0` vulnerabilities prior to adding `@playwright/test@1.66.1` (dev-only).
  - `npm audit` was **not** re-run against the network in V7 after adding `@playwright/test@1.66.1`; re-run `npm audit` in `apps/visual_review_web/` before any remote/public release.
  - `docs/visual_retrieval/v5_sbom_cyclonedx.json` remains the historical V5 snapshot (`185` components) recorded prior to adding `@playwright/test@1.66.1`.

---

## 5. Verification Summary

| Check | Result |
|---|---|
| S1 regression suite (`.venv`) | `pip check` clean; `53 passed in 0.22s` |
| V2–V7 backend suite (`.runtime/visual-review-venv`) | `pip check` clean; `76 passed, 1 warning in 11.21s` (`StarletteDeprecationWarning`) |
| Frontend `tsc --noEmit` | Passed (`0` errors) |
| Frontend `vitest run` | `9 passed (9)` in `1.82s` |
| Frontend `vite build` | Built in `102ms` (`dist/index.html` `0.48 kB`, CSS `12.89 kB`, JS `330.81 kB`) |
| Playwright real browser E2E (`npm run test:e2e`) | `1 passed (8.1s)` (test `7.4s`); temp workspace deleted on teardown |
| `demo.cli --help` with `-W error::RuntimeWarning` | Exit `0`, zero `RuntimeWarning` |
| `indexing.cli --help` fresh subprocess | Exit `0`, zero circular import |
| `DATA_ROOT/visual_review` existence check | Absent (`DATA_ROOT_VR_EXISTS=NO`) |
| Machine headroom | `73 GiB` free on `/System/Volumes/Data` |

---

## 6. Deployment Requirements & Blockers (Before Any Remote / Public Release)

This application is **local-only** and **NOT production-ready for remote or multi-user deployment**. The following controls are mandatory blockers before any future remote hosting decision:

1. **Authentication, authorization & sessions:** Replace self-reported `reviewer_label` with real authenticated identities, RBAC (viewer/reviewer/admin), HttpOnly/Secure/SameSite session cookies or short-lived tokens, and server-verified CSRF tokens.
2. **TLS & reverse proxy:** Terminate HTTPS at a hardened reverse proxy; enforce HSTS, strict exact `Origin` and `Host` matching, request body size limits, and upload timeouts.
3. **Database & concurrency:** Replace SQLite single-writer storage with PostgreSQL (or equivalent) if concurrent reviewers or multi-process workers are required; add automated encrypted backups (`VACUUM INTO` / Online Backup API applies to local single-user SQLite only).
4. **Worker & media isolation:** Move image decoding and model inference behind isolated, resource-limited job workers (memory/CPU/timeout cgroups or containers) with rate limiting and abuse protection.
5. **CSP & frontend linting:** Remove `style-src 'unsafe-inline'` via CSS classes or nonces; add ESLint and refresh `v5_sbom_cyclonedx.json` to include V7 dev dependencies.
6. **Vulnerability scanning:** Complete separately authorized `pip-audit`/`osv-scanner` scans for Python lockfiles and re-run `npm audit` covering `@playwright/test@1.66.1`.
7. **Evaluation & governance gates:** Physical-unit identity evaluation (Target C) remains incomplete (no independently verified dataset held; VisA/TWIN limitations unchanged). Repository visibility (`OD-22`) was observed `PUBLIC` and remains unchanged; no push, release tag, or public announcement is authorized in V7.

---

## 7. Known Limitations & Out-of-Scope Confirmations

- V7 performed **no** remote push, release tag, deployment, visibility change, dataset/model download, VisA/TWIN ingestion, Python lockfile edit, or PatchCore `OD-01`–`OD-31` / `protocol-v0.9-pre-data` edit.
- Human review assertions remain human judgments recorded with rationale/evidence, never automatic identity verdicts or scientific ground truth.
