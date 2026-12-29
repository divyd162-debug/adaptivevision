# Governance, Security & Licensing — Visual Retrieval & Review

**Version:** 0.2 (V4-updated baseline; see [`V1_BASELINE_AUDIT.md`](V1_BASELINE_AUDIT.md), [`V4_IMPLEMENTATION_REPORT.md`](V4_IMPLEMENTATION_REPORT.md))

**Status:** Governance baseline aligned with `V2`–`V4` local-only MVP; rights, remote hosting, and public-release decisions remain explicit gates.

## 1. Scientific and claim governance

The completed Option B study is descriptive research on representation geometry, cross-domain pair verification and candidate warning indicators. It did not validate physical-instance identity evaluation on VisA and did not produce a validated automatic deduplication system.

The application must preserve these distinctions:
- image similarity is not identity;
- perceptual-hash similarity is not a duplicate verdict;
- DINOv2 global embedding similarity is not physical-unit identity;
- same product model/SKU is not the same physical unit;
- a human review decision is an auditable judgment, not automatically ground truth;
- a dataset's author-defined construct, annotation process and released identifiers must all be reported separately.

Any future claim about physical-unit retrieval requires a suitable, independently documented identity-labelled evaluation set and a separate evaluation protocol.

## 2. Dataset and model licensing

### Existing artifacts

- **VisA:** the project source register identifies the dataset under CC BY 4.0. Preserve attribution and license metadata. Existing VisA artifacts are for local engineering/retrieval stress tests only unless a specific identity label is provided and independently validated. Do not claim physical-instance ground truth from VisA.
- **TWIN:** P8.6 records an MIT declaration in Hugging Face dataset metadata without a standalone LICENSE file; the GitHub code repository has `license: None` and no LICENSE; checkpoints have a separate CC-BY-NC-4.0 note. Do not redistribute TWIN data/checkpoints, bundle them in a demo, or assume the dataset license resolves every related component. Any future use beyond previously performed analysis requires a fresh rights/terms review by the owner.
- **DINOv2-small:** the previous S3 record pins `facebook/dinov2-small` at `ed25f3a31f01632728cabb09d1542f84ab7b0056` and records Apache-2.0. V1 re-verified local file sizes and SHA-256s read-only (`model.safetensors` `88,249,960` B, `ae1e99fc...`; `config.json`, `preprocessor_config.json` match `process_bdup_manifest.json`). V3 verified offline CPU-only loading in `.runtime/bdup-venv` (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `local_files_only=True`, `trust_remote_code=False`, `use_safetensors=True`) on 3 synthetic images only (`max_abs_diff=0.0`). No fresh model download is authorized.

No new dataset or weight download is authorized by this specification package.

## 3. Local data protection

- Store images and derived artifacts under an external `DATA_ROOT` outside the Git repository (V1 verified `$HOME/Datasets/AdaptiveVision` exists, is not a symlink, and sits outside the repo; S3 archive/audit files carry mode `0600` and extracted VisA files `0644`).
- Enforce restrictive permissions on new application data: directories `0700`, SQLite DB (`-wal`/`-shm`) and managed original files `0600`.
- Verify `DATA_ROOT` exists, is not a symlink, resolves outside the repo and has adequate free space before any write (`81.071 GB` decimal free as of `2026-12-29T16:18:08Z`; `25.0 GB` decimal hard stop).
- Keep original source bytes immutable; derived data are versioned artifacts.
- Do not store arbitrary external URLs as active image sources; local paths are resolved through opaque storage keys.
- Do not emit home-directory paths, hostnames, usernames, credentials or local absolute paths in public/exported artifacts.
- No image or embedding leaves the local environment in the MVP.
- No third-party LLM or hosted vision inference is used in the MVP.

## 4. Import and filesystem threat model

Assume imported images and archive contents may be malformed or adversarial.

