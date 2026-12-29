# V1 Baseline, Reuse & Environment Audit — Visual Retrieval & Review

**Version:** 1.0 (V1 audit & architecture baseline)
**Date:** 29 December 2026 (`2026-12-29T16:18:08Z`)
**Status:** Audit and architecture decisions complete (documentation-only). **V2 has NOT started.** No application code, dependency install, environment mutation, download, inference, image decode, descriptor load, database creation, push, tag, or visibility change occurred in V1.

---

## 1. Git, Tag & Manifest Preflight Evidence

| Check | Expected | Measured / Verified | Status |
|---|---|---|---|
| Repository path | Owner-specified local `AdaptiveVision` checkout | `<REPO_ROOT>` (redacted; verified exact match to specified local path) | MATCH |
| Remote `origin` | `divyd162-debug/adaptivevision` | `https://github.com/divyd162-debug/adaptivevision.git` | MATCH |
| Branch / tracking | `main` (ahead 1 of `origin/main`) | `## main...origin/main [ahead 1]` (`0	1`) | MATCH |
| Working tree | Clean | Clean (only expected `.gitignore`d entries: `.runtime/`, `.venv/`, `.venv.backup-cp3124-20261228/`, `.pytest_cache/`, `build/`, `egg-info`, `__pycache__`, `.DS_Store`) | MATCH |
| `HEAD` (V0 commit) | `7a1a6466ff401c26e84080c0233a3cc1eb21a661` | `7a1a6466ff401c26e84080c0233a3cc1eb21a661` | MATCH |
| `HEAD^` & `origin/main` (P8.6) | `2d740014c29d78c5e10d23e25d2a1224cf5539d9` | `2d740014c29d78c5e10d23e25d2a1224cf5539d9` (confirmed via `git fetch origin --tags` & `git ls-remote origin`) | MATCH |
| Tag `protocol-v0.9-pre-data` | Object `f64e66184af18bc60179e95278fa84b3fdbee47e`, peeled `bee219ee021d26dfe0fa1236ebe1795b91919a16` | Annotated `tag`; local and remote object + peeled target match exactly | MATCH |
| Root `SHA256SUMS.txt` | All tracked files except itself | `48/48 OK` (`49` tracked files total) | MATCH |

---

## 2. P8.6 Handoff & V0 Specification Reconciliation

`DATA_ROOT` was unset in the fresh shell environment and resolved read-only to `$HOME/Datasets/AdaptiveVision` (verified: directory exists, is **not** a symlink, and resolves outside the Git repository).

Reconciled against `phase8_analysis/P8_6_closeout/` (`implementation_readiness_and_handoff.md`, `research_closeout_report.md`, `governance_reconciliation_report.md`, `repository_hygiene_report.md`, `final_checksum_verification.json`) and V0 (`docs/visual_retrieval/00`–`06`):

- **Option B research (`P8.2`–`P8.6`, `OD-30`/`OD-31`):** closed and immutable (`P8.4` and `P8.5.1`: `PASS WITH CAVEATS`). Original PatchCore `S4–S14` remains **PAUSED**.
- **VisA physical-instance identity evaluation:** **NOT completed**. No validated automatic physical-instance identity-deduplication system exists.
- **Construct separation:**
  - **VisA** (`CC BY 4.0`, `10,821` images) is an engineering/scale/retrieval-stress fixture only — **not** physical-unit identity ground truth. The `1,602`-pair `v3` packet (`0/1,602` reviewed) is an enriched candidate sample, not a labelled identity benchmark.
  - **TWIN** (`SRC-29`, CVPR 2026 Highlight pp. 17303–17315, `arXiv:2512.23592v2`) has four distinct evidence layers: (1) author-defined *"same physical object instance"* construct, (2) operational de-duplicated Amazon product listings, customer-review images, CLIP real hard negatives, and DreamBooth synthetic negatives, (3) binary GRPO `yes/no` supervision, and (4) released Parquet rows with zero ASIN/listing/reviewer/serial identifiers (`1,836` vs. `1,212` gap `624` unmapped). It is neither *"SKU-only"* nor independently verified serial-level physical-unit ground truth. Its three license surfaces differ (HF dataset `MIT` metadata without standalone `LICENSE`; GitHub code `license: None`; checkpoints `CC-BY-NC-4.0` noted separately). **Do not bundle or redistribute TWIN data.**
