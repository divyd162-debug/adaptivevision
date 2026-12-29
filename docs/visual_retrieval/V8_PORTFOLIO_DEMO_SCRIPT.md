# Portfolio Demo Script — AdaptiveVision Visual Retrieval & Review (~5–7 Minutes)

**Positioning:** *"A human-in-the-loop visual retrieval and review system."*
**Do NOT say:** automatic physical-product identity detector, verified serial-level accuracy, or production-ready hosted service.

---

## 0. Setup Before the Walkthrough (30 seconds, offline)

```bash
PYTHONPATH=src .runtime/visual-review-venv/bin/python -m adaptivevision.visual_review.demo.cli \
  --serve --port 8765 \
  --worker-python .runtime/bdup-venv/bin/python \
  --model-dir "$HOME/Datasets/AdaptiveVision/models/facebook_dinov2-small"
```

This creates a temporary workspace outside Git, ingests the deterministic `40`-image `synthetic_fixture_v1` set (`seed=20261229`), builds an immutable retrieval index via the offline CPU `DINOv2-small` worker, serves the built React SPA on `http://127.0.0.1:8765`, and cleans everything up automatically on `Ctrl+C`.

---

## 1. Problem Statement & Boundary (45 seconds)

- *"Industrial and product collections contain exact copies, re-encodes, crops, lighting shifts, and visually similar items that share a common template or frame."*
- *"Two naive shortcuts fail in practice: perceptual hashes collapse on shared templates, and global embeddings return similar-looking items without proving they are the same physical unit."*
- *"AdaptiveVision separates **candidate retrieval** from **human review decisions**. It surfaces ranked visual candidates across independent channels, lets a reviewer inspect them side-by-side, and records append-only, auditable judgments — it never auto-merges images or turns similarity into identity probability."*
- *Context note:* *"This is a separate application track built after closing our Option B research study (`P8.6` / `OD-31`). Original PatchCore `S4–S14` remains paused because VisA lacks independent physical-unit ground truth."*

## 2. Architecture Walkthrough (60 seconds)

Show the overview diagram in [README.md](../../README.md) or [V6_DEMO_AND_SETUP_GUIDE.md](V6_DEMO_AND_SETUP_GUIDE.md):

- **FastAPI + stdlib `sqlite3` backend** (`.runtime/visual-review-venv`, `0001`–`0003` forward-only migrations, `PRAGMA foreign_keys=ON`, WAL, `BEGIN IMMEDIATE`, append-only SQLite triggers).
- **Copy-only immutable image store** (`0700`/`0600`, streaming SHA-256, `O_NOFOLLOW` single-fd verified reads, fail-closed Pillow validation: `25 MiB`, `10,000×10,000`, `25M` px, JPEG/PNG/WebP non-animated, zero archives).
- **Isolated offline model worker** (`.runtime/bdup-venv`): keeps PyTorch/Transformers out of the API environment; enforces `HF_HUB_OFFLINE=1`, `local_files_only=True`, pinned `model.safetensors` SHA-256, CPU `batch_size=1`.
- **Single-origin React 19 + TypeScript 7.1 + Vite 8 frontend** served by FastAPI with loopback `Host`/`Origin`/CSP security headers and sanitized `/api/v1/diagnostics` (`Cache-Control: no-store`, zero host-path leakage).

## 3. Synthetic Data, Upload & Indexing (45 seconds)

- Open **Collections** (`/`) and select the generated synthetic demo collection (`40` `256×256` RGB images: `4` digital source groups × `8` variants, `4` shared-template distractors, `4` unrelated images).
- Point out **Upload** (`/collections/<id>/upload`): explain how exact-byte duplicates remain distinct asset rows with duplicate-candidate counts, while corrupt/unsupported formats (e.g., GIF, SVG, invalid magic bytes) fail closed.
- Mention the **immutable index generation**: `indexing.cli` writes `dinov2_embeddings.npy`, `fingerprints.json`, `row_map.json`, `manifest.json`, and `checksums.sha256` outside SQLite, then activates atomically in a short `BEGIN IMMEDIATE` transaction so a failed build never corrupts the active generation.

