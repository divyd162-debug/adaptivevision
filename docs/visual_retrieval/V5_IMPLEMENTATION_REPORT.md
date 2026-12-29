# V5 Implementation Report — Reproducible Evaluation, Test Hardening & Dependency Governance

**Date:** 29 December 2026
**Track:** Separate application track (*AdaptiveVision Visual Retrieval & Review*) — **not** resumed PatchCore `S4`–`S14`
**Baseline parent commit (`V4`):** `58fb928e661ceea8b467b8018646055ed879da88`
**Preserved S0 tag:** `protocol-v0.9-pre-data` (`f64e66184af18bc60179e95278fa84b3fdbee47e` → `bee219ee021d26dfe0fa1236ebe1795b91919a16`, unchanged)
**Remote `origin/main`:** `2d740014c29d78c5e10d23e25d2a1224cf5539d9` (unchanged; V5 committed locally only, **not pushed**)
**Status:** V5 complete on local commit; **`V6` has NOT started**

---

## 1. Executive Summary

V5 adds a deterministic, offline synthetic retrieval benchmark (`synthetic_retrieval_bench_v1` / `synthetic_fixture_v1`), a formal dataset suitability and leakage decision record ([`V5_DATASET_SUITABILITY_AND_LEAKAGE.md`](V5_DATASET_SUITABILITY_AND_LEAKAGE.md)), expanded backend (`67` tests) and frontend (`7` tests) regression coverage across migrations `0001`–`0003` and all seven UI screens, and a machine-readable CycloneDX 1.5 SBOM + license inventory ([`v5_sbom_cyclonedx.json`](v5_sbom_cyclonedx.json)).

No datasets or model weights were downloaded, no VisA or TWIN images were processed, no live `$DATA_ROOT/visual_review/` store was created, no Python/npm dependency versions were changed, and no retrieval algorithms were tuned or altered.

---

## 2. V4 Audit Findings (P0–P3)

| Severity | Finding | Resolution in V5 |
|---|---|---|
| **P0** | None found (`review_events` append-only triggers, `BEGIN IMMEDIATE` rollback, containment, and zero path leakage verified). | N/A |
| **P1** | UI CLI instructions in `CollectionPage.tsx` and `SearchPage.tsx` referenced `adaptivevision.visual_review.cli.build_index` and omitted `--worker-python` / `--model-dir`, whereas the real module is `adaptivevision.visual_review.indexing.cli`. | **Fixed** in both pages and verified in frontend tests. |
| **P2-1** | `0003_pairwise_reviews.sql` enforces pair ordering, `insufficient_image_quality` → all `unknown`, and `same` unit ≠ `different` model at DB level; rationale/evidence presence checks remain at the service boundary (`validate_review_ontology`). | Preserved immutable migration `0003`; documented as defense-in-depth note. |
| **P2-2** | `ComparePage.tsx` queries `listCurrentReviews(collectionId, 200, 0)` to detect an existing review for a pair (`POST /api/v1/reviews` still enforces server-side uniqueness via `409 REVIEW_SUPERSESSION_CONFLICT`). | Documented for collections exceeding 200 reviewed pairs (no V4 API change). |
| **P3** | Pre-existing `StarletteDeprecationWarning` (`httpx` vs `httpx2` in `starlette.testclient`); no ESLint config in `apps/visual_review_web/`; no local `pip-audit`/`cyclonedx-py`/`syft`/`osv-scanner` binaries. | Documented honestly; zero unapproved global installs or lockfile bumps. |

---

## 3. Deterministic Synthetic Retrieval Benchmark

Implemented in `src/adaptivevision/visual_review/evaluation/{synthetic_fixtures,benchmark}.py` and saved to [`v5_benchmark_results.json`](v5_benchmark_results.json).

- **Protocol:** `synthetic_retrieval_bench_v1`, fixture `synthetic_fixture_v1`, `seed = 20261229`.
- **Fixture set (40 generated `256×256` RGB images, zero external data):**
  - 4 independent digital source groups (`src_01`–`src_04`) × 8 images each = `32` (`canonical_png` anchor, `exact_byte_dup`, `reencoded_lossless_webp`, `jpeg_q60`, `crop_scale_15pct`, `brightness_128`, `gaussian_blur_r15`, `rotate_8deg_bg`).
  - 4 shared-template distractors (`distractor_01`–`distractor_04`, sharing `shared_frame_a` border layout with distinct interior shapes and distinct `source_group_id`).
  - 4 unrelated pattern images (`unrelated_01`–`unrelated_04`).
