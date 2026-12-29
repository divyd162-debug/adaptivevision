# Implementation Roadmap — Visual Retrieval & Review

**Version:** 0.8 (V9-updated baseline; see [`V1_BASELINE_AUDIT.md`](V1_BASELINE_AUDIT.md)–[`V9_RELEASE_CANDIDATE_AUDIT.md`](V9_RELEASE_CANDIDATE_AUDIT.md))

**Status:** Ordered implementation plan. `V0`–`V9` (local-only) are complete (local commits only, not pushed); **V9 verdict: `CONDITIONAL GO` for portfolio source publication only.** Remote deployment / public release and `V10` have **NOT** started and require a separate owner gate.

## 1. Track separation

This is a new application track. It does not resume the original PatchCore S4–S14 experiment, does not change `protocol-v0.9-pre-data`, and does not reinterpret P8.2–P8.6 results. The old research track remains paused and historically immutable.

## 2. Milestone graph

```text
V0 Specification integration & owner review   [DONE — 7a1a646]
          │
          ▼
V1 Baseline / reuse / environment audit       [DONE — 72382e0]
          │
          ▼
V2 Safe ingestion + inventory + exact SHA-256 [DONE — c45a113]
          │
          ▼
V3 Retrieval engine + offline DINOv2 worker + immutable indexes [DONE — 035a486]
          │
          ▼
V4 Review workflow + React UI + append-only history + audit export [DONE — 58fb928]
          │
          ▼
V5 Evaluation harness + dataset suitability + hardening + SBOM [DONE — 0f9a17b]
          │
          ▼
V5.1 Metric semantics + >200-review pair lookup hardening [DONE — dbf4774]
          │
          ▼
V6 Local packaging / ephemeral synthetic demo / setup guide [DONE — 2dee14d]
          │
          ▼
V7 Local security hardening / browser E2E / release readiness [DONE — b01de69]
          │
          ▼
V8 CI workflow / reproducibility / portfolio packaging [DONE — 7a3a392]
          │
          ▼
V9 Release candidate audit & publication decision [DONE — CONDITIONAL GO, local only]
          │
          └── Separate gate: authorized push / V10 / remote deployment [NOT STARTED]
```

## 3. Milestones and exit criteria

### V0 — Specification integration (completed — `7a1a6466ff401c26e84080c0233a3cc1eb21a661`)

**Scope:** reconcile this package with the complete P8.6 handoff and current repository; integrate only the new `docs/visual_retrieval/` documents; update the document map/roadmap with a clear separate-track link only if the local agent proves there is no conflict. Preserve historical docs and existing S1 code.

**Allowed:** read-only repo/hand-off inspection and documentation changes.

**Not allowed:** source code, package installation, dataset/model acquisition, inference, experiments, public branch push, release tag or visibility changes.

**Exit criteria:** docs cross-links valid; all assumptions/open decisions explicit; local diff contains only approved documentation paths; no checksum/history changes outside the intended docs and manifest. Stop for owner review.

### V1 — Baseline, reuse and environment audit (completed on commit — docs-only)

**Outcome:** Completed in [`V1_BASELINE_AUDIT.md`](V1_BASELINE_AUDIT.md) (`2026-12-29T16:18:08Z`): Git/tag/manifest baseline verified; S1 modules audited (`hashing.py` reusable as-is with streaming wrappers, `cache.py` reusable with adapter for small/medium single-writer blobs, `RuntimeConfig` pattern reusable in separate app config); `.venv` `pip check` clean (`sqlite3 3.54.0`), **`pytest` absent** (S1 tests NOT executed — V2 entry blocker); DINOv2-small & S3 artifact SHA-256s verified read-only (zero weight load / image decode / `.npy` load); machine baseline measured (`8.0 GiB` RAM, `3.63 GiB` swap used, `81.071 GB` free disk); `VR-ADR-005` and `VR-ADR-014`–`VR-ADR-020` recorded; `.gitignore` hardened; V0 trailing whitespace resolved. **V2 entry prerequisites:** restore `requirements-dev.lock` (`pytest`) to run S1 tests, approve `VR-ADR-018` ontology sync on `00_PRODUCT_SPECIFICATION.md` §5, and define explicit upload/pixel limits.