- **Retrieval signals vs. identity claims:** S3 `pHash`/`dHash` collapse heavily on rigid/repetitive templates (`candle`: `dHash == 0` on `499,758/604,450`, `dHash <= 10` on `604,450/604,450`, `pHash == 0` on `11`; `pcb3`: `pHash <= 10` on `490,417/611,065`; `pcb4`: `pHash <= 10` on `524,033/609,960`). `DINOv2-small` global `384-D` CLS discards dense spatial correspondence (hairline defects, solder bridges, alignment). Neither produces identity probabilities or merge verdicts.
- **Repository visibility (`OD-22`):** observed `PUBLIC` (`isPrivate: false`); unchanged. Public release/announcement remains separately gated.
- **Discrepancy resolved in V1:** V0's `00_PRODUCT_SPECIFICATION.md` §5 enum did not separately encode `same_product_model_different_physical_unit`, `different_physical_unit`, or `visually_similar_only`. V1 proposes expanded ontology `review_ontology_v1_1` (`VR-ADR-018`) in `02_DATA_MODEL_AND_API_CONTRACTS.md` (with `00_PRODUCT_SPECIFICATION.md` §5 sync pending owner approval prior to V4). V0's 9 trailing-whitespace Markdown header warnings are fixed in V1.

---

## 3. Existing S1 Foundation Audit & Reuse Matrix

**No S1 source or test module was modified in V1.**

| Module / File | Current Contract & Findings | Reuse Verdict | Required Adaptation / Blockers |
|---|---|---|---|
| `src/adaptivevision/config/schema.py` (`RuntimeConfig`, `ConfigValidationError`, `load_runtime_config`) | Strict immutable Pydantic v2 model (`extra="forbid"`, `strict=True`, `frozen=True`), `parse_strict_json_bytes`, blank/NUL/edge-whitespace rejection. Locked strictly to S1 PatchCore runtime fields (`config_schema_version="runtime_v1"`, `protocol_tag`, `cache_root`, `temp_root`, `device: "cpu"\|"mps"`, `num_threads`, `log_level`, `require_no_faiss`). No fields for `data_root`, DB, image store, loopback bind, upload/pixel limits, or retrieval profiles; no absolute/non-symlink/outside-repo path validator. `tests/test_config.py` enforces zero scientific thresholds on `RuntimeConfig`. | **Pattern reusable; do NOT repurpose `RuntimeConfig`** | Define a separate app-track config schema (`VisualReviewAppConfig`, `visual_review_app_v1`) in the application package (V2) reusing `ConfigDict(extra="forbid", strict=True, frozen=True)` and `parse_strict_json_bytes`, adding explicit fail-closed path containment (`DATA_ROOT` absolute, non-symlink, outside repo). |
| `src/adaptivevision/provenance/hashing.py` (`normalize_json_value`, `canonical_json_bytes`, `parse_strict_json_bytes`, `sha256_bytes`, `derive_cache_key`) | Canonical UTF-8 JSON (`sort_keys=True`, `separators=(",",":")`, `ensure_ascii=True`, `allow_nan=False`), rejects `NaN`/`±Inf`, non-string keys, unsupported types, normalizes `-0.0 → 0.0`, avoids salted `hash()`. `bool` handled before `int`; `tuple` normalizes as `list`. **Caveats:** `sha256_bytes` operates **in-memory only** (`bytes`, not streaming); no explicit recursion-depth cap beyond Python's default; arbitrary-precision Python `int` can exceed JS IEEE-754 safe integer range (`2^53−1`) if large ints are serialized to UI/JSON. | **Reusable as-is** (for JSON/metadata digests & cache keys) | Add thin app-side wrappers in V2 (without altering `hashing.py`): (1) chunked streaming `sha256_file(path, chunk_size)` for images/archives/embeddings; (2) `canonical_pair_key(a, b)` rejecting `a == b` and sorting lexically; (3) keep DB/API IDs strings (UUID) rather than >`2^53−1` JSON integers. |
| `src/adaptivevision/provenance/cache.py` (`AtomicCache`, `CACHE_FORMAT_VERSION="atomic_cache_gen_v2"`) | Generation-based immutable payload (`<cache_key>.<payload_sha256>.bin`) + stable sidecar commit point (`<cache_key>.meta.json`) written LAST via `mkstemp` (`0600`) + `flush` + `os.fsync` + `os.replace` + best-effort dir `fsync`. `lstat` + `O_NOFOLLOW` + `fstat` reject symlinks and non-regular files; strict filename/traversal regex; verifies format/schema/key/provenance/size/SHA-256 on read; zero `pickle`. Preserves old valid generation on write/replace failure. **Caveats:** (1) in-memory `bytes` only (poor fit for multi-GB originals/arrays on 8 GiB RAM); (2) no cross-process advisory writer lock (concurrent writers to one `cache_key` could race on cleanup/repair); (3) no garbage collection for old immutable generations; (4) `_fsync_dir_best_effort` ignores dir-fsync `OSError`; (5) does not validate that `cache_dir` itself is non-symlink and outside the Git repo; (6) fixed `.bin` payload suffix. | **Reusable after adapter** (small/medium provenance-keyed blobs only) | Wrap `cache_dir` validation (non-symlink, outside repo, mode `0700`) and serialize writes under single-writer control. Do **not** use `AtomicCache` as the SQLite DB store or raw originals store; use streaming atomic two-phase file writes for originals/embeddings and SQLite for metadata. |
| `src/adaptivevision/provenance/env_baseline.json` | Historical S1 Mac measurement snapshot (`2026-12-28T16:38:52Z`). | **Historical baseline only** | Do not overwrite; V1 records fresh measurements in §6 below. |
| `tests/test_config.py`, `tests/test_atomic_cache.py` | Strong contract/failure-injection test coverage (`124` & `539` lines). | **Reusable regression suite** | **Blocked on execution:** `pytest` is currently absent from `.venv` (see §4). Install dev lock before V2 reuse. |