## 4. Multi-Channel Retrieval (60 seconds)

- Open **Search** (`/collections/<id>/search`), select a query anchor, and run **hybrid retrieval**.
- Highlight each independent channel kept side-by-side:
  1. Exact raw-byte `SHA-256`
  2. Canonical decoded-pixel `SHA-256` (`canonical_rgb_v1`, `rgba_over_white_v1`)
  3. S3-exact `dhash_64_s3_v1` & `phash_64_s3_v1` (Hamming bits — lower is closer)
  4. Offline `DINOv2-small` 384-D CLS cosine (`exact_blocked_cosine_fp64acc_v1`, bit-identical across block sizes)
  5. Display-only `rrf_k60_v1` union ordering (explicitly labeled **NOT identity confidence**)
- Point out a shared-template distractor surfaced high by `pHash`/`DINOv2` — concrete proof of why retrieval aids human triage rather than making merge verdicts.

## 5. Candidate Comparison & 4-D Human Review Ontology (60 seconds)

- Click **Compare & review**, toggle zoom (`200%` / `Fit`), and walk through the `VR-ADR-018` four-dimension ontology:
  - `assessment_quality` (`sufficient` vs `insufficient_image_quality` — forces all relationships to `unknown`)
  - `physical_unit_relationship` (`same` / `different` / `unknown` — `same` requires sufficient quality, rationale, and ≥1 evidence code, and cannot pair with `product_model = different`)
  - `product_model_relationship` (`same` / `different` / `unknown`)
  - `visual_relationship` (`similar` / `not_similar` / `unknown`)
- Demonstrate one **invalid** combination (`same` unit + `different` model) getting rejected, then record `"Same product model, different physical units"` via the confirmation modal (mention `Escape` dismissal and keyboard accessibility).

## 6. Supersession, Immutable History & Sanitized Export (45 seconds)

- Submit a **correction** superseding the first event. Explain that `review_events` has SQLite `BEFORE UPDATE` / `BEFORE DELETE` triggers — old events are never overwritten or deleted; a transactional pointer (`review_pair_current`) moves atomically while idempotency keys guard retries (`409` on payload mismatch).
- Open **History** → **All immutable events** and point out authoritative SQL-derived `CURRENT` / `SUPERSEDED` badges (verified past `200` reviews via targeted pair lookup and server-side status, never bounded client scans) → open the pair timeline.
- Open **Export**, generate a sanitized `review_audit_export_v1` JSONL file, and note deterministic ordering, `content_sha256` verification, UUID download filename, and exclusion of filesystem paths and `idempotency_key`.

## 7. Evaluation, CI & Honest Limitations (45 seconds)

- Quote `synthetic_retrieval_bench_v1_1` (`40` synthetic images, `seed=20261229`, exact repeat-run digest `c538389d...`):
  - Scope A (all variants, `28` pairs): `DINOv2` & `hybrid RRF` `Recall@10 = 0.929`, `MRR@10 = 1.000`, yet `Distractor@10 = 0.75` (`DINOv2`) / `0.50` (`RRF`).
  - Scope B (transformed only, `20` pairs): `exact`/`canonical` `Recall@10 = 0.000`; `DINOv2` `Recall@10 = 0.900`, `MRR@10 = 0.333` — clearly showing transformed images sit behind exact copies.
  - Emphasize: `source_group_id` means *"same generated digital source image"*, **not** physical-unit identity!
- Close with **engineering rigor & honest gaps**:
  - Local verification script (`./scripts/verify_local.sh --with-model-e2e`) and GitHub Actions CI (`.github/workflows/ci.yml`, pinned full SHAs, zero model downloads in CI; remote run pending push).
  - `npm audit` (`0` vulnerabilities across `162` JS deps incl. Playwright); Python vulnerability scan **not yet performed** (no local scanner).
  - Strictly **local-only loopback MVP**: remote deployment requires auth/RBAC, exact-origin CSRF tokens, TLS, PostgreSQL concurrency, containerized workers, and a valid Target C physical-unit dataset.