**Scope:** inspect current Git baseline, working tree, Python environments, dependency locks, S1 config/provenance APIs, external `DATA_ROOT`, P8.6 inventory and S3 artifact manifests; measure current RAM/swap/disk and MPS status; verify local DINOv2 model file and preprocessing config if reuse is desired.

**No code mutation at the beginning.** Produce a reuse matrix:
- reusable as-is;
- reusable after adapter/tests;
- not reusable;
- blocked by missing artifact/rights/metadata.

**Do not download** anything. If a model or data artifact is missing, stop and report the separate authorization required.

**Exit criteria:** verified baseline and exact file scope; no unresolved dependency conflict; measured storage headroom; model/index compatibility report; explicit plan for dependency isolation. Any actual install or environment mutation must be part of a scoped V1 implementation task and must remain project-local.

### V2 — Safe ingest and exact-duplicate foundation (completed on commit)

**Outcome:** Implemented in `src/adaptivevision/visual_review/` with isolated `.runtime/visual-review-venv` (`requirements-visual-review.lock`, `requirements-visual-review-dev.lock`, `pip check` clean) and documented in [`V2_IMPLEMENTATION_REPORT.md`](V2_IMPLEMENTATION_REPORT.md). Unblocked `.venv` dev lock (`53/53` S1 tests passing); added strict `VisualReviewAppConfig`, stdlib `sqlite3` `0001_initial.sql` + transactional migrations + append-only triggers, fail-closed Pillow validation (`25 MiB`, `10,000×10,000`, `25M` px, JPEG/PNG/WebP non-animated, zero archives), immutable copy-only storage with streaming SHA-256 and DB/FS rollback cleanup, and loopback-only `/api/v1` routes (`48/48` V2 synthetic tests passing). Decoded-pixel hashing, `pHash`/`dHash`, and embeddings remain deferred to `V3`.

**Scope:** supported image import, source manifest, stable asset IDs, SHA-256 byte hashes, canonical decoded-pixel hashing, thumbnail generation, strict validation, recoverable storage writes and collection inventory.

**Exit criteria:** all V2 import/provenance tests pass; malformed/path-traversal/oversized fixtures fail closed; idempotent import semantics proven; original bytes immutable; no large data committed to Git; artifact manifest hashes reconcile.

### V3 — Retrieval channels and index generations (completed on commit)

**Outcome:** Implemented in `src/adaptivevision/visual_review/{retrieval,worker,indexing}/`, `migrations/0002_index_generations.sql` (`user_version = 2`), `services/retrieval_service.py`, and `/api/v1` retrieval routes ([`V3_IMPLEMENTATION_REPORT.md`](V3_IMPLEMENTATION_REPORT.md)). Added `canonical_rgb_v1` (`rgba_over_white_v1`, `ignore_icc_raw_decoded_rgb_v1`), S3-exact `dhash_64_s3_v1`/`phash_64_s3_v1`, isolated offline CPU `DINOv2-small` worker (`.runtime/bdup-venv`, `max_abs_diff = 0.0`, `peak_rss = 336.95 MB`, `8.63s` 3-image smoke), bit-identical FP64-accumulated blocked Top-K over stored FP32 vectors, `rrf_k60_v1` non-confidence hybrid union, deterministic immutable index generations with atomic promotion, and read-only CLI-backed retrieval API (`59/59` V2+V3 + `53/53` S1 tests passing). `V4` (UI & pairwise review workflow) has **not** started.

**Scope:** separate pHash, dHash and pinned DINOv2-small CLS retrieval channels; exact chunked cosine Top-K; candidate union retaining independent ranks/scores; immutable index generation manifest; deterministic tie-breaking; per-asset error reporting.

**Dependencies:** V1 compatibility audit and V2 stable asset contract. Use existing local model artifacts only after path/checksum/revision/preprocessor verification. No model download by default.

**Exit criteria:** hash/embedding tests pass; chunked ranking matches reference; index asset order and descriptors reconcile; no NxN pair matrix; no automatic identity decisions; the model environment is isolated from the API environment; benchmark report describes resource use on the actual Mac.

### V4 — Human review workflow (completed on commit)

