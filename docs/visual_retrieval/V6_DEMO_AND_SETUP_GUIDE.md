# V6 Demo, Setup & Portfolio Guide — AdaptiveVision Visual Retrieval & Review

**Date:** 29 December 2026
**Track:** Separate application track (*AdaptiveVision Visual Retrieval & Review*) — **not** resumed PatchCore `S4`–`S14`
**Status:** Local-first MVP complete (`V0`–`V6`, local commits only, not pushed); **`V7` (remote hosting / public release) has NOT started**

---

## 1. Project Purpose & Problem Statement

**AdaptiveVision Visual Retrieval & Review** is a local-first, human-in-the-loop visual candidate retrieval and review system.

Industrial and product image collections frequently contain repeated views, re-encoded copies, lighting/crop variations, and visually similar distinct items sharing common templates. Pure perceptual hashes collapse on shared templates; global embeddings surface visually similar items without proving individual physical-unit identity. AdaptiveVision helps human reviewers discover candidate pairs across independent retrieval channels, inspect images side-by-side, and record immutable, auditable review assertions — **without ever automatically merging images or equating visual similarity with physical-unit identity**.

---

## 2. Architecture & Technology Choices

| Layer | Choice | Why |
|---|---|---|
| Backend API | FastAPI + Pydantic v2 (`.runtime/visual-review-venv`) | Strict typed contracts, loopback-only single-origin serving, isolated from PyTorch/PatchCore deps. |
| Persistence | Standard-library `sqlite3` (`0001`–`0003`, `user_version = 3`) | Zero ORM bloat on `8 GiB` RAM, `STRICT` tables, `PRAGMA foreign_keys=ON`, WAL mode, `BEGIN IMMEDIATE`, `BEFORE UPDATE`/`BEFORE DELETE` append-only triggers. |
| Image storage | Copy-only managed store (`0700`/`0600`) | Streaming SHA-256, fail-closed Pillow decode (`25 MiB`, `10,000×10,000`, `25M` px, JPEG/PNG/WebP non-animated only; zero archives), symlink/path-traversal guards. |
| Retrieval channels | Raw SHA-256, `canonical_rgb_v1`, S3-exact `dhash_64_s3_v1`/`phash_64_s3_v1`, offline `DINOv2-small` CLS (`384-D` FP32), display-only `rrf_k60_v1` | Preserves raw channel scores & ranks separately; FP64 row-wise accumulation gives bit-identical blocked Top-K across block sizes without `N×N` allocations. |
| Model worker | Isolated offline subprocess (`.runtime/bdup-venv`) | Keeps PyTorch/Transformers out of the API runtime; enforces `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `local_files_only=True`, pinned `model.safetensors` SHA-256. |
| Frontend UI | React 19 + TypeScript 7.1 (strict) + Vite 8 (`apps/visual_review_web/`) | Restrained industrial visual-inspection workstation CSS; zero heavy UI framework; single-origin FastAPI serving in production mode and loopback `/api/v1` proxy in dev. |
| Evaluation & Governance | `synthetic_retrieval_bench_v1_1`, CycloneDX 1.5 SBOM | Deterministic synthetic fixture benchmark, formal Target A/B/C dataset suitability matrix, `185`-component SBOM (`0` unknown licenses). |

---

## 3. Prerequisites & Supported Versions

- **Python:** `>=3.12,<3.13` (verified `CPython 3.12.16`).
- **Node.js / npm:** Node `22.13+` (`22.19.0` verified; `jsdom@29.1.1` pinned accordingly), npm `10.9+`.
- **Isolated Python environments (never merge them):**
  - `.venv`: original S1 PatchCore foundation (`requirements.lock`, `requirements-dev.lock`).
  - `.runtime/visual-review-venv`: FastAPI backend (`requirements-visual-review.lock`, `requirements-visual-review-dev.lock`, invoked with `PYTHONPATH=src`).
  - `.runtime/bdup-venv`: offline CPU `DINOv2-small` worker (`torch`, `transformers`, `safetensors`, `pillow`, `numpy`).
- **Local verified `DINOv2-small` checkpoint** (must already exist outside Git; **do not download unapproved weights**):
  - Repo/revision: `facebook/dinov2-small` @ `ed25f3a31f01632728cabb09d1542f84ab7b0056` (`Apache-2.0`).
  - Expected path: `$DATA_ROOT/models/facebook_dinov2-small` (where default `DATA_ROOT` is `$HOME/Datasets/AdaptiveVision`).
  - Expected SHA-256s:
    - `config.json`: `1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d`
    - `model.safetensors`: `ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1`
    - `preprocessor_config.json`: `14e780d86fa1861f8751f868d7f45425b5feb55c38ca26f152ca5097ab30f828`

---

## 4. Reproducible Fresh-Checkout Setup

```bash
# 1. Verify S1 environment (research foundation; isolated from app)
.venv/bin/python -m pip install --require-hashes --no-deps -r requirements-dev.lock
.venv/bin/python -m pip check