---

## 4. Environment, Lockfiles & Test Status (No Changes Made)

- **Main project `.venv`:** `.venv/bin/python` → `.runtime/cpython-3.12.16/bin/python3.12` (**CPython `3.12.16` arm64**, `OpenSSL 3.6.5`, stdlib **`sqlite3 3.54.0`**, `pip 26.3.1`). `pip check`: **`No broken requirements found.`**
- **Installed packages in `.venv` vs. `requirements.lock`:** matches all 13 locked runtime pins (`annotated-types==0.9.0`, `cloudpickle==3.1.3`, `joblib==1.6.0`, `narwhals==2.31.0`, `numpy==2.5.5`, `pillow==12.3.0`, `pydantic==2.14.4`, `pydantic_core==2.50.5`, `scikit-learn==1.10.0`, `scipy==1.18.1`, `threadpoolctl==3.8.0`, `typing_extensions==4.16.0`, `typing-inspection==0.4.5`) plus bootstrap/build (`packaging==26.4`, `pip==26.3.1`, `setuptools==84.2.1`, `wheel==0.48.0`) and `adaptivevision==0.1.0`. Zero `fastapi`, `uvicorn`, `sqlalchemy`, `torch`, or `faiss`.
- **Dev lock (`requirements-dev.lock`):** specifies `pytest==9.2.0`, `pip-tools==7.7.0`, `build==1.6.1`, etc., **but is NOT installed in `.venv`** (`.pytest_cache/` and `tests/__pycache__/*pytest-9.2.0*` remain from S1 on 28 Dec 2026). `pytest` is also absent from `.venv.backup-cp3124-20261228`, `.runtime/bdup-venv`, `.runtime/twin-venv`, and host `PATH`.
- **S1 test execution result (no install performed):**
  - Command: `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -v`
  - Result: **FAILED TO START (`exit 1`: `No module named pytest`).** **S1 tests were NOT executed in V1.** Recorded as an explicit V2 entry blocker (`requirements-dev.lock` or isolated dev env install required under separate V2 authorization before claiming S1 runtime pass).
- **Existing isolated runtimes (read-only metadata check; zero `torch` import):**
  - `.runtime/bdup-venv`: Python `3.12.16`, `pip check` clean; contains `torch==2.16.0`, `transformers==5.27.1`, `safetensors==0.8.0`, `numpy==2.5.5`, `pillow==12.3.0`, `pydantic==2.14.4`, zero `faiss`. Matches `process_bdup_manifest.json` (`device_locked: "mps"` recorded at S3; MPS not re-probed in V1 to avoid importing `torch`).
  - `.runtime/twin-venv`: Python `3.12.16`, `pip check` clean; **`numpy==2.6.0`**, **`pillow==13.0.0`**, `pyarrow==25.0.1`, `matplotlib==3.11.2`. Note version drift vs. `.venv` and `bdup-venv` (`numpy==2.5.5`, `pillow==12.3.0`) — **never mix `twin-venv` with the application/worker runtimes.**