- **Explicit semantics:** `source_group_id` means *"derived from the same generated digital source image"* — **NOT** same physical object, physical-unit identity ground truth, or identity probability. Labels are joined strictly **after** retrieval finishes (zero leakage).
- **Model & retrieval profile (unchanged V3 code, offline CPU `batch_size=1`):**
  - `facebook/dinov2-small` @ `ed25f3a31f01632728cabb09d1542f84ab7b0056` (`model.safetensors` SHA-256 `ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1`) via isolated `.runtime/bdup-venv`.
  - `canonical_rgb_v1`, `rgba_over_white_v1`, `ignore_icc_raw_decoded_rgb_v1`, `dhash_64_s3_v1`, `phash_64_s3_v1`, `rrf_k60_v1` (`k=60`), `top_k_per_channel=10`, `top_k_final=10`, `block_size=16`.
- **Repeatability verified across two independent runs:**
  - `fixture_manifest_sha256`: `c6de16b9b8534b8d3971f1e379a926bb1dbe05ea07d25df6ec2d7a9cbae08bad`
  - Run 1 & Run 2 `deterministic_output_sha256`: **`a8f9567caa94aa87aa5c4804b4a9183c1e5179594e6adcc627711c02ede93f2a`** (exact match).
  - Nondeterministic telemetry (excluded from digest): Run 1 `5.5883s` (`peak_rss=431,734,784 B`), Run 2 `4.4426s` (`peak_rss=447,053,824 B`), `macOS-26.6.2-arm64-arm-64bit`, Python `3.12.16`.

> **V5.1 addendum (29 December 2026):** See [`V5_1_CORRECTNESS_REPORT.md`](V5_1_CORRECTNESS_REPORT.md) and [`v5_1_benchmark_results.json`](v5_1_benchmark_results.json) for the clarified `synthetic_retrieval_bench_v1_1` schema (strict top-10 `mrr_at_10`, separate `conditional_mrr_at_10`, `query_hit_rate_at_10`, `pair_recall_coverage_in_returned_set`, non-missing `returned_score_or_distance_stats`, and `Distractor@5/10` label replacing the ambiguous `Dist@5/10` abbreviation below). This file and `v5_benchmark_results.json` are retained unchanged as the historical V5 record.

### Scope A — All same-digital-source-group variants (`28` relevant pairs, `7`/query)

| Channel | Recall@1 | Recall@5 | Recall@10 | MRR | Mean cand. size | Coverage | Distractor@5 | Distractor@10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `exact_raw_sha256` | `0.142857` | `0.142857` | `0.142857` | `1.000000` | `1.0` | `4/28` (`0.142857`) | `0.00` | `0.00` |
| `canonical_pixel_sha256` | `0.142857` | `0.285714` | `0.285714` | `1.000000` | `2.0` | `8/28` (`0.285714`) | `0.00` | `0.00` |
| `dhash_64_s3_v1` | `0.142857` | `0.714286` | `0.785714` | `1.000000` | `10.0` | `22/28` (`0.785714`) | `0.00` | `0.25` |
| `phash_64_s3_v1` | `0.142857` | `0.714286` | `0.892857` | `1.000000` | `10.0` | `25/28` (`0.892857`) | `0.00` | `0.75` |
| `dinov2_small_cls` | `0.142857` | `0.714286` | `0.928571` | `1.000000` | `10.0` | `26/28` (`0.928571`) | `0.00` | `0.75` |
| `hybrid_rrf_k60_v1` | `0.142857` | `0.714286` | `0.928571` | `1.000000` | `10.0` | `26/28` (`0.928571`) | `0.00` | `0.50` |

### Scope B — Transformed variants only, excluding exact-byte & lossless WebP (`20` relevant pairs, `5`/query)