# 2. Verify/create isolated backend app environment (CPython 3.12)
.runtime/visual-review-venv/bin/python -m pip install --require-hashes --no-deps \
  -r requirements-visual-review.lock -r requirements-visual-review-dev.lock
.runtime/visual-review-venv/bin/python -m pip check

# 3. Install frontend dependencies from exact lockfile and build SPA
cd apps/visual_review_web
npm ci
npm run typecheck
npm test
npm run build
cd ../..

# 4. Verify local offline DINOv2-small checkpoint digests (read-only)
shasum -a 256 "$HOME/Datasets/AdaptiveVision/models/facebook_dinov2-small/"{config.json,model.safetensors,preprocessor_config.json}
```

**Environment variables:**
- `PYTHONPATH=src`: required when invoking `adaptivevision.visual_review.*` CLIs or `uvicorn` from `.runtime/visual-review-venv`.
- `PYTHONDONTWRITEBYTECODE=1`: keeps the repo clean of `__pycache__`.
- `DATA_ROOT`: optional pointer to your external data directory (`$HOME/Datasets/AdaptiveVision` by default; **must reside outside the Git repository**). Not modified by the ephemeral demo.
- Worker offline flags (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `HF_HUB_DISABLE_TELEMETRY=1`) are enforced automatically by `dinov2_client.py`.

---

## 5. Ephemeral Synthetic Demo Workflow

The demo uses **generated `256×256` RGB images only** (`synthetic_fixture_v1`, `seed=20261229`, 40 images including exact-byte duplicates, lossless WebP re-encodings, JPEG/crop/brightness/blur/rotate variants, shared-template distractors, and unrelated patterns). It runs inside an isolated `TemporaryDirectory` outside Git, never writes to `$DATA_ROOT/visual_review/`, and deletes the workspace safely on exit.

### A. Automated end-to-end self-test (no persistent server)

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 .runtime/visual-review-venv/bin/python \
  -m adaptivevision.visual_review.demo.cli \
  --self-test \
  --worker-python .runtime/bdup-venv/bin/python \
  --model-dir "$HOME/Datasets/AdaptiveVision/models/facebook_dinov2-small" \
  --spa-dist-dir apps/visual_review_web/dist
```

This executes the real ingestion API, copy-only storage, SQLite migrations (`0001`–`0003`), offline DINOv2-small index build, multi-channel search, `VR-ADR-018` validation & review submission, supersession, authoritative `is_current` history verification, sanitized JSONL export SHA-256 verification, startup diagnostics (verifying zero leaked paths), and SPA/API 404 checks.

### B. Interactive local loopback demo (`http://127.0.0.1:8000`)

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 .runtime/visual-review-venv/bin/python \
  -m adaptivevision.visual_review.demo.cli \
  --serve \
  --port 8000 \
  --worker-python .runtime/bdup-venv/bin/python \
  --model-dir "$HOME/Datasets/AdaptiveVision/models/facebook_dinov2-small" \
  --spa-dist-dir apps/visual_review_web/dist
```

Stop with `Ctrl-C`; the ephemeral temporary workspace is deleted automatically. (Frontend dev-only mode with Vite proxy: run `npm run dev` in `apps/visual_review_web/` against a loopback backend on `127.0.0.1:8000`.)

### C. Manual index build CLI (for any configured persistent collection)

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 .runtime/visual-review-venv/bin/python \
  -m adaptivevision.visual_review.indexing.cli \
  --config <APP_CONFIG_JSON> \
  --collection-id <COLLECTION_UUID> \
  --worker-python .runtime/bdup-venv/bin/python \
  --model-dir "$HOME/Datasets/AdaptiveVision/models/facebook_dinov2-small"
```

*(Note: persistent demo collections are intentionally NOT enabled in V6; recorded as an optional future convenience.)*

---

## 6. Human Review Semantics (`VR-ADR-018`) & API Overview