- **Pre-existing host tooling (read-only check):** `node v22.19.0`, `npm 10.9.3` at `/usr/local/bin/`; host Pythons `3.12.4` and `3.9.6` (left untouched).

---

## 5. Existing DINOv2-small & S3 Artifact Verification (Metadata/Checksums Only)

**Zero weights loaded, zero images decoded, zero `.npy` arrays loaded, zero hashes regenerated.**

### 5.1 Local DINOv2-small (`$DATA_ROOT/models/facebook_dinov2-small/`)

Recorded in `visa/audit/process_bdup_manifest.json` (`repo_id: facebook/dinov2-small`, pinned revision `ed25f3a31f01632728cabb09d1542f84ab7b0056`, license `Apache-2.0`):

| File | Size (B) | Verified SHA-256 | Matches Manifest / Expected |
|---|---:|---|---|
| `config.json` | `547` | `1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d` | **YES** (`Dinov2Model`, ViT-S/14, `hidden_size=384`, 12 layers, 6 heads, `image_size=518`, `float32`) |
| `model.safetensors` | `88,249,960` | `ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1` | **YES** (exact match to expected SHA-256 & HF LFS record) |
| `preprocessor_config.json` | `436` | `14e780d86fa1861f8751f868d7f45425b5feb55c38ca26f152ca5097ab30f828` | **YES** (`BitImageProcessor`, `shortest_edge=256`, center crop `224×224`, `resample=3`, RGB, ImageNet mean/std) |

**Observation:** No standalone `model_manifest.json` or `SHA256SUMS.txt` exists inside `models/facebook_dinov2-small/`; integrity currently relies on `process_bdup_manifest.json`. Model directory carries `0755` / files `0644`. Revision metadata (`ed25f3a3...`) is recorded in `process_bdup_manifest.json`, not inside `config.json` itself.

### 5.2 S3 VisA Artifacts (`$DATA_ROOT/visa/`)

| Relative Path | Mode | Symlink | Size (B) | Verified SHA-256 | Manifest Match | App Eligibility |
|---|---|---|---:|---|---|---|
| `visa/source/VisA_20220922.tar` | `600` | no | `1,929,840,640` | `2eb8690c803ab37de0324772964100169ec8ba1fa3f7e94291c9ca673f40f362` | **YES** (`source_manifest.json`; secondary Anomalib ref, no official publisher SHA-256) | Read-only archive backup; do not mutate |
| `visa/extracted/VisA/LICENSE-DATASET` | `644` | no | `18,656` | `9e5f1b3c610b9c2da5c313bf81d577a7d1acec686bdb0384edefa6df0f90cd94` | **YES** (CC BY 4.0 full text) | Attribution record |
| `visa/audit/process_a_inventory.jsonl` | `600` | no | `12,847,421` | `286e6ae63f06f82cd342153ebebc559e6585122f06e0f0b333d0ad9921191af4` | **YES** (`10,821` rows) | Engineering/scale fixture metadata only |
| `visa/audit/process_a_summary.json` | `600` | no | `25,798` | `684a1af8ccf243a700f5f4508c0860f2ca03a37fd39db4a6dedb828bf263efb1` | **YES** (all `10,821` RGB, EXIF `None`, ICC `False`, `1274×1176`–`1562×960`, `0` exact/RGB dups; `1,200` masks mode `L` `0..8`) | Reference fixture summary only |
| `visa/audit/process_a_perceptual_hashes.jsonl` | `600` | no | `3,468,083` | `14945d10de17390212a03b27fc3cc8d0c438b0ef5cc669a5d6e5577934013afe` | **YES** (`10,821` rows) | Retrieval stress fixture (candidate only; NOT merge verdicts) |
| `visa/audit/process_a_perceptual_summary.json` | `600` | no | `10,056` | `2d36a777724420bcddd6205b7f4d247f2c74bf1254aed02fbcee654fcc82575a` | Local digest recorded (no self-ref in manifest) | Template-collapse evidence (`500,000`-row truncated candidate JSONL noted below) |
| `visa/audit/process_a_perceptual_candidates.jsonl` | `600` | no | `247,993,537` | `b77c6f8324777f03306ac0a37324a44e73c22aeb0b96fa8cb7f6d5c562ea8f2a` | **YES** (`candidates_truncated: true`, `500,000 / 2,997,551`) | **Do NOT reuse as complete candidate list** (truncated) |
| `visa/audit/bdup_descriptor_index.jsonl` | `600` | no | `3,479,818` | `152329d3985ee82a2a25dfaab0b34b864f4808b8c2cdd085e29c92058c696da9` | **YES** (`10,821` rows) | Scale/stress fixture index (separate from app index generation) |
| `visa/audit/bdup_descriptors.npy` | `600` | no | `16,621,184` | `a4b3aef450a7a663e334a605af3a7557d0beca091b2971a104c7311115ced63d` | **YES** (`10,821×384×4 + 128 B` header = exact size; marked `disposable_after_s4` in S3 manifest) | Retrieval stress fixture only; **not** identity GT |
| `visa/audit/process_bdup_manifest.json` | `600` | no | `5,485` | `f3e0bfaa26fa7d2a665782d3190c306200c8a80d067baaadfffa2264f27a1021` | Local digest recorded | Provenance record |

