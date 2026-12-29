# V4 Implementation Report — Human Review Workflow & Frontend

**Date:** 29 December 2026
**Track:** Separate application track (*AdaptiveVision Visual Retrieval & Review*) — **not** resumed PatchCore `S4`–`S14`
**Baseline parent commit (`V3`):** `035a486efef81a5a27fddb80cc0b09273f7c6dd5`
**Preserved S0 tag:** `protocol-v0.9-pre-data` (`f64e66184af18bc60179e95278fa84b3fdbee47e` → `bee219ee021d26dfe0fa1236ebe1795b91919a16`, unchanged)
**Remote `origin/main`:** `2d740014c29d78c5e10d23e25d2a1224cf5539d9` (unchanged; V4 is committed locally only, **not pushed**)
**Status:** V4 complete on local commit; **`V5` has NOT started**

---

## 1. Executive Summary

V4 implements the `VR-ADR-018` four-dimension pairwise human review ontology, forward-only SQLite append-only review persistence (`0003_pairwise_reviews.sql`, `user_version = 3`), transactional supersession and idempotency, retrieval-evidence snapshot preservation, deterministic sanitized JSONL audit export (`review_audit_export_v1`), optional single-origin SPA static serving, and the React 19 / TypeScript 7.1 / Vite 8 frontend in `apps/visual_review_web/` covering all seven workstation screens.

No VisA or TWIN images were ingested, no persistent demo collection or live `$DATA_ROOT/visual_review/` database was created, no Python dependencies were modified, and no historical PatchCore documentation or `OD-01`–`OD-31` decision was altered.

---

## 2. `VR-ADR-018` Structured Ontology & Reconciliation

Reconciled across [`00_PRODUCT_SPECIFICATION.md`](00_PRODUCT_SPECIFICATION.md) §5, [`02_DATA_MODEL_AND_API_CONTRACTS.md`](02_DATA_MODEL_AND_API_CONTRACTS.md), [`03_EVALUATION_AND_ACCEPTANCE.md`](03_EVALUATION_AND_ACCEPTANCE.md), [`05_GOVERNANCE_SECURITY_AND_LICENSING.md`](05_GOVERNANCE_SECURITY_AND_LICENSING.md), [`06_DECISIONS_AND_OPEN_ITEMS.md`](06_DECISIONS_AND_OPEN_ITEMS.md), backend DB/API validation, and frontend UI controls:

- **Dimensions:** `assessment_quality` (`sufficient` | `insufficient_image_quality`), `physical_unit_relationship` (`same` | `different` | `unknown`), `product_model_relationship` (`same` | `different` | `unknown`), `visual_relationship` (`similar` | `not_similar` | `unknown`).
- **Controlled evidence codes (8):** `distinct_serial_or_identifier`, `distinct_physical_markings`, `unique_damage_or_wear`, `viewpoint_consistency`, `manufacturing_detail`, `packaging_or_label_evidence`, `insufficient_reference_evidence`, `other`.
- **Enforced rules:** `unknown` always selectable and default (never accidental `same`); `insufficient_image_quality` forces all three relationship dims to `unknown`; `physical_unit_relationship = same` requires `sufficient`, non-empty `rationale`, at least one supporting evidence code (excluding `insufficient_reference_evidence`), and cannot coexist with `product_model_relationship = different`; `physical_unit_relationship = different` and decided `product_model_relationship` require `sufficient` and non-empty `rationale`.
- **UI-only derived display labels:** *"Same product model, different physical units"* (`different` unit + `same` model) and *"Visually similar only"* (`similar` visual + both identity dims `unknown`).
- **Boundary:** Human review assertions are auditable judgments — never automatically verified ground truth, never auto-merges or deletions, and never inferred from hashes, cosine similarity, or RRF rank.

---

## 3. Backend Implementation (`src/adaptivevision/visual_review/`)