**Outcome:** Implemented in `migrations/0003_pairwise_reviews.sql` (`user_version = 3`), `repositories/reviews.py`, `services/{review_service,audit_export_service}.py`, `/api/v1` review/export routes + optional single-origin `spa_dist_dir` serving, and React 19 / TypeScript 7.1 / Vite 8 frontend in `apps/visual_review_web/` ([`V4_IMPLEMENTATION_REPORT.md`](V4_IMPLEMENTATION_REPORT.md)). Resolved `VR-ADR-018` structured four-dimension ontology (`00_PRODUCT_SPECIFICATION.md` §5 reconciled), append-only `review_events` triggers, transactional supersession, idempotency, retrieval-snapshot preservation, deterministic sanitized JSONL export (`review_audit_export_v1`), and all seven workstation screens (`64` backend + `53` S1 + `5` Vitest/RTL tests passing, `tsc --noEmit` & `vite build` green). `V5` has **not** started.

**Scope:** collection list, candidate queue, side-by-side viewer, independent retrieval evidence panel, relation ontology, rationale/evidence validation, append-only review events, supersession and audit history.

**Exit criteria:** review state tests pass; same-physical-unit evidence restriction enforced; supersession preserves history; no merge/delete controls; UI shows relation level and evidence channel accurately; exports reconcile with DB.

### V5 — Evaluation, security and acceptance closure (completed on commit)

**Outcome:** Implemented deterministic offline synthetic benchmark (`synthetic_retrieval_bench_v1` / `synthetic_fixture_v1`, 40 images, bit-identical `deterministic_output_sha256` across repeated runs), [`V5_DATASET_SUITABILITY_AND_LEAKAGE.md`](V5_DATASET_SUITABILITY_AND_LEAKAGE.md), P1 UI CLI hint fix (`indexing.cli`), CycloneDX 1.5 SBOM ([`v5_sbom_cyclonedx.json`](v5_sbom_cyclonedx.json), `185` components, `0` unknown licenses, `npm audit` `0` vulns; Python scanner gap noted), and hardened test suites (`67` V2–V5 + `53` S1 + `7` Vitest/RTL tests passing; [`V5_IMPLEMENTATION_REPORT.md`](V5_IMPLEMENTATION_REPORT.md)). `V6` has **not** started.

**Scope:** deterministic synthetic fixtures, labelled-pair import contract, retrieval metric implementation, leakage controls, security tests, dependency/license audit, documentation and demo data review.

**Exit criteria:** full backend/frontend test suite passes; retrieval metrics only reported for eligible labelled pairs; no claim exceeds dataset construct; no secrets or datasets in Git; audit export reproducible; known limitations documented.

### V6 — Local packaging and portfolio demonstration (completed on commit)

**Outcome:** Implemented ephemeral synthetic demo CLI (`adaptivevision.visual_review.demo.cli`), sanitized loopback diagnostics (`GET /api/v1/diagnostics`), authoritative SQLite `is_current` on review events (`HistoryPage.tsx` updated to remove the bounded `200`-row lookup hack), minor UI refresh/retry polish, and [`V6_DEMO_AND_SETUP_GUIDE.md`](V6_DEMO_AND_SETUP_GUIDE.md). End-to-end 40-image `--self-test` passed with offline CPU `DINOv2-small`, zero leaked paths, and automatic temp cleanup (`73` V2–V6 + `53` S1 + `9` Vitest/RTL tests passing). `V7` has **not** started.

**Scope:** one-command local startup, sample synthetic fixture, demo workflow, screenshots/gif if prepared from local UI, architecture/readme polish, reproducible setup guide.

**Exit criteria:** fresh local environment setup documented and tested; app binds loopback by default; no proprietary or unlicensed images/weights included; clear demo limitations; dependency and artifact manifests current.

### V7 — Local security hardening, browser E2E & release readiness (completed on commit; local-only)