**Non-eligibility:** Neither VisA nor its `1,602`-pair `v3` packet (`0/1,602` reviewed) nor `TWIN` provides independently verified VisA physical-unit identity ground truth. **Do not modify** any S3 manifest or `adjudication_v3_identity_residual/`.

---

## 6. Fresh Machine & Storage Measurements

Measured read-only at **`2026-12-29T16:18:08Z`** (`2026-12-29T21:48:08+0530`):

| Metric | S1 Snapshot (`2026-12-28T16:38:52Z`) | V1 Fresh Measurement (`2026-12-29T16:18:08Z`) | Notes |
|---|---|---|---|
| OS / build / kernel | macOS `26.6.2` (`25G83`) | macOS `26.6.2` (`25G83`), Darwin `25.6.0` | Unchanged |
| Architecture / model / cores | `arm64` (owner-reported M2 Air) | `arm64`, `Mac14,2`, `8` CPUs | Unchanged |
| Physical RAM | `8,589,934,592` B (`8.0 GiB` / `8.59 GB`) | `8,589,934,592` B (`8.0 GiB` / `8.59 GB`) | Tight budget — enforces isolated worker & chunked search |
| Swap usage | `6,144 MiB` total / `5,466.88 MiB` used | `4,096.00 MiB` total / `3,625.62 MiB` used / `470.38 MiB` free (encrypted) | High baseline swap pressure |
| `memory_pressure` free % | `38%` | `41%` (`pages_used_by_compressor=206,666`, `page_size=16,384` B) | Point-in-time desktop reading |
| Disk free (`/dev/disk3s1`, `/System/Volumes/Data` — hosts both repo & `$DATA_ROOT`) | `87.702 GB` decimal (`81.679 GiB`), `60%` used | **`81.071 GB` decimal (`75.503 GiB`; `79,170,876` 1K-blocks), `63%` used** (`245.1 GB` total, `135.3 GB` used) | **`25.0 GB` decimal hard stop passed** (`+56.07 GB` headroom) |
| External `$DATA_ROOT` sizes | — | `visa/`: `5.5G`, `twin/`: `6.6G`, `phase8_analysis/`: `125M`, `models/`: `84M` | `~12.3G` total |
| Repo `.runtime/` sizes | — | `bdup-venv`: `958M`, `twin-venv`: `255M`, `src`: `247M`, `cpython-3.12.16`: `138M` | `~1.6G` total |
| Node / npm | not recorded | `node v22.19.0`, `npm 10.9.3` | Available locally without global installs |

---

## 7. Resolved V1 Architecture Decisions & Trade-Offs

Detailed decision entries are tracked in `06_DECISIONS_AND_OPEN_ITEMS.md` (`VR-ADR-001`–`VR-ADR-020`).