| File | Role |
|---|---|
| `migrations/0003_pairwise_reviews.sql` | `STRICT` tables `review_events` (DB `CHECK` constraints, `UNIQUE` `idempotency_key`, `BEFORE UPDATE`/`BEFORE DELETE` append-only triggers) and `review_pair_current` (`pair_key` PK, `current_event_id` UNIQUE FK). |
| `repositories/reviews.py` | `REVIEW_SCHEMA_VERSION = "review_event_v1"`, `PAIR_KEY_DOMAIN = b"adaptivevision:pair_key:v1\x00"`, `canonicalize_pair()`, `validate_review_ontology()`, and `ReviewRepository` (`list_all_for_export` sorted `(pair_key ASC, created_at ASC, event_id ASC)`). |
| `services/review_service.py` | `BEGIN IMMEDIATE` write transactions inserting `review_events`, upserting `review_pair_current`, and appending `import_events` (`review_submitted` / `review_superseded`); strict `retrieval_snapshot` checks (forbids `confidence`/`identity_probability`/`probability`/`auto_merge`); idempotency replay vs `409 IDEMPOTENCY_CONFLICT`; strict supersession validation (`409 REVIEW_SUPERSESSION_CONFLICT`). |
| `services/audit_export_service.py` | `review_audit_export_v1` deterministic JSONL bundle (manifest line + canonical JSONL event lines; `content_sha256` excludes `exported_at`; strictly allow-listed fields with zero local paths, image bytes, embeddings, EXIF/GPS, usernames, hostnames, env vars, secrets, or `idempotency_key`). |
| `errors.py` | Added `InvalidPairError` (422), `CrossCollectionPairError` (422), `InvalidOntologyError` (422), `ReviewNotFoundError` (404), `StaleSupersessionError` (409), `IdempotencyConflictError` (409). |
| `api/app.py` | Bumped version to `0.4.0`; wired review/export services; added optional `spa_dist_dir` single-origin serving with symlink/containment guards that returns JSON `404` for `/api` and `/api/*` instead of serving `index.html`. |
| `api/routes.py` | Added `POST /api/v1/reviews` (`201` / `200` replay), `GET /api/v1/reviews/pairs/{pair_key}`, `GET /api/v1/collections/{collection_id}/reviews`, `GET /api/v1/collections/{collection_id}/review-events`, `GET /api/v1/collections/{collection_id}/reviews/export`. |

---

## 4. Frontend Implementation (`apps/visual_review_web/`)

Exact pinned dependencies (`package.json` + committed `package-lock.json`; `node v22.19.0`, `npm 10.9.3`; zero heavy UI frameworks):
- Runtime: `react@19.3.1`, `react-dom@19.3.1`, `react-router-dom@7.18.8`.
- Dev/test/build: `typescript@7.1.2`, `vite@8.4.6`, `@vitejs/plugin-react@6.4.0`, `vitest@5.1.2`, `@testing-library/react@16.3.3`, `@testing-library/dom@10.4.2`, `@testing-library/jest-dom@8.0.0`, `@testing-library/user-event@14.6.15`, `jsdom@29.1.1` (selected for Node `22.19.0` engine compatibility; `jsdom@30+`/`31+` required Node `>=22.22.2`), `@types/node@22.20.8`, `@types/react@19.3.4`, `@types/react-dom@19.3.0`.

Screens implemented with restrained industrial visual-inspection workstation styling (`src/styles/tokens.css`, `src/styles/app.css`), relative `/api/v1` client (`src/api/client.ts`), and loopback-only Vite dev proxy (`127.0.0.1:5173` → `http://127.0.0.1:8000`):
1. **Collections (`CollectionsPage.tsx`):** list with asset count & index status, empty/error states, create form.
2. **Collection overview (`CollectionPage.tsx`):** metadata, summary strip, CLI notice when index is missing/stale, paginated asset thumbnails.
3. **Upload (`UploadPage.tsx`):** multi-file picker sending sequentially via single-image `POST /api/v1/collections/{id}/assets`, client-side pre-checks aligned with V2 limits (`25 MiB`, JPEG/PNG/WebP, no GIF/SVG/archives), per-file results, exact-byte duplicate candidate notice; browser paths never sent.
4. **Retrieval search (`SearchPage.tsx`):** query selector, bounded `top_k_per_channel`/`top_k_final`, non-confidence banner, separated raw channel metrics (`exact_raw_sha256`, `canonical_pixel_sha256`, `pHash`, `dHash`, `DINOv2-small` cosine, optional `rrf_k60_v1` display rank), CLI rebuild notice on missing/stale index, snapshot handoff to Compare.
5. **Pairwise comparison & review (`ComparePage.tsx` + `OntologyForm.tsx`):** side-by-side viewport with sync or independent zoom (`50%`–`300%`) and fit-to-view, safe metadata only, retrieval snapshot vs manual context, all four `VR-ADR-018` dimensions defaulting to `unknown`, evidence codes + note, rationale, optional unverified local reviewer label, confirmation dialog (`Esc` dismissible) before submit, immutable `event_id` confirmation, and superseding correction workflow (zero edit-in-place or delete actions).
6. **Review history (`HistoryPage.tsx`):** collection current pairs & full immutable event log (paginated; distinguishes `CURRENT`, `SUPERSEDED`, and `HISTORICAL` when >200 current pairs exist) plus pair detail supersession timeline.
7. **Audit export (`ExportPage.tsx`):** displays format (`JSONL · review_audit_export_v1`) and counts before generation, included/excluded field lists, `X-Export-Content-Sha256`, download link, and bounded read-only preview.