| Channel | Recall@1 | Recall@5 | Recall@10 | MRR | Mean cand. size | Coverage | Distractor@5 | Distractor@10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `exact_raw_sha256` | `0.000000` | `0.000000` | `0.000000` | `0.000000` | `1.0` | `0/20` (`0.000000`) | `0.00` | `0.00` |
| `canonical_pixel_sha256` | `0.000000` | `0.000000` | `0.000000` | `0.000000` | `2.0` | `0/20` (`0.000000`) | `0.00` | `0.00` |
| `dhash_64_s3_v1` | `0.050000` | `0.600000` | `0.700000` | `0.541667` | `10.0` | `14/20` (`0.700000`) | `0.00` | `0.25` |
| `phash_64_s3_v1` | `0.100000` | `0.600000` | `0.850000` | `0.666667` | `10.0` | `17/20` (`0.850000`) | `0.00` | `0.75` |
| `dinov2_small_cls` | `0.000000` | `0.600000` | `0.900000` | `0.333333` | `10.0` | `18/20` (`0.900000`) | `0.00` | `0.75` |
| `hybrid_rrf_k60_v1` | `0.000000` | `0.600000` | `0.900000` | `0.333333` | `10.0` | `18/20` (`0.900000`) | `0.00` | `0.50` |

**Honest weaknesses exposed:**
- `exact_raw_sha256` and `canonical_pixel_sha256` miss all lossy/geometric/lighting transforms (`0/20`), as expected by design.
- Even on simple synthetic frames, shared-template distractors appear in top-10 for `25%` (`dHash`), `50%` (`hybrid RRF`), and `75%` (`pHash` and `DINOv2-small`) of queries — confirming why visual retrieval scores cannot be used for auto-merging.
- `dinov2_small_cls` and `hybrid_rrf_k60_v1` show lower `MRR` (`0.333333`) on transformed-only scope because exact/re-encoded copies sit ahead of transformed variants in ranks 1–2.
- `n = 4` anchor queries on synthetic 2D graphics cannot generalize to real industrial photography or physical-unit identity accuracy.

---

## 4. Dataset Suitability & Leakage Summary

Full record in [`V5_DATASET_SUITABILITY_AND_LEAKAGE.md`](V5_DATASET_SUITABILITY_AND_LEAKAGE.md):
- **Target A (visual similarity / digital variants):** supported by `synthetic_fixture_v1`; VisA supports stress testing only.
- **Target B (same product model/SKU):** unsupported by synthetic fixtures; VisA provides coarse category labels only.
- **Target C (same physical unit):** **unsupported by every currently held artifact** (`VisA` unadjudicated `0/1,602`; `TWIN` lacks released ASIN/reviewer/serial IDs per `OD-31`; `MVTec AD` excluded under `OD-20`).

---

## 5. Expanded Regression Coverage & Verification Results

- **V2–V5 backend suite (`.runtime/visual-review-venv`):** **`67 passed, 1 warning in 9.45s`** (pre-existing non-blocking `StarletteDeprecationWarning`). New tests in `tests/visual_review/test_v5_evaluation_and_hardening.py` cover:
  - synthetic fixture determinism (same seed identical, different seed distinct), exact vs. canonical-pixel matching, transformed-only zero exact-hash recall, and zero `identity_probability`/`confidence` fields;
  - schema upgrades `0001` → `0002` → `0003`, broken `0003` atomic rollback leaving `user_version = 2`, DB `CHECK` enforcement;
  - complete ontology matrix, all 8 controlled evidence codes, manual-with-snapshot & retrieval-without-snapshot rejection, prohibited snapshot fields, cross-collection index generation rejection, cross-pair & cross-collection supersession rejection, self-pair & pagination bounds, 0-event export checksum (`sha256(b"")`), multi-pair export ordering, and sensitive-field exclusion.
- **S1 regression suite (`.venv`):** **`53 passed in 0.19s`**.
- **Frontend (`apps/visual_review_web/`):**
  - `npm run typecheck` (`tsc --noEmit`): **`0` errors**.
  - `npm test` (`vitest run`): **`7 passed (7)` in `1.84s`** (now covers all 7 screens plus Collection overview pagination, `indexing.cli` text with `--worker-python`/`--model-dir`, independent zoom toggle, server-side `IMAGE_DECODE_FAILED` upload error, pair detail supersession timeline, export error alert, and 404 fallback).
  - `npm run build` (`vite build`): **`107ms`** (`index.html` `0.48 kB`, CSS `12.89 kB`, JS `330.30 kB`).
