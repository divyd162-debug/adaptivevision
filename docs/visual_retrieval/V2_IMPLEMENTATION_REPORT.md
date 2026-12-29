# V2 Implementation Report — Backend Foundation & Secure Image Ingestion

**Version:** 1.0 (V2 complete on commit)
**Date:** 29 December 2026
**Status:** V2 complete (`101/101` tests passing across isolated environments: `53` S1 + `48` V2). **`V3` has NOT started.** No retrieval, embeddings, pHash/dHash, decoded-pixel hashing, frontend UI, review workflow, VisA/TWIN ingestion, push, tag, or visibility change occurred.

---

## 1. Baseline & Preflight Evidence

- **Repository:** `divyd162-debug/adaptivevision` (branch `main`, clean preflight, ahead `2` of `origin/main`)
- **`HEAD` (V1):** `72382e0b6f2b1e12e06e1f463c0f652dd7964e46`
- **`HEAD^` (V0):** `7a1a6466ff401c26e84080c0233a3cc1eb21a661`
- **`HEAD^^` & `origin/main` (P8.6):** `2d740014c29d78c5e10d23e25d2a1224cf5539d9` (unchanged)
- **Preserved S0 tag:** `protocol-v0.9-pre-data` (`f64e66184af18bc60179e95278fa84b3fdbee47e` → `bee219ee021d26dfe0fa1236ebe1795b91919a16`, local & remote unchanged)
- **Preflight manifest:** `49/49 OK` in root `SHA256SUMS.txt`

---

## 2. Environments, Lockfiles & S1 Regression Unblock

### 2.1 S1 environment (`.venv` — CPython `3.12.16`)
- Installed **only** the existing hash-pinned `requirements-dev.lock` via `.venv/bin/python -m pip install --require-hashes --no-deps -r requirements-dev.lock` (`build==1.6.1`, `click==8.5.1`, `iniconfig==2.3.1`, `pip-tools==7.7.0`, `pluggy==1.7.0`, `Pygments==2.21.1`, `pyproject-hooks==1.3.3`, `pytest==9.2.0`).
- Root `pyproject.toml`, `requirements.lock`, and `requirements-dev.lock` were **not modified**.
- `.venv/bin/python -m pip check`: **`No broken requirements found.`**
- S1 regression suite: **`53 passed`** (`0.14s` initial run; `0.13s` post-V2 re-check via explicit `tests/test_config.py tests/test_atomic_cache.py`).

### 2.2 Isolated V2 backend environment (`.runtime/visual-review-venv` — CPython `3.12.16`)
- Built from existing `.runtime/cpython-3.12.16/bin/python3.12` and installed strictly with `--require-hashes --no-deps`:
  - Existing bootstrap/build locks: `requirements-bootstrap.lock`, `requirements-build.lock`.
  - New runtime lockfile **`requirements-visual-review.lock`** (`255` SHA-256 hashes, `pip-compile --generate-hashes --no-emit-index-url --strip-extras`): `annotated-doc==0.0.7`, `annotated-types==0.9.0`, `anyio==4.16.0`, `click==8.5.1`, `fastapi==0.170.3`, `h11==0.16.0`, `idna==3.22`, `opentelemetry-api==1.46.2`, `pillow==12.3.0`, `pydantic==2.14.4`, `pydantic-core==2.50.5`, `python-multipart==0.0.37`, `starlette==1.11.2`, `typing-extensions==4.16.0`, `typing-inspection==0.4.5`, `uvicorn==0.58.0`.
  - New dev lockfile **`requirements-visual-review-dev.lock`** (`24` SHA-256 hashes, constrained via `-c requirements-visual-review.lock`): `certifi==2026.11.20`, `httpcore==1.0.9`, `httpx==0.29.0`, `iniconfig==2.3.1`, `pluggy==1.7.0`, `Pygments==2.21.1`, `pytest==9.2.0` (plus `packaging==26.4` from bootstrap/build).
- **Root-package isolation note:** An editable `--no-deps` install of `adaptivevision` triggered `pip check` errors for unused PatchCore research deps (`numpy`, `scikit-learn`, `scipy`, `threadpoolctl`). It was uninstalled so `.runtime/visual-review-venv` stays minimal and **`pip check` passes (`No broken requirements found.`)**. `tests/visual_review/conftest.py` adds `src/` to `sys.path`; CLI/server callers pass `PYTHONPATH=src`.
- **Zero leakage:** `.venv`, `.runtime/bdup-venv`, and `.runtime/twin-venv` contain zero FastAPI/Uvicorn/multipart/HTTPX packages. Zero SQLAlchemy, FAISS, PyTorch, torchvision, Transformers, Streamlit, or Gradio installed in `.runtime/visual-review-venv`.