| Area | Selected V1 Baseline | Alternatives Considered | Rationale & Trade-Offs | Acceptance Check Needed Later |
|---|---|---|---|---|
| **A. Application architecture** | Local-first modular monolith: FastAPI backend + React/TypeScript frontend + SQLite + isolated CLI embedding worker (no paid services, no cloud/broker). | Microservices / Celery / Redis / Postgres | Matches 8 GiB RAM, single-user MVP, and zero-external-service requirement. Trade-off: background long jobs must be explicit CLI runs (not ephemeral `BackgroundTasks`). | V2/V4 end-to-end local startup & memory check |
| **B. Database & persistence** | **Stdlib `sqlite3` (`3.54.0`)** behind a typed repository layer; DB at `$DATA_ROOT/visual_review/database/visual_review.sqlite3` (outside Git, mode `0600`). | SQLAlchemy 2.x ORM / PostgreSQL | Zero new dependency, native `STRICT` tables, `PRAGMA foreign_keys=ON`, `journal_mode=WAL`, `synchronous=FULL`, `busy_timeout=5000`, `BEGIN IMMEDIATE` write serialization, forward-only `PRAGMA user_version` SQL migrations, backup via SQLite Online Backup API / `VACUUM INTO`. Trade-off: hand-written parameterized SQL (easy to audit and test at ~10 tables). | V2 transaction rollback, FK enforcement, WAL recovery & backup-restore tests |
| **C. Immutable image storage** | **Managed copy-only store** outside Git under `$DATA_ROOT/visual_review/collections/<collection_id>/originals/<aa>/<asset_id>.<ext>` (mode `0700` dirs / `0600` files) with streaming raw-byte SHA-256 + separate `asset_id` UUID (hybrid content-hash index + opaque asset storage). Never mutate source files; safe generated filenames; duplicate bytes retain separate `ImageAsset` rows referencing shared SHA-256 (or opt-in content-addressed blob dedup only within same collection, never silently merging provenance). | Symlink/in-place reference to user folders; pure SHA-256-only primary ID | Protects against moved/deleted/mutated user files and symlink escapes; preserves per-import relative path/collection provenance even for byte-identical files. Trade-off: disk copy cost (mitigated by `81.07 GB` free disk & hard-stop check). Missing/corrupt store file fails closed with `ASSET_INTEGRITY_ERROR`; deletion is explicit archival/tombstone (never side-effect of review). | V2 traversal, symlink, duplicate-byte, missing-blob, and atomic 2-phase write tests |
| **D. API & UI serving** | Versioned FastAPI `/api/v1` with strict Pydantic v2 (`extra="forbid"`), bounded request/upload limits, stable error envelope. **Production/local:** single-origin (`127.0.0.1`), FastAPI serves built static SPA bundle. **Dev:** Vite dev server proxies `/api/v1` to loopback FastAPI (zero wildcard CORS). | Dual-origin production CORS; Electron wrapper | Eliminates production CORS/CSRF surface, keeps one loopback port, reuses pre-installed Node `v22.19.0`. Trade-off: dev requires two terminals (or one helper script in V6). | V4 proxy/static-asset/error-contract & upload-limit tests |
| **E. Retrieval architecture** | 4 independent MVP channels: (1) exact raw-byte SHA-256, (2) deterministic canonical decoded-pixel SHA-256, (3) `pHash`/`dHash` (candidate generation only; zero auto-merge), (4) `DINOv2-small` 384-D FP32 L2-normalized CLS exact blocked-NumPy cosine Top-K. Optional local feature matcher deferred to separate evaluation gate. Candidate union deduplicates unordered `pair_key`, preserves every channel's rank & raw score/distance, optional deterministic **display ordering** via versioned RRF (never altering raw scores or emitting identity probability/calibrated confidence). **No FAISS / ANN in MVP.** | FAISS / HNSW / Qdrant / learned fusion verifier | `10,821 × 384 × 4 B ≈ 16.6 MB` — exact blocked dot-product (`1,024`-row blocks ≈ `<1.6 MB` score buffer) fits comfortably in 8 GiB RAM with exact reproducibility and zero index drift. | V3 parity vs. naive reference (`<= 1e-6` FP32 tol), deterministic tie-break, latency & RSS measurement |
| **F. Review semantics** | Expanded explicit ontology (`VR-ADR-018` proposal): distinguishes `exact_file_duplicate`, `decoded_pixel_duplicate`, `same_capture_or_derived`, `same_physical_unit` (evidence+rationale gated), `different_physical_unit`, `same_product_model_different_physical_unit`, `same_product_model` (unit status unresolved), `visually_similar_only`, `uncertain`, `insufficient_image_quality`. Append-only attributed `ReviewEvent` rows with supersession links (no updates/deletes; no transitive clustering). | Binary same/different; V0 8-value enum overloading `different` | Eliminates ambiguity between "same product model, different unit" vs "visually similar only" vs "different physical unit", matching V1 §6F. | V4 validation, supersession, and DB immutability tests |
| **G. Local security** | Loopback-only (`127.0.0.1`), MIME/signature allow-list (JPEG/PNG/WebP), configurable byte/dimension/pixel limits, safe Pillow decode (no bombs/SVG/HTML/pickle), path/zip-slip/symlink containment, `0700` dirs / `0600` DB & files, append-only audit log, no wildcard CORS, no secrets/home paths/usernames in logs or exports, explicit atomic backup/delete safeguards. **No auth or remote exposure in MVP.** | Early OAuth / multi-user RBAC / public bind | Proportional to single-user loopback MVP while enforcing defense-in-depth for hostile images. Remote deployment remains gated at V7. | V5 adversarial fixture, path-escape, permission, and log/export redaction tests |