**Outcome:** Implemented loopback `Host`-header DNS-rebinding allowlist (`127.0.0.1`, `::1`, `localhost`), mutating-request `Origin` CSRF rejection, defensive HTTP headers (`CSP`, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy: no-referrer`, `CORP`, `COOP`, `Cache-Control: no-store` on diagnostics), fixed the fresh-process `indexing ↔ services` circular import and `demo/__init__.py` `runpy` warning, bounded `demo.cli` `--port`/`--max-images`, added full-stack real-Chromium Playwright E2E (`@playwright/test@1.66.1`, offline CPU `DINOv2-small`, real download SHA-256 verification, zero `pageerror`/CSP violations), and documented deployment blockers + unperformed Python vulnerability scan in [`V7_SECURITY_AND_RELEASE_READINESS.md`](V7_SECURITY_AND_RELEASE_READINESS.md) (`76` V2–V7 + `53` S1 + `9` Vitest/RTL + `1` Playwright E2E passing). **Remote deployment / public release has NOT started.**

### V8 — Continuous integration, reproducibility & portfolio packaging (completed on commit; local-only)

**Outcome:** Added `.github/workflows/ci.yml` (`ubuntu-24.04`, full-SHA pinned actions, least-privilege `contents: read`, 4 jobs: `repo-hygiene`, `backend`, `frontend`, `browser-e2e-ci`, zero model downloads), cross-platform `scripts/check_repo_hygiene.py`, deterministic `scripts/verify_local.sh` (`--with-model-e2e` optional), model-free `apps/visual_review_web/e2e/ci_smoke.spec.ts` (`AV_E2E_NO_MODEL=1`, zero mock retrieval), refreshed `npm audit` (`0` vulnerabilities across `162` JS deps; Python scan still not performed), polished portfolio `README.md`, [`V8_CI_AND_PORTFOLIO_READINESS.md`](V8_CI_AND_PORTFOLIO_READINESS.md), and [`V8_PORTFOLIO_DEMO_SCRIPT.md`](V8_PORTFOLIO_DEMO_SCRIPT.md). **Remote GitHub Actions execution remains unverified** (local commit only; not pushed).

### V9 — Release candidate audit & publication readiness decision (completed on commit; local-only)

**Outcome:** Audited full `origin/main..HEAD` range (`10` commits, `117` paths, `0` binaries, `0` historical/S1 edits, `0` secrets/emails), verified security code invariants, classified implemented vs. local-only vs. CI vs. unsupported claims, labeled `v5_sbom_cyclonedx.json` historical (pre-Playwright), fixed stale `docs/00_DOCUMENT_MAP.md` cells, verified clean-checkout reproducibility in a detached temporary `git worktree` (`53` S1 + `75` backend + `9` UI + `1` model-free Playwright E2E + hygiene/checksums), and issued **`CONDITIONAL GO`** for portfolio source publication only ([`V9_RELEASE_CANDIDATE_AUDIT.md`](V9_RELEASE_CANDIDATE_AUDIT.md)). GitHub-hosted CI remains unverified until an authorized push; Python vuln scan remains **NOT performed**.

### Future gate — Authorized push / V10 / Remote deployment / public release (separate owner gate; not started)

Requires explicit owner push approval, `OD-22` visibility confirmation, remote CI verification, and (before any remote hosting) authentication, authorization, TLS, exact-origin CSRF tokens, PostgreSQL concurrency, encrypted backups, worker isolation, rate limits, Python/JS vulnerability scans, data residency, licensing and user consent. No automatic start after V9.

## 4. Global stop conditions

Stop and report without further mutation if:
- local HEAD/branch/remote or working tree differs from the expected baseline without explanation;
- a requested artifact path or DATA_ROOT is missing, a symlink, or unexpectedly points inside the Git repository;
- a checksum, manifest, source revision, model revision or preprocessing profile does not match;
- free storage falls below the owner-approved hard limit or is inadequate for the measured workload;
- image parsing or index integrity fails;
- a task requires an unapproved dataset/model download, external API, global/system change, destructive deletion or public release;
- the proposed change would alter S0–S3, OD-26/OD-29/OD-30/OD-31, the P8.6 handoff, or the original PatchCore spec;
- implementation requires inventing a threshold, identity ontology, dataset label or experimental claim not specified here.

## 5. Git and change control

- Verify `git status`, branch, HEAD, remotes and exact `origin/main` before every change.
- Never reset, clean, force-push, rebase shared history, overwrite user changes or stage broad globs.
- Add only the new docs in V0; do not rewrite historical research docs.
- Preserve `protocol-v0.9-pre-data` tag object and peeled target exactly.
- Keep datasets, images, thumbnails, descriptors, weights, model caches, exports and local DB out of Git.
- Public release, release tags and visibility changes remain separate gates.

## 6. Reporting format

Every milestone report separates: actual actions; exact files touched; tests/checks and outputs; measured vs estimated values; local/remote Git status; artifacts reused/downloaded/created; license status; limitations; open blockers; confirmation that out-of-scope work was not performed.
