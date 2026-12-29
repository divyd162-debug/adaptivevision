# V3 Implementation Report — Visual Retrieval Engine & Immutable Indexing

**Version:** 1.0 (V3 complete on commit)
**Date:** 29 December 2026
**Status:** V3 complete (`112/112` tests passing: `53` S1 + `59` V2/V3 incl. offline DINOv2-small CPU smoke test). **`V4` has NOT started.** No frontend UI, pairwise review workflow, FAISS/ANN, VisA/TWIN ingestion, S3 `.npy` load, downloads, training, push, tag, or visibility change occurred.

---

## 1. Baseline & Preflight Verification

- **Repo / remote:** `divyd162-debug/adaptivevision` (`main`, clean, ahead `3` of `origin/main`)
- **`HEAD` (V2):** `c45a113998cec8f89ea2a74042480055d49040b5` → `72382e0b` (V1) → `7a1a6466` (V0) → `2d740014` (`origin/main` / P8.6, unchanged)
- **Preserved S0 tag:** `protocol-v0.9-pre-data` (`f64e66184af18bc60179e95278fa84b3fdbee47e` → `bee219ee021d26dfe0fa1236ebe1795b91919a16`, local & remote unchanged)
- **Preflight manifest:** `77/77 OK` in root `SHA256SUMS.txt`
- **Pre-V3 regressions:** S1 (`.venv`): `pip check` clean, `53 passed in 0.15s`; V2 (`.runtime/visual-review-venv`): `pip check` clean, `48 passed, 1 warning in 0.54s`

---

## 2. Environments, Dependencies & Checkpoint Verification

- **Root project (`pyproject.toml`, `requirements.lock`, `requirements-dev.lock`):** unchanged.
- **`.runtime/bdup-venv` (unchanged, `pip check` clean):** CPython `3.12.16`, `torch==2.16.0`, `transformers==5.27.1`, `safetensors==0.8.0`, `numpy==2.5.5`, `pillow==12.3.0`, `pydantic==2.14.4`. `.runtime/twin-venv` untouched.
- **`.runtime/visual-review-venv` (`pip check` clean):** updated **only** `requirements-visual-review.lock` (`382` SHA-256 hashes) and `requirements-visual-review-dev.lock` (`24` SHA-256 hashes) to add **`numpy==2.5.5`** and **`scipy==1.18.1`** (matching `.venv` and `.runtime/bdup-venv` exactly; installed via `--require-hashes --no-deps`). Zero Torch/Transformers/FAISS/SQLAlchemy in the API environment.
- **Non-blocking warning:** `StarletteDeprecationWarning` (`httpx==0.29.0` vs. `httpx2` in `starlette.testclient`) left unchanged per V3 rule (no unrequested upgrade).
- **Verified local DINOv2-small checkpoint (`facebook/dinov2-small`, revision `ed25f3a31f01632728cabb09d1542f84ab7b0056`, Apache-2.0; zero downloads):**
  - `config.json`: `547` B, `1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d`
  - `model.safetensors`: `88,249,960` B, `ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1`
  - `preprocessor_config.json`: `436` B, `14e780d86fa1861f8751f868d7f45425b5feb55c38ca26f152ca5097ab30f828` (`BitImageProcessor`, `shortest_edge=256`, `crop_size=224×224`, `resample=3`, RGB, ImageNet mean/std)
- **Resource headroom before smoke inference (`2026-12-29T16:36:04Z`):** `8.0 GiB` RAM, swap `3,660.00 / 5,120.00 MiB` used (`1,460.00 MiB` free), `memory_pressure` free `40%`, disk `79.831 GB` decimal free (`74.348 GiB`, well above `25.0 GB` hard stop).

---

## 3. Retrieval Algorithms & Versioned Contracts (`VR-ADR-024`)

