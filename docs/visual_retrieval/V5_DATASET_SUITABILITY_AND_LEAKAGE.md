# V5 Dataset Suitability & Leakage Assessment

**Date:** 29 December 2026
**Status:** Decision record for the *AdaptiveVision Visual Retrieval & Review* separate application track (`V5`).
**Scope:** Read-only assessment of existing authoritative project records (`docs/governance/01_DECISION_REGISTER.md`, `docs/governance/04_SOURCE_REGISTER.md`, `docs/research/05_OPTION_B_SCOPE_PIVOT_AMENDMENT.md`, and `docs/visual_retrieval/V1_BASELINE_AUDIT.md`). **No datasets were downloaded, ingested, or processed in V5.**

---

## 1. Three Distinct Evaluation Targets

Every evaluation claim must explicitly state which construct it targets. A dataset valid for one target must **never** be silently repurposed for another:

| Target | Definition | Minimum Ground-Truth Requirement |
|---|---|---|
| **A. Visual similarity** | Appearance resemblance or retrieval of variants derived from the same digital source image (e.g., crop, blur, lighting, re-encoding, shared template). | Controlled digital-variant provenance or documented perceptual/appearance annotations. |
| **B. Same product model** | Two images depict the same SKU, product family, or industrial object category/model regardless of whether they show the same individual specimen. | Verified product/model/SKU identifiers independent of visual similarity. |
| **C. Same physical unit** | Two images depict the **exact same individual physical specimen** (distinct from another identical unit of the same model). | Serial/unit identifiers, controlled physical-capture logs, or independently adjudicated domain-expert annotations with written rules, conflict tracking, and provenance. |

**Prohibited conflations:**
- Target **A** (visual similarity or synthetic `source_group_id`) ≠ Target **B** (same product model) ≠ Target **C** (same physical unit).
- Product-model equivalence must **never** be converted into physical-unit identity.
- Visual similarity scores (`pHash`, `dHash`, `DINOv2` cosine, `RRF`) must **never** be used to fabricate "identity ground truth."

---

## 2. Candidate Dataset Decision Matrix