- **Four explicit dimensions:** `assessment_quality` (`sufficient` | `insufficient_image_quality`), `physical_unit_relationship` (`same` | `different` | `unknown`), `product_model_relationship` (`same` | `different` | `unknown`), `visual_relationship` (`similar` | `not_similar` | `unknown`).
- **Safety rules:** defaults to `unknown`; `insufficient_image_quality` forces all three relations to `unknown`; `physical_unit_relationship = same` requires `sufficient`, rationale, and ≥1 supporting evidence code (excluding `insufficient_reference_evidence`), and cannot coexist with `product_model_relationship = different`.
- **Synthetic metadata firewall:** `source_group_id` means *"derived from the same generated digital source image"* only and is never shown as physical-unit identity or used to auto-fill review forms.
- **API routes (`/api/v1`, loopback-only, zero wildcard CORS):**
  - Diagnostics & health: `GET /healthz`, `GET /diagnostics`
  - Collections & ingestion: `POST/GET /collections`, `GET /collections/{id}`, `POST/GET /collections/{id}/assets`, `GET /assets/{id}`, `GET /assets/{id}/content`
  - Retrieval: `GET /collections/{id}/index`, `POST /collections/{id}/search`, `GET /assets/{id}/retrieval-candidates`
  - Reviews & audit export: `POST /reviews`, `GET /reviews/pairs/{pair_key}`, `GET /collections/{id}/reviews/lookup`, `GET /collections/{id}/reviews`, `GET /collections/{id}/review-events`, `GET /collections/{id}/reviews/export`

---

## 7. Exact Test & Benchmark Commands

```bash
# S1 foundation regression
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -q tests/test_config.py tests/test_atomic_cache.py

# V2-V6 application regression suite
PYTHONDONTWRITEBYTECODE=1 .runtime/visual-review-venv/bin/python -m pytest -p no:cacheprovider -q tests/visual_review

# Frontend typecheck, unit/integration tests, and production build
cd apps/visual_review_web && npm run typecheck && npm test && npm run build && cd ../..

# Deterministic offline synthetic retrieval benchmark (synthetic_retrieval_bench_v1_1)
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 .runtime/visual-review-venv/bin/python \
  -m adaptivevision.visual_review.evaluation.benchmark \
  --worker-python .runtime/bdup-venv/bin/python \
  --model-dir "$HOME/Datasets/AdaptiveVision/models/facebook_dinov2-small"
```

---

## 8. Data Isolation, Security Posture & Known Limitations

- **Loopback only (`127.0.0.1`), single-user MVP:** no authentication, no remote exposure, no wildcard CORS, no telemetry, no external API calls.
- **Zero local path/secret leaks:** API errors, `/api/v1/diagnostics`, and `review_audit_export_v1` JSONL exports never emit local filesystem paths, raw image bytes, embeddings, EXIF/GPS, usernames, hostnames, env vars, or `idempotency_key`.
- **Dataset suitability:** see [`V5_DATASET_SUITABILITY_AND_LEAKAGE.md`](V5_DATASET_SUITABILITY_AND_LEAKAGE.md). Physical-unit identity evaluation (**Target C**) is unsupported by every currently held dataset (`VisA` unadjudicated `0/1,602`; `TWIN` lacks released ASIN/reviewer/serial IDs per `OD-31`; `MVTec AD` excluded per `OD-20`).
- **Known limitations:** Python dependency vulnerability scanning **not performed** (no `pip-audit`/`osv-scanner` installed locally); `npm audit` reported `0` vulnerabilities on `2026-12-29`; pre-existing `StarletteDeprecationWarning` (`httpx` vs `httpx2`); no ESLint config; `V7` remote deployment requires a separate security/auth/rights gate.

---

## 9. Portfolio-Facing Overview (Draft — Do Not Publish Automatically)

> **AdaptiveVision Visual Retrieval & Review** — *A human-in-the-loop visual retrieval and review system.*
>
> Designed and built a local-first full-stack inspection platform (FastAPI, strict `sqlite3` migrations with append-only triggers, isolated offline CPU `DINOv2-small` worker, React 19 / TypeScript / Vite) that surfaces candidate image pairs across exact byte SHA-256, canonical decoded-pixel hashing, `pHash`/`dHash`, and 384-D DINOv2-small embeddings without equating visual similarity with physical-unit identity. Features include immutable copy-only image storage (`25 MiB` fail-closed decode limits), deterministic bit-identical blocked Top-K search, display-only `RRF` ordering, a four-dimension `VR-ADR-018` review ontology with transactional supersession and idempotency, targeted canonical pair lookup, authoritative pagination-safe history status, deterministic sanitized JSONL audit exports, a repeatable 40-image synthetic retrieval benchmark (`synthetic_retrieval_bench_v1_1`), and a 185-component CycloneDX 1.5 SBOM. Validated with automated backend (`73` tests), frontend (`9` Vitest/RTL suites), S1 foundation (`53` tests), and end-to-end ephemeral 40-image demo (`--self-test` passed) coverage — strictly separated from the paused PatchCore research track.