---

## 5. Verification Results

- **Backend V2–V4 suite (`.runtime/visual-review-venv`):** `64 passed, 1 warning in 9.93s` (pre-existing non-blocking `StarletteDeprecationWarning`: `httpx` vs `httpx2` in `starlette.testclient`). Note: `test_review_pointer_rollback_on_failure` was updated to use `TestClient(app, raise_server_exceptions=False)` and verify HTTP 500 does not leak the internal exception message while rolling back both tables.
- **S1 regression suite (`.venv`):** `53 passed in 0.14s`.
- **Frontend typecheck (`npm run typecheck`, `tsc --noEmit`):** `0` errors.
- **Frontend tests (`npm test`, `vitest run`):** `5 passed (5)` in `1.99s` (covering collections list/create/empty/error, sequential upload + GIF rejection + duplicate flag, retrieval search + stale index CLI message + separated channels, full `VR-ADR-018` ontology validation + Escape-dismissible confirmation modal + creation + supersession, history + sanitized audit export).
- **Frontend build (`npm run build`, `vite build`):** succeeded in `465ms` (`dist/index.html` `0.48 kB`, `dist/assets/index-BChjP3qO.css` `12.89 kB`, `dist/assets/index-Cf_rQIAx.js` `330.15 kB`).
- **Single-origin FastAPI SPA smoke check:** verified `create_app(..., spa_dist_dir=Path("apps/visual_review_web/dist"))` serves `/`, `/collections/abc/search`, and built `.js`/`.css` assets while returning JSON `404` for `/api/v1/missing` and `/api/missing` (`SPA_SINGLE_ORIGIN_OK`).
- **External `DATA_ROOT` isolation:** verified `$HOME/Datasets/AdaptiveVision` still contains no `visual_review/` directory.
- **`.gitignore` check:** `apps/visual_review_web/node_modules/` and `apps/visual_review_web/dist/` are ignored; `package-lock.json` and `src/` are trackable.

---

## 6. Known Limitations & Remaining Open Items (for V5)

- No authentication or multi-user collaboration (`reviewer_label` is an unverified local tag; loopback-only `127.0.0.1`).
- No ESLint configuration added in V4 (typecheck + Vitest + Vite build enforced).
- `StarletteDeprecationWarning` (`httpx` vs `httpx2`) remains non-blocking and pinned until a coordinated dev-lock update.
- Demo/evaluation dataset decision remains open (synthetic fixtures vs. local-only VisA retrieval-stress index vs. eligible identity-labelled pair dataset).
- `V5` (evaluation harness, labelled-pair metrics, leakage controls, dependency/license/SBOM audit) has **not** started.

---

## 7. Explicit Exclusions Confirmed

No public/remote hosting, auth, cloud accounts, auto-merge, asset deletion, physical-identity probabilities, model training/fine-tuning, ANN/FAISS, DINOv2 weight or algorithm changes, VisA/TWIN ingestion, persistent demo collection, external telemetry, Python lockfile edits, PatchCore `S4–S14` resumption, `OD-01`–`OD-31` edits, `protocol-v0.9-pre-data` edits, visibility changes (`PUBLIC`), remote pushes, or release tags were performed.