| Dataset / Fixture | What Labels Actually Mean | Product / Model IDs? | Physical-Unit IDs? | Multi-View Same Instance? | Provenance & Licensing | Leakage Risk | Valid Targets |
|---|---|---|---|---|---|---|---|
| **V5 Synthetic Fixture (`synthetic_fixture_v1`)** | `source_group_id` = derived from the same generated digital source image (`256×256` RGB PNG/JPEG/WebP + 4 shared-template distractors + 4 unrelated patterns). | No (digital templates only). | **No.** | **No** (2D transforms of one digital canvas, not physical camera views). | Generated deterministically locally (`seed=20261229`); zero external rights encumbrance. | Low if split by `source_group_id` and template family; high if variants of one source span query/gallery inconsistently or labels leak into ranking. | **A only** (software invariants & digital-variant retrieval regression). **NOT B or C.** |
| **VisA** (`amazon-science/spot-diff`, AWS Open Data) | Industrial anomaly-detection dataset: category name + `normal`/`anomaly` label + defect subtype + pixel masks (`10,821` images across `12` categories). | Category-level only (`pcb1`–`pcb4`, `candle`, `capsules`, etc.) — not fine-grained SKU/serial provenance. | **No.** Physical-instance identity adjudication was **not** completed (`0/1,602` v3 blind pairs reviewed). | Unverified / unlabelled across captures; shared templates cause `pHash`/`dHash` collapse (`P8.3`). | CC BY 4.0 (attribution required); already present externally under `$DATA_ROOT/visa/` (read-only audit only; not ingested into V2–V5 app). | **High** if duplicate/near-duplicate captures split across train/eval without verified clustering (`OD-18`/`OD-26`), or if anomaly labels leak into candidate admission. | **A stress-testing only** (scale, shared-template hash collapse, anomaly-dataset engineering stress). **NOT B (beyond coarse category) and NOT C.** |
| **TWIN** (`glab-caltech/TWIN`, CVPR 2026 Highlight, `arXiv:2512.23592v2`) | Four distinct evidence layers (`OD-31`): (1) author-defined *"same physical object instance"* construct, (2) operational listing construction (de-duplicated Amazon listings, customer-review imagery, CLIP/DreamBooth negatives), (3) binary GRPO `yes/no` supervision, (4) released Parquet rows. | Not independently exposed as ASIN/SKU/listing IDs in released Parquet rows. | **Not independently verifiable** from released row IDs (`1,836` vs. `1,212` unmapped `624` gap; no ASIN/reviewer/serial IDs). | Constructed operationally from review imagery, not verifiable serial-level multi-view ground truth. | **Three separate license surfaces:** HF dataset `MIT` metadata (no standalone `LICENSE`), GitHub code `license: None` (no `LICENSE`), checkpoints `CC-BY-NC-4.0` note. **Do not redistribute or bundle.** | High for cross-domain transfer if listing/reviewer overlap is unverifiable; already observed unsuccessful for VisA review reduction in the completed TWIN pilot. | **None for V5 app identity claims.** Neither *"SKU-only"* nor verified serial-level physical-unit ground truth (`OD-31`). Requires fresh owner/legal review before any future use. |
| **VisA `v3` `1,602`-pair packet** (`adjudication_v3_identity_residual`) | Enriched candidate sample prepared for manual residual inspection (`0/1,602` manually adjudicated). | Coarse VisA category only. | **No** (unadjudicated). | Unadjudicated. | Derived from VisA (CC BY 4.0); kept external under `$DATA_ROOT`. | **Severe** if treated as full-population precision/prevalence (high-similarity enrichment bias; unknown inclusion probabilities). | **None** for accuracy benchmarking. Audit/workflow artifact only. |
| **MVTec AD** *(excluded)* | Industrial anomaly detection (normal/anomaly + masks). | Category-level only. | **No.** | Unlabelled. | **CC BY-NC-SA 4.0** (non-commercial, form-gated download) — excluded under `OD-20`. | Same duplicate-split considerations as VisA. | **Excluded (`OD-20`)** — do not download or ingest. |

---

## 3. Leakage Safeguards Required for Any Future Eligible Evaluation

1. **Label firewall during retrieval:** Candidate generation receives only asset bytes/hashes/descriptors, query ID, and index generation metadata — never `source_group_id`, category, anomaly label, or human review assertions. In `src/adaptivevision/visual_review/evaluation/benchmark.py`, labels are joined strictly inside `_score_ranked_list()` **after** all channel searches finish.
2. **Group-level splitting:** When an eligible dataset exists, split by underlying `source_group_id` / product model / physical-unit cluster — never by individual pair row — so the same image or unit cannot leak across calibration and held-out evaluation.
3. **No post-hoc threshold tuning on held-out pairs:** Numeric thresholds, fusion weights, or channel rules must be frozen prior to evaluating held-out pairs and versioned separately (`rank_fusion_version`, `phash_version`, etc.).
4. **Separate sampling bias disclosure:** Candidate-enriched samples (such as `v3`) cannot estimate full-population precision or prevalence without documented inclusion probabilities and weighting.
5. **Hard-negative retention:** Include shared-template distractors (as in `synthetic_fixture_v1`) rather than only easy unrelated negatives, to avoid overstating perceptual-hash precision.

---

## 4. Supported vs. Unsupported Claims (V5 Decision Record)

- **Supported today:** Software correctness, deterministic replay, checksum integrity, `VR-ADR-018` ontology enforcement, sanitized export reproducibility, and **Target A** synthetic digital-variant retrieval metrics (`synthetic_retrieval_bench_v1`).
- **Unsupported today (explicitly out of scope until an eligible Target B/C dataset is approved):**
  - Any claim of product-model/SKU retrieval accuracy on real industrial catalogs (**Target B**).
  - Any claim of physical-unit identity accuracy, false-merge rate, or review-reduction effectiveness (**Target C**).
  - Any automatic deduplication, merging, or calibrated identity probability claim.
- **No new dataset acquired or authorized in V5.** Any future dataset acquisition, VisA stress-index creation, or human adjudication study requires a separate owner gate and rights review.