---

## 3. Implemented Modules (`src/adaptivevision/visual_review/`)

S1 modules (`src/adaptivevision/config/schema.py`, `src/adaptivevision/provenance/hashing.py`, `src/adaptivevision/provenance/cache.py`) were **not modified**.

| Module | Responsibility |
|---|---|
| `__init__.py` | Package version (`0.2.0`) |
| `errors.py` | Domain exception hierarchy with stable codes, HTTP statuses, and sanitized public messages (no paths/tracebacks) |
| `config.py` | `VisualReviewAppConfig` (`visual_review_app_v1`, `extra="forbid"`, `strict=True`, `frozen=True`, zero hidden defaults), repo-root containment, symlink rejection (below `data_root` + targets), non-overlapping root validation, `V2_*` limit constants, reuses `parse_strict_json_bytes` |
| `migrations/0001_initial.sql` | Forward-only `STRICT` SQLite schema (`user_version = 1`): `collections`, `assets`, `import_events`, indexes, and `BEFORE UPDATE`/`BEFORE DELETE` append-only triggers on `import_events` |
| `database.py` | Stdlib `sqlite3` (`3.54.0`) connection factory (`foreign_keys=ON`, `journal_mode=WAL`, `synchronous=FULL`, `busy_timeout=5000`, `isolation_level=None`), `BEGIN IMMEDIATE` `write_transaction`, statement-aware transactional migration runner (`sqlite3.complete_statement` handles trigger blocks), `0700` dir / `0600` DB permissions |
| `validation/image_validation.py` | Sanitized display filename (`sanitize_original_filename`), signature blocklist (SVG, GIF, TIFF, ZIP/TAR/GZIP/BZIP2/XZ/RAR/7z, PDF), `LOAD_TRUNCATED_IMAGES = False`, `DecompressionBombWarning` as error, dimension/pixel limits before decode, `verify()` immediately after `open()` (required by Pillow `PngImageFile`), reopen for animated-frame rejection + safe EXIF tag `274` extraction + bounded `load()`, extension/format consistency check (client HTTP MIME ignored) |
| `storage/image_store.py` | `ImmutableImageStore`, `StagingWriter`, `VerifiedContentHandle`, `sha256_file_stream`, `validate_uuid_str`: copy-only immutable store (`<collection_id>/originals/<sha256[:2]>/<asset_id>.<ext>`), `0700`/`0600` modes, incremental 64 KiB streaming SHA-256 + byte-limit cutoff, `fsync` + `os.replace` after verifying any pre-existing destination, `O_NOFOLLOW` regular-file verification, cleanup of newly promoted object on DB failure, single-`fd` SHA-256 check before streaming content |
| `repositories/{collections,assets,events}.py` | Parameterized SQLite repositories; `events.py` reuses S1 `canonical_json_bytes`; `assets.py` computes per-collection exact-SHA-256 duplicate-candidate counts without merging |
| `services/{collection_service,ingestion_service}.py` | Collection CRUD (no delete), atomic collection + `collection_created` event, staging → validate → promote → `BEGIN IMMEDIATE` asset + `asset_imported` event with rollback/cleanup on failure, verified content retrieval |
| `api/{app,routes}.py` | Loopback-only FastAPI `/api/v1` app (no wildcard CORS, sanitized error handlers for `VisualReviewError`, `RequestValidationError`, and `Exception`), streaming multipart upload handler, zero local filesystem paths returned |

### Accepted V2 Import Limits (`VR-ADR-021`)
- Max file size: `25 MiB` (`26,214,400` B)
- Max width / height / total pixels: `10,000 px` / `10,000 px` / `25,000,000`
- Allowed formats: `JPEG` (`.jpg`/`.jpeg`), `PNG` (`.png`), `WEBP` (`.webp`, non-animated only)
- Concurrent ingestion workers: `1`
- Archive imports (ZIP/TAR/etc.): **not supported**

---

## 4. API Routes (`/api/v1`)