| Channel | Version ID | Contract |
|---|---|---|
| Exact raw-byte SHA-256 | V2 `content_sha256` | Exact byte equality inside collection; sorted by `asset_id ASC`; distinct retrieval reason, never a similarity score; duplicate imports stay separate rows |
| Canonical decoded-pixel SHA-256 | `canonical_rgb_v1` | `PIL.ImageOps.exif_transpose` in memory → alpha composite over opaque white `(255,255,255,255)` only if alpha present (`rgba_over_white_v1`) → raw decoded RGB ignoring ICC transforms (`ignore_icc_raw_decoded_rgb_v1`) → SHA-256 of `b"adaptivevision:pixel_fp:canonical_rgb_v1\x00" + uint32_be(W) + uint32_be(H) + b"RGB\x00" + rgb.tobytes()` |
| `dHash` (64-bit) | `dhash_64_s3_v1` | Exact S3 Process A formula: `exif_transpose` → [white composite if alpha] → `L` → `resize((9, 8), LANCZOS)` → `(arr[:, 1:] > arr[:, :-1])` → big-endian `packbits` (16 lowercase hex). Standard RGB untouched. Ascending Hamming distance, tie-break `asset_id ASC` |
| `pHash` (64-bit) | `phash_64_s3_v1` | Exact S3 Process A formula: `exif_transpose` → [white composite if alpha] → `L` → `resize((32, 32), LANCZOS)` → float64 `scipy.fft.dctn(type=2, norm="ortho")[:8, :8]` → `(coeff > median(63 AC coeffs excl DC))` → big-endian `packbits` (16 lowercase hex). Standard RGB untouched. Ascending Hamming distance, tie-break `asset_id ASC` |
| `DINOv2-small` CLS | `dinov2_bit_256_224_bicubic_rgba_white_v1` | Isolated offline worker (`.runtime/bdup-venv`), `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `local_files_only=True`, `trust_remote_code=False`, `use_safetensors=True`, CPU, `batch_size=1`, `num_threads=2`, `torch.inference_mode()`, `384-D` FP32 CLS, L2-normalized (`abs(norm-1.0) <= 1e-4`), non-finite/zero-norm rejected |
| Exact blocked Top-K | `exact_blocked_cosine_fp64acc_v1` | No FAISS/ANN; never allocates `N×N`. Preserves stored FP32 vectors on disk and computes row-wise `np.sum(block.astype(float64) * q.astype(float64), axis=1)` inside configurable `block_size` (default `1024`), eliminating BLAS `sdot`/`sgemv`/`dgemv` 1-ULP variance across block sizes. Tie-break: `(-cosine_similarity, asset_id ASC)` |
| Hybrid union & rank fusion | `rrf_k60_v1` | Unions candidates across all 5 channels, excludes query, retains every channel's raw score/distance and rank separately, never blends raw cosine with Hamming; optional `rrf_score = sum(1 / (60 + rank_ch))` strictly labeled **non-confidence display ordering** |

**Known risk carried forward from S3:** `pHash`/`dHash` collapse severely on rigid/repetitive templates (e.g., VisA `candle` `dHash`, `pcb3`/`pcb4` `pHash`). Zero auto-merge threshold, identity probability, or calibrated confidence score exists anywhere in V3.

---

## 4. Offline Worker Smoke Test (Synthetic Only)

- **Input:** 3 deterministic synthetic images (`red.png`, `blue.png`, `green.jpg`) ingested via V2 into pytest `tmp_path` (no VisA/TWIN images, no S3 `.npy` load).
- **Measured smoke telemetry (includes subprocess startup, SHA-256 verification of all 3 model files + 3 inputs, `torch`/`transformers` import, model load, and CPU inference):**
  - `elapsed_seconds`: **`8.6311 s`** *(single small smoke run — do NOT extrapolate to full dataset throughput)*
  - `peak_rss_bytes`: **`336,953,344` B (`~321.3 MiB`)**
  - Output: shape `(3, 384)`, `dtype=float32`, all finite, L2 norms within `1e-5` of `1.0`
  - Repeated CPU run `max_abs_diff`: **`0.0`**
- **Security checks passed:** wrong checkpoint SHA (`MODEL_CHECKSUM_MISMATCH`), path escape (`../escape.png`), wrong input SHA (`INPUT_CHECKSUM_MISMATCH`).

---

## 5. Immutable Index Generations, Migration & API

- **New modules:** `errors.py` (added `IndexMissingError`, `IndexStaleError`, `IndexCorruptError`, `WorkerError`), `worker/{__init__,dinov2_worker}.py`, `retrieval/{__init__,fingerprints,exact_search,hybrid,dinov2_client}.py`, `migrations/0002_index_generations.sql`, `repositories/indexes.py`, `indexing/{__init__,index_builder,cli}.py`, `services/retrieval_service.py`, API additions in `api/{app,routes}.py`.
- **SQLite migration (`0002_index_generations.sql`, `user_version = 2`):** `STRICT` tables `index_generations` and `index_generation_members` protected by `BEFORE UPDATE`/`BEFORE DELETE` immutability triggers, plus separate mutable pointer `collection_active_index` updated transactionally (`BEGIN IMMEDIATE`) only after full publication & checksum verification. Binary FP32 vectors remain outside SQLite at `<object_store_root>/<collection_id>/indexes/<generation_id>/` (`dinov2_embeddings.npy`, `row_map.json`, `fingerprints.json`, `manifest.json`, `checksums.sha256`; mode `0700`/`0600`).
- **Deterministic `generation_id`:** SHA-256 of canonical JSON binding collection ID, sorted `(asset_id, content_sha256)` pairs, `source_manifest_digest`, fingerprint/alpha/ICC/hash versions, model revision, checkpoint SHA-256, processor digest, vector dim/dtype/normalization, rank-fusion version, and code version (**excludes timestamps**). Re-building an identical generation verifies byte-for-byte and reuses; failed builds clean temp dirs and preserve the previous active generation.
- **Explicit local CLI builder (HTTP never runs long builds):** `PYTHONPATH=src .runtime/visual-review-venv/bin/python -m adaptivevision.visual_review.indexing.cli --config <json> --collection-id <uuid> --worker-python .runtime/bdup-venv/bin/python --model-dir <dir>`
- **New `/api/v1` endpoints:**
  - `GET /api/v1/collections/{collection_id}/index` (`ready` / `missing` / `stale`, versions & provenance, no paths)
  - `POST /api/v1/collections/{collection_id}/search` (validates query asset in collection, rejects `409 INDEX_MISSING` / `409 INDEX_STALE` / `500 INDEX_CORRUPT`, returns independent channel evidence + optional `rrf_k60_v1` + explicit `score_disclosure`)
  - `GET /api/v1/assets/{asset_id}/retrieval-candidates` (convenience GET with query bounds `1..200`)

---

## 6. Test Results & Bug Fixed During Testing

- **Real BLAS subtlety caught & fixed:** In `exact_search.py`, raw FP32 `block @ q` differed by `1.49e-8` (1 ULP) between `block_size=1` (`sdot`) and larger blocks (`sgemv`), and even FP64 `block @ q` showed `2.22e-16` Accelerate `ddot`/`dgemv` drift across block sizes. Switching to row-wise `np.sum(block.astype(np.float64) * q64, axis=1)` yields **bit-identical results across all block sizes** (`1, 2, 7, 16, 1024`) and `<= 1e-12` parity vs. independent FP64 all-pairs reference while leaving stored FP32 vectors untouched.
- **Final test counts (all synthetic `tmp_path`; no persistent `$DATA_ROOT/visual_review/` directory created):**
  - S1 (`.venv`): **`53 passed in 0.14s`**
  - V2 + V3 (`.runtime/visual-review-venv`): **`59 passed, 1 warning in 8.88s`** (includes `test_fingerprints.py`, `test_exact_search_and_hybrid.py`, `test_index_and_api.py`, `test_dinov2_worker.py` plus all V2 suites updated for `user_version = 2`)
  - **Total: `112 passed`, `0 failed`.**

---

## 7. Known Limitations & Next-Milestone Readiness

- **Not claimed:** zero claim of physical-unit identity accuracy, calibrated confidence, automatic deduplication, VisA identity accuracy, or real-world throughput from the 3-image smoke test.
- **Pre-V4 items:** owner approval to sync `VR-ADR-018` expanded relation ontology into `00_PRODUCT_SPECIFICATION.md` §5; decide V4 demo collection (synthetic fixtures vs. local-only VisA retrieval-stress index).
- **Non-blocking follow-ups:** `httpx`→`httpx2` Starlette warning, standalone `pyproject.toml` for `visual_review` (avoids `PYTHONPATH=src`), optional standalone `models/facebook_dinov2-small/SHA256SUMS.txt`.
- **Existing owner gates:** `OD-22` visibility (`PUBLIC`, unchanged), closeout/release tags, new downloads, TWIN rights review, remote deployment (`V7`), public announcement, paused PatchCore `S4–S14`.

---

## 8. Explicit V3 Exclusions Confirmation

Not performed in V3: React frontend, pairwise human review workflows/ontology/history, automatic merging, identity probabilities, FAISS/ANN, VisA/TWIN image processing, loading S3 `.npy` descriptors, persistent demo collection, downloads, training/fine-tuning, full dataset inference/benchmark, remote exposure/auth, PatchCore `S4–S14` changes, GitHub visibility changes, pushes, or release tags.