Required controls:
- allow-list MIME/file signatures and decode using Pillow; do not trust filename extension alone (V2 enforces JPEG/PNG/WebP non-animated only, rejects mismatched extensions, ignores client HTTP MIME headers, rejects SVG/GIF/TIFF/PDF/archives);
- enforce configurable byte-size, width, height and total-pixel limits (V2 accepted limits: `25 MiB`, `10,000 px` width/height, `25,000,000` pixels, `1` worker, no archive imports; `VR-ADR-021`);
- reject decompression bombs, truncated files and invalid modes with explicit reason codes;
- never execute embedded scripts/metadata or load pickle/joblib from imported assets;
- normalize and validate paths; prevent `..`, absolute-path, symlink and archive zip-slip escapes;
- write to generated opaque storage names, not original user paths;
- protect temp directories and use atomic writes/checksums;
- avoid rendering untrusted SVG/HTML; sanitize filenames and metadata before display;
- escape text in UI and cap metadata/rationale lengths.

## 5. API and browser security

Local MVP:
- bind to `127.0.0.1` by default; do not listen on public interfaces;
- no unauthenticated remote network access;
- single-origin serving in local production mode (FastAPI serves built SPA); Vite dev server proxies `/api/v1` during development — **never** enable wildcard CORS (`*`);
- CSRF protection for cookie-authenticated state-changing endpoints if cookies are used; otherwise prefer a local session/token design that does not expose credentials to logs;
- bounded request and upload sizes;
- rate limits for expensive import/index/export endpoints;
- no secrets, credentials, usernames, or absolute home-directory paths in source, logs, traces, screenshots or test fixtures;
- safe error responses without stack traces or filesystem details;
- SQLite `PRAGMA foreign_keys = ON`, append-only audit/review triggers, and hot backups exclusively via SQLite Online Backup API / `VACUUM INTO` (never raw `cp` on an active WAL DB).

Remote hosting is out of scope until a separate security review and owner gate.

## 6. Review integrity and audit safeguards

- Review events are append-only; no UI or API endpoint may edit or delete prior decisions.
- Supersession is an explicit new event with reason and reference to the prior event.
- Every decision points to exact assets and retrieval run/index generation.
- No auto-merge, auto-delete or hidden clustering based on candidate similarity.
- `physical_unit_relationship = same` requires `sufficient` quality, at least one supporting controlled evidence code (excluding `insufficient_reference_evidence`), and non-empty written rationale (`VR-ADR-018`); this remains an auditable human assertion and cannot substitute for expert validation.
- `unknown` and `insufficient_image_quality` are first-class outcomes; the interface defaults to `unknown` and never pressures reviewers into a forced binary answer.
- Optional `reviewer_label` in V4 is an unverified local tag (zero authentication in local single-user MVP).
- Sanitized JSONL exports (`review_audit_export_v1`) exclude absolute/relative local paths, raw image bytes, embeddings, model weights, EXIF/GPS, OS usernames, hostnames, environment variables, secrets, and `idempotency_key`.
- If reviewers conflict in a future multi-user mode, retain all submissions and require explicit adjudication; do not silently pick a majority result.

## 7. Reproducibility and supply-chain controls

- Pin the exact model revision and verify model-file SHA-256 before use.
- Record preprocessing configuration and code revision.
- Generate deterministic manifests for asset order, descriptor profile and index contents.
- Use strict JSON and explicit schemas; avoid pickle for persistent artifacts.
- Keep API and embedding worker dependencies isolated.
- Generate a dependency inventory/SBOM before public deployment.
- Re-run license and vulnerability checks before any external release.

## 8. Privacy and retention

The application may process product photos that contain labels, serial numbers, employee badges, addresses or other sensitive information. The MVP should not perform OCR or automatically extract serial numbers. Reviewers may record a short evidence note, but should avoid copying personal data. Add a configurable local retention/deletion policy only after the owner defines the desired behavior; never delete originals automatically as a side effect of a review decision.

## 9. Public release checklist (not authorized here)

Before releasing code or a hosted demo publicly:
- verify repository visibility and owner decision `OD-22`;
- verify all included dataset/image/model rights and attribution;
- remove any unlicensed or restricted assets and all private local data;
- run secret scan and dependency/license audit;
- review upload/auth/network security and data-retention behavior;
- define issue reporting, backups and support boundaries;
- document that model scores are similarity evidence, not identity probability;
- obtain explicit owner authorization for public release/announcement.