| Method | Path | Behavior |
|---|---|---|
| `GET` | `/api/v1/healthz` | Liveness, DB/config schema versions, loopback bind config (no paths) |
| `POST` | `/api/v1/collections` | Create collection + append-only `collection_created` event (`201`) |
| `GET` | `/api/v1/collections` | Paginated collection list (`limit` 1..200, `offset` >= 0) |
| `GET` | `/api/v1/collections/{collection_id}` | Fetch collection (`404` on invalid UUID or missing) |
| `POST` | `/api/v1/collections/{collection_id}/assets` | Stream single multipart image upload (MIME ignored), validate, store copy-only, record asset + event (`201`) |
| `GET` | `/api/v1/collections/{collection_id}/assets` | Paginated asset list including `exact_duplicate_candidate` / count |
| `GET` | `/api/v1/assets/{asset_id}` | Asset metadata only (no `object_relpath` or local paths) |
| `GET` | `/api/v1/assets/{asset_id}/content` | Pre-verified `O_NOFOLLOW` streaming response (`nosniff`, `no-store`, `ETag: "<sha256>"`) |

Error contract (`{"error": {"code": ..., "message": ...}}`): `404` (`COLLECTION_NOT_FOUND`, `ASSET_NOT_FOUND`), `413` (`IMPORT_LIMIT_EXCEEDED`), `415` (`UNSUPPORTED_MEDIA_TYPE`), `422` (`IMAGE_DECODE_FAILED`, `IMAGE_PIXEL_LIMIT_EXCEEDED`, `VALIDATION_ERROR`), `500` (`STORAGE_ERROR`, `ASSET_INTEGRITY_ERROR`, `DATABASE_ERROR`, `INTERNAL_ERROR`). No deletion routes exist in V2.

---

## 5. Verification & Bug Caught During Testing

- **Real bug fixed before completion:** Pillow's `PngImagePlugin.PngImageFile.verify()` raised `RuntimeError: verify must be called directly after open` because `img.getexif()` / animation properties were inspected before `img.verify()`. Fixed in `validation/image_validation.py` by verifying immediately after `open()` + format/dimension/pixel/extension checks, and checking animation flags + EXIF tag `274` + `load()` on the reopened handle.
- **Test fixture adjustment:** Solid 64×64 PNG compresses to `185` B (< `200` B); updated the two byte-limit tests to use `max_file_bytes=120` with explicit `assert len(data) > 120`.
- **Test results:**
  - S1 (`.venv`): `53 passed in 0.13s` (`tests/test_config.py`, `tests/test_atomic_cache.py`)
  - V2 (`.runtime/visual-review-venv`): **`48 passed, 1 warning in 0.43s`** (`tests/visual_review/`: `test_config.py`, `test_database.py`, `test_image_validation.py`, `test_storage_and_ingestion.py`, `test_api.py`). The single warning is `StarletteDeprecationWarning` noting `httpx` vs. `httpx2` in `starlette.testclient`.
- **Persistent state check:** confirmed **no** `$DATA_ROOT/visual_review/` directory or live DB was created; all tests ran strictly inside pytest `tmp_path`.

---

## 6. Remaining Blockers & V3 Prerequisites

1. **V3 entry (not started):** pHash/dHash & canonical decoded-pixel hashing contracts, local `DINOv2-small` isolated worker integration (`.runtime/bdup-venv`, verifying `models/facebook_dinov2-small/` checksums, never mixing `.runtime/twin-venv`), blocked NumPy exact Top-K retrieval, and immutable index-generation manifests.
2. **Pre-V4 owner item:** approve `VR-ADR-018` expanded relation ontology sync into `00_PRODUCT_SPECIFICATION.md` §5.
3. **Optional packaging follow-up:** decide in V3/V6 whether `visual_review` stays invoked with `PYTHONPATH=src` or splits into a standalone package/pyproject (avoids pulling PatchCore deps into `.runtime/visual-review-venv`).
4. **Test-client deprecation (low priority):** evaluate `httpx2` when updating `requirements-visual-review-dev.lock` later.
5. **Existing owner gates:** demo collection choice (synthetic vs. local-only VisA stress index), `OD-22` visibility (`PUBLIC`, unchanged), closeout/release tags, new downloads, TWIN rights review, remote deployment (`V7`), public announcement, and paused PatchCore `S4–S14`.

---

## 7. Explicit V2 Exclusions Confirmation

Not performed in V2: React/frontend UI, `pHash`/`dHash` retrieval, decoded-pixel hashing, DINOv2 weight loading, model inference, embeddings, Top-K/ANN/FAISS, pairwise review workflows, automatic merging/identity probabilities, VisA/TWIN ingestion or demo images, archive-import functionality, data/weight downloads, auth/remote hosting, persistent app server launch, PatchCore `S4–S14` changes, GitHub visibility changes, pushes, or release tags.