---

## 8. `.gitignore` Hardening & Whitespace Hygiene

- **`.gitignore`:** strictly hardened without relaxing any existing rule:
  - Added SQLite DB/WAL/SHM/journal globs (`*.sqlite`, `*.sqlite3`, `*.db`, `*-wal`, `*-shm`, `*-journal`).
  - Added scoped local app-storage/output/cache dirs (`/uploads/`, `/exports/`, `/object_store/`, `/image_store/`, `/local_store/`, `/storage/`, `/runs/`, `/caches/`, `/cache/`, `/temp/`, `/.cache/`).
  - Added frontend dev/build ignores (`node_modules/`, `apps/*/dist/`).
  - Added `*.pdf` and image extensions (`*.png`, `*.jpg`, `*.jpeg`, `*.webp`, `*.tiff`, `*.tif`, `*.bmp`, `*.gif`) with **explicit narrow exceptions** preserving trackability of small approved synthetic fixtures and UI assets (`!tests/fixtures/**`, `!apps/visual_review_web/public/**`, `!apps/visual_review_web/src/assets/**`, `!docs/assets/**`).
- **Markdown whitespace:** all 9 V0 two-space trailing-whitespace header warnings across `docs/visual_retrieval/00`–`06` removed (converted to blank-line-separated metadata lines so displayed separation is preserved with zero trailing whitespace).

---

## 9. Remaining V1→V2 Blockers & Open Owner Items

1. **`pytest` missing in `.venv` (V2 entry blocker):** `requirements-dev.lock` is not installed in `.venv`; S1 tests could not be run in V1. Owner authorization needed in V2 to install `requirements-dev.lock` (or an isolated dev venv) and confirm S1 tests pass before reusing `hashing.py` / `cache.py`.
2. **App dependency lockfile decision (V2/V3):** keep root `requirements.lock` untouched; create isolated app-API lock (`fastapi`, `uvicorn`, `python-multipart` if upload endpoints need it) and keep embedding worker isolated in `.runtime/bdup-venv` (re-verified, never mixed with `.runtime/twin-venv`).
3. **`00_PRODUCT_SPECIFICATION.md` §5 ontology sync:** approve `VR-ADR-018` expanded relation enum (`same_product_model_different_physical_unit`, `different_physical_unit`, `visually_similar_only`) and sync `00_PRODUCT_SPECIFICATION.md` §5 before V4.
4. **Numeric upload/import limits & disk hard-stop floor (V2 config):** pick explicit `max_file_bytes`, `max_width`, `max_height`, `max_pixels`, and verify disk floor (currently `25.0 GB` decimal inherited from S1/S2).
5. **First demo collection choice (V2/V5):** synthetic deterministic fixtures only vs. also local-only read-only VisA retrieval-stress index (never redistribute TWIN; never claim identity GT on VisA).
6. **Model-dir standalone manifest (V3):** optionally add a local non-Git `models/facebook_dinov2-small/SHA256SUMS.txt` referencing `ed25f3a3...` (or rely on explicit V3 manifest verification).
7. **Pre-existing gated owner items:** `OD-22` visibility (`PUBLIC`, unchanged), closeout/release tags, any new dataset/model downloads, TWIN rights review, human-reviewer identity-GT study, remote deployment (`V7`), public announcement, and any future resumption of PatchCore `S4–S14`.

---

## 10. Explicit V1 Exclusions Confirmation

Not performed in V1: image ingestion, FastAPI endpoints, React components, application source modules, package install/upgrade, venv creation/activation, dataset/model/checkpoint downloads, model weight loading, DINOv2 inference, image decoding/resizing/processing, `.npy` loading, new embeddings/hashes, retrieval experiments, live SQLite database creation, UI startup, remote/visibility changes, PatchCore `S4–S14` resumption, or unverified licensing/public-release claims.