- **Single-origin SPA/API routing check:** `SPA_API_CHECK_OK` (serves `/`, SPA routes, and returns JSON `404` for `/api/v1/no-such-route`).

---

## 6. Dependency, Licensing & SBOM Inventory

Machine-readable CycloneDX 1.5 SBOM saved to [`v5_sbom_cyclonedx.json`](v5_sbom_cyclonedx.json) (**`185` total components**; PatchCore `.venv`, `.runtime/bdup-venv`, and `.runtime/twin-venv` excluded). Generated deterministically via Python stdlib `importlib.metadata` and `package-lock.json` because `cyclonedx-py` and `syft` are not installed locally.

| Scope | Count | Unknown Licenses | License Summary |
|---|---:|---:|---|
| Python runtime (`requirements-visual-review.lock`) | `18` | `0` | MIT, BSD-3-Clause, Apache-2.0, MIT-CMU (`pillow`), PSF-2.0 (`typing-extensions`), BSD (`scipy`), compound `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` (`numpy`). |
| Python dev extra (`requirements-visual-review-dev.lock`) | `8` | `0` | MIT, BSD-3-Clause, BSD-2-Clause, `Apache-2.0 OR BSD-2-Clause` (`packaging`), **`MPL-2.0`** (`certifi==2026.11.20`, dev test transitive). |
| Frontend (`apps/visual_review_web/package-lock.json`) | `159` (`3` direct runtime, `12` direct dev, `144` transitive) | `0` | `MIT` (111, incl. `react`, `react-dom`, `react-router-dom`), `Apache-2.0` (26), **`MPL-2.0` (12 — all `dev=True` `lightningcss@1.33.0` + 11 platform binaries)**, `BSD-2-Clause` (2), `BSD-3-Clause` (2), `ISC` (2), `MIT-0` (2), `BlueOak-1.0.0` (1), `CC0-1.0` (1). |

**Vulnerability scans (`2026-12-29`):**
- **npm (`npm audit --json`, online registry):** **`0` vulnerabilities** (`critical: 0, high: 0, moderate: 0, low: 0, info: 0, total: 0`).
- **Python (`pip-audit` / `osv-scanner`):** **not run** — neither CLI is installed in the local environments (explicitly documented tooling gap; no global installation performed).

---

## 7. Reproducibility Commands

```bash
# Backend V2-V5 tests
PYTHONDONTWRITEBYTECODE=1 .runtime/visual-review-venv/bin/python -m pytest -p no:cacheprovider -q tests/visual_review

# S1 regression tests
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -q tests/test_config.py tests/test_atomic_cache.py

# Frontend checks & build
cd apps/visual_review_web && npm run typecheck && npm test && npm run build

# Offline deterministic synthetic retrieval benchmark (CPU, batch_size=1)
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 .runtime/visual-review-venv/bin/python \
  -m adaptivevision.visual_review.evaluation.benchmark \
  --worker-python .runtime/bdup-venv/bin/python \
  --model-dir "$HOME/Datasets/AdaptiveVision/models/facebook_dinov2-small"
```

---

## 8. Exclusions & Remaining Open Decisions

- **Excluded:** no dataset/model downloads, no VisA/TWIN ingestion, no persistent `$DATA_ROOT/visual_review/` data, no Python/npm dependency upgrades, no retrieval-algorithm changes, no PatchCore `S4–S14` resumption, no `OD-01`–`OD-31` edits, no `protocol-v0.9-pre-data` edits, no visibility change (`PUBLIC`), no remote push, no release tag, and **`V6` not started**.
- **Open for V6 / future gates:** local packaging & one-command startup, optional `pip-audit` / `cyclonedx-py` in an isolated audit env, optional ESLint config, `httpx2` migration for `StarletteDeprecationWarning`, and any future owner-approved Target B/C dataset acquisition or human adjudication protocol.
