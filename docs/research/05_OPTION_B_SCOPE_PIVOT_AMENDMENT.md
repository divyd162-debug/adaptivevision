# Phase 8.2 — Option B Research Scope Pivot Amendment & Predeclared P8.3 Analysis Plan

**Amendment ID:** `OD-30` (Option B Research Scope Pivot)
**Date:** 29 December 2026
**Owner decision:** **Option B selected and approved.** Qualified PCB/industrial domain experts are unavailable for manual human adjudication of VisA duplicate-candidate pairs, so the PCB human-adjudication requirement is removed from the active research roadmap.
**Pre-amendment baseline commit:** `5c8a3bc9c46bc28a2889c6d90b20c9b032f31721` (`main` == `origin/main`)
**Preserved S0 protocol tag:** `protocol-v0.9-pre-data` (annotated tag object `f64e66184af18bc60179e95278fa84b3fdbee47e`, peeled target `bee219ee021d26dfe0fa1236ebe1795b91919a16` — **unchanged**).
**Preserved protocols & artifacts:** `OD-26`, `OD-29`, `visa/adjudication_v3_identity_residual/`, all VisA / Process A / `Process B-dup` artifacts, and all TWIN pilot artifacts (**unchanged**).
**Eval-outcome exposure disclosure (per `03_REPRODUCIBILITY_AND_CHANGE_CONTROL.md` §7):** PatchCore pilot (`S11`) or confirmatory (`S12`) Eval outcomes visible: **NONE** (never executed). TWIN held-out test and VisA `1,602`-pair transfer pilot outcomes **were** already observed prior to this amendment (strictly outside PatchCore) and motivated documenting the transfer failure objectively; **no** new P8.3 descriptive/diagnostic outputs have been computed yet.

> **Authority scope:** This document governs the active **Option B (`P8.2`–`P8.6`)** research track. The original PatchCore adaptation protocol documents (`01_RESEARCH_PROTOCOL_DRAFT.md`, `02_ALGORITHM_SPECIFICATION.md`, `01_EVALUATION_AND_STATISTICS.md`, `01_DATASET_AND_INTEGRITY_PROTOCOL.md`, etc.) are **preserved unmodified** as paused specifications for optional future expert-assisted continuation (`S4`–`S14`).

---

## 1. Revised Project Title

> **AdaptiveVision: Evaluating Visual Retrieval and Cross-Domain Pair Verification Under Domain and Label-Semantic Shift**

---

## 2. Revised Problem Statement

Pre-partition duplicate auditing in industrial visual anomaly detection requires distinguishing repeated captures of one physical specimen from distinct physical units sharing a common manufacturing template. When qualified domain experts (in particular, PCB specialists) are unavailable to adjudicate candidate pairs manually, two automated approaches appear attractive:

1. **Unsupervised visual retrieval** using perceptual hashes (`pHash`/`dHash`) or frozen self-supervised global embeddings (`DINOv2-small` CLS cosine similarity).
2. **Supervised pair verification** trained on large external product-matching datasets such as TWIN (`glab-caltech/TWIN`, `561,569` pairs), whose labels represent **same product/model (SKU)** equivalence rather than **same physical specimen** identity.

Without physical-instance identity ground truth on VisA, neither approach can be evaluated for VisA duplicate-detection accuracy. This study therefore pivots to characterize **representation geometry and similarity-retrieval behavior** on VisA, **whether TWIN product-matching verification transfers reliably to VisA** under confounded domain shift and label-semantic shift, and **which candidate label-free diagnostic indicators** may flag unreliable cross-domain verifier predictions before deployment.

---

## 3. Revised Research Objectives

1. **Characterize retrieval representation geometry and similarity behavior on VisA (`10,821` images; finite population of `58,541,610` dependent unordered pairs)** by comparing classical perceptual hashes (`pHash`/`dHash`) with frozen `DINOv2-small` CLS cosine similarity across categories, cross-category boundaries, and legitimate `image_anno.csv` defect-label strata (strictly descriptive; **not** instance-identity accuracy).
2. **Audit and evaluate TWIN in-domain SKU pair verification** under leakage-safe, instance-group-disjoint splits (addressing self-loops, `pair_id` collisions, bridge-connected components, exact-byte-duplicate synthetic negatives, and graph-split prevalence shift).
3. **Evaluate TWIN-to-VisA transfer behavior** on the enriched `1,602`-pair `v3` candidate sample without supplying owner-only labels as model inputs, distinguishing score compression, abstention saturation, cross-model disagreement, cross-category rank inversion, and descriptive embedding-space shift measures.
4. **Formulate and examine candidate label-free warning indicators** that practitioners can compute prior to target-domain identity labeling, clearly separating *exploratory/candidate indicators observed in this single case study* from *generally validated diagnostic detectors*.
5. **Preserve full reproducibility and the paused `S0`–`S3` PatchCore baseline** with SHA-256 provenance, zero fabricated labels, and strict Git hygiene (no datasets, model weights, or descriptors in Git).

---

## 4. Research Questions, Hypotheses, and Scientific Distinctions

| RQ | Question | Hypotheses / Scope |
|---|---|---|
| **RQ1** | How do `DINOv2-small` visual representations behave for similarity-based retrieval in industrial inspection imagery? | **Descriptive geometry and similarity behavior only — NOT physical-instance retrieval accuracy.**<br>- **H1a (Cross-category separation):** At high cosine cutoffs (e.g., `>= 0.95`), `DINOv2-small` CLS cosine exhibits fewer cross-category collisions than perceptual hashes (`pHash`/`dHash`).<br>- **H1b (Category-dependent concentration):** Rigid/standardized-layout categories (e.g., PCBs, `candle`) exhibit higher similarity concentration, hubness, and candidate-volume skew than less standardized categories.<br>- **H1c (Defect-label collision exposure — descriptive risk only):** High-cosine within-category pairs include non-zero `normal`–`anomaly` pairs in rigid-template categories (`pcb2`), illustrating why high global similarity cannot trigger unverified auto-merging. |
| **RQ2** | Does supervised pair verification trained using TWIN product-matching labels transfer reliably to VisA? | **In-domain predictive evaluation (TWIN SKU labels only) + target transfer diagnostics (VisA, no identity GT).**<br>- **H2a (In-domain lift vs. screening inadequacy):** Under group-disjoint TWIN splits, symmetric `769-D` pair verifiers (`[\|u−v\|, u*v, u·v]`) trained on frozen `DINOv2-small` CLS descriptors outperform raw cosine in AUROC/AUPRC, yet still exhibit poor selective coverage/precision at high-precision screening thresholds (`>= 0.95` val precision).<br>- **H2b (Transfer failure under confounded shift):** On the enriched `1,602`-pair VisA `v3` candidate sample, the TWIN verifier fails to separate candidates reliably (score compression, abstention saturation, weak alignment with retrieval signals). **Attribution rule:** domain shift (consumer e-commerce vs. overhead industrial imagery) and label-semantic shift (same product SKU vs. same physical specimen) are **confounded** in this experiment; failure must **not** be attributed exclusively to either factor. |
| **RQ3** | What diagnostic indicators can identify unreliable cross-domain verifier predictions before deployment? | **Exploratory identification of *candidate* label-free warning indicators — general diagnostic effectiveness is NOT claimed to be already validated.**<br>- **H3a (Candidate label-free indicators):** Investigates whether **(i)** in-domain calibration tail error & abstention saturation, **(ii)** target-domain score compression & prediction/abstention saturation, **(iii)** cross-signal rank divergence (Spearman $\rho$ / `\|rank_gap\|` vs. raw cosine, `pHash`, `dHash`), **(iv)** cross-model disagreement (`cosine_platt` vs. `lr_sgd_769d` vs. `lr_lbfgs_769d` vs. `mlp_769d`), **(v)** cross-category rank inversion, and **(vi)** descriptive embedding-space shift statistics (MMD, Fréchet distance, isotropy/NN distance) co-occur with the observed transfer collapse.<br>- **H3b (Secondary defect-label sanity check — descriptive only):** Where coarse non-identity labels exist (VisA `normal`/`anomaly`), comparing score distributions across same-label vs. cross-label pairs serves solely as a directional sanity warning, never as identity validation. |

### Mandatory Scientific Distinctions (Refinements A–F)

- **A (RQ1 scope):** RQ1 characterizes **representation geometry and similarity behavior**, **not** physical-instance retrieval accuracy (precision, recall, false-merge, or false-split rates).
- **B (RQ3 status):** RQ3 investigates **candidate** label-free warning indicators. Their general diagnostic sensitivity/specificity across arbitrary model–dataset pairs is **not** yet validated by a single TWIN→VisA case study.
- **C (Confounded shift):** **Domain shift** and **label-semantic shift** are **confounded** in the existing TWIN-to-VisA experiment. Neither may be claimed as the sole or dominant cause of transfer failure.
- **D (Pair dependence):** The `58,541,610` unordered VisA pairs constitute a **finite population of dependent image pairs** sharing `10,821` image nodes. **Do not** apply naive i.i.d. pair-level standard errors, p-values, or confidence intervals. Report exact finite-population descriptors; any optional uncertainty statement must resample at the image/node level and state its conditional scope explicitly.
- **E (Packet sampling bias):** The `1,602`-pair `v3` packet (`1,440` decile-stratified pairs + `17` pairs `>= 0.995` + `163` cross-label pairs `>= 0.99`, deduplicated union) is an **enriched candidate sample**, **not** a representative random sample of all `58,541,610` VisA pairs. Packet-level statistics must never be presented as uniform VisA population rates.
- **F (Descriptive shift metrics):** MMD, Fréchet distance, cosine-distribution divergence, isotropy, and NN-distance-to-source-train are **descriptive shift measurements**, **not** sufficient proof of causal domain-shift effects on verifier accuracy.

---

## 5. Completed Empirical Foundations (External, Outside Git)

No datasets, images, model weights, descriptors, or prediction tables are stored in Git. Verified external artifacts under `$DATA_ROOT` include:

- **VisA acquisition & Process A (`S3`):** `VisA_20220922.tar` (`1,929,840,640` B, SHA-256 `2eb8690c...`; corroborated against third-party Anomalib reference, no official publisher SHA-256), `10,821` images (`9,621` normal, `1,200` anomaly: `916` single-label, `284` multi-label), `0` decode errors, `0` exact-byte/decoded-RGB duplicates, `12/12` categories using `image_anno.csv`, internal `LICENSE-DATASET` verified as CC BY 4.0.
- **Perceptual retrieval & `Process B-dup` (`S3`, `OD-26`):** `pHash`/`dHash` over all `58,541,610` pairs (`candle` collapses to Hamming `0` on `499,759 / 604,450` pairs); `facebook/dinov2-small` (`ed25f3a3...`, `Apache-2.0`) `10,821 × 384` FP32 CLS descriptors (`0` cross-category pairs `>= 0.95`; max cross-category `0.932582`; `6,376` pairs `>= 0.99` with `5,521` in `pcb2` and `161 / 163` cross-label `>= 0.99` in `pcb2`).
- **Blind adjudication package (`OD-29`, preserved unused):** `visa/adjudication_v3_identity_residual/` (`1,602` pairs, `14/14` QA checks passed; `33` exported batches in `owner_submission/input/` validated as `0 / 1,602` reviewed; no upload ZIP created).
- **TWIN supervised verifier pilot (completed):** Pinned to HF commit `a2cfea29d07b22d9577c398a8a2bf97b98ef2655` (`561,569` pairs, `22,157` referenced images, `36` categories, `515` exact-byte-duplicate synthetic groups, `128` self-loops, `pair_id` cross-file collisions). On leakage-safe group-disjoint test (`42,925` pairs, `203` clusters), `mlp_769d` achieved AUROC `0.6809` / AUPRC `0.5902` vs. raw cosine `0.5724` / `0.5143` (95% cluster-bootstrap `ΔAUROC [+0.0495, +0.1817]`, `ΔAUPRC [+0.0182, +0.1417]`), yet abstained on `99.78%` of TWIN test under `[0.0114, 0.9762)` (`0.7429` precision on `70` pairs predicted `same`). On the enriched `1,602`-pair VisA `v3` sample, `1,602 / 1,602` were predicted `same_product_pred` at val max-F1 (`0.1512`), `1,602 / 1,602` fell in `abstain_manual_review`, `prob ∈ [0.5935, 0.9611]` (`p05=0.8320`, `median=0.8955`), and Spearman $\rho$ vs. DINOv2 cosine was `0.1620` (`751 / 1,602` pairs `|rank_gap| >= 0.30`).

### TWIN Licensing Caution (`SRC-29`)

`glab-caltech/TWIN` declares **`MIT`** in Hugging Face API metadata (`tags: ["license:mit"]`, `cardData.license: "mit"`) and `README.md` YAML frontmatter (`license: mit`) at commit `a2cfea29d07b22d9577c398a8a2bf97b98ef2655`. However, **no standalone `LICENSE` file** is present in the repository (which contains only `.gitattributes`, `README.md`, `data/train-00000-of-00001.parquet`, and `images.zip`). Preserve this distinction pending primary-source verification; **do not** redistribute TWIN images or upload them to GitHub.

---

## 6. Explicit Excluded Claims

The Option B study must **never** claim or imply:

1. Any VisA physical-instance identity accuracy (precision, recall, F1, AUROC, AUPRC, false-merge rate, or false-split rate).
2. That `DINOv2-small`, `pHash`, `dHash`, or `OD-29` identity-grid residuals solve VisA duplicate detection or establish `must-link`/`cannot-link`.
3. That TWIN product-matching (SKU) labels are equivalent to physical-specimen identity.
4. That TWIN verifier predictions are VisA ground truth, pseudo-labels, or a substitute for expert adjudication.
5. That `100%` abstention on VisA proves verifier safety (it indicates non-usability for review reduction, not trustworthiness of rankings).
6. That VisA `normal`–`anomaly` cross-label pairs are universally impossible to originate from the same physical specimen (only that they carry opposing defect labels and cannot be identical unaltered captures).
7. That `N_eff`, `A_eff`, `OD-26` clusters, or `S4` splits have been verified or finalized.
8. Any conclusions about PatchCore memory adaptation, quarantine (`Arm D`), reviewer-noise robustness, `H2`, or `H4` (paused original study).
9. That candidate RQ3 warning indicators are generally validated diagnostic detectors across arbitrary models or datasets.
10. That domain shift *alone* or label-semantic shift *alone* caused the TWIN-to-VisA failure, or that MMD/Fréchet distance proves causal domain-shift effects.
11. Generalization beyond frozen `DINOv2-small` CLS representations, TWIN, and VisA's 12 categories, or first-ever novelty for hash collapse / shift metrics / abstention checks.

---

## 7. Limitations and Threats to Validity

| ID | Threat / Limitation | Impact & Required Treatment |
|---|---|---|
| **P8-TV-01** | No VisA physical-instance identity GT | Caps VisA conclusions at descriptive retrieval geometry, defect-label risk exposure, and label-free diagnostic behavior. |
| **P8-TV-02** | Confounded domain + label-semantic shift | Consumer-vs-industrial domain and SKU-vs-specimen semantics change simultaneously; avoid causal attribution to either alone. |
| **P8-TV-03** | Single frozen backbone / global CLS pooling | `DINOv2-small` (`384-D`) discards dense spatial correspondence; conclusions do not automatically generalize to `DINOv2-B/L`, local matchers, fine-tuned models, or VLMs. |
| **P8-TV-04** | TWIN graph-split prevalence shift | Positive rates differ across `train` (`0.2763`), `val` (`0.5113`), and `test` (`0.4314`) because cross-group negatives survive at rate $p^2$ vs. intra-group positives at $p$. Impacts raw `F1`, `AUPRC`, `ECE`, `Brier`, and precision-based thresholds; report prior-invariant metrics (`AUROC`, `TPR`/`FPR`, balanced accuracy) and prevalence-adjusted diagnostics. |
| **P8-TV-05** | TWIN curation & licensing quirks | `515` exact-byte duplicate synthetic groups, `1` bridge-joined `earbuds` component (`k=28`), `128` self-loops, `pair_id` collisions, single-class `misc` in test, `3,776` unreferenced zip entries; MIT declared in metadata only with no standalone `LICENSE` file. |
| **P8-TV-06** | Enriched `1,602`-pair `v3` sample bias | Oversamples `pcb2` and high-cosine/cross-label pairs relative to all `58,541,610` VisA pairs; never interpret packet summaries as uniform population rates. |
| **P8-TV-07** | Finite-population pair dependence | `58,541,610` VisA pairs share `10,821` image nodes (`1,602` pairs share `2,605` nodes). Naive i.i.d. pair SEs/CIs/p-values are invalid. |
| **P8-TV-08** | Descriptive-only shift statistics | MMD, Fréchet distance, isotropy, and NN distances quantify geometric difference descriptively without proving causal accuracy degradation. |
| **P8-TV-09** | Single case study for RQ3 indicators | Candidate warning indicators require external multi-dataset evaluation before general effectiveness claims can be made. |
| **P8-TV-10** | Unverified preprint status | `arXiv:2512.23592` (TWIN) is a preprint and not yet `full-PDF verified` (`SRC-29`); verify primary PDFs before final manuscript quantitative citations. |
| **P8-TV-11** | Repository visibility (`OD-22` / `TV-24`) | Remote GitHub repo is observed `PUBLIC`; zero datasets, weights, descriptors, or private logs may enter Git. |

---

## 8. Predeclared P8.3 Analysis Plan (Existing Artifacts Only)

> **Execution boundary:** P8.3 is **NOT** executed in P8.2. When P8.3 runs, it must perform **zero** new model training, **zero** new dataset/weight downloads, **zero** modification to existing VisA/B-dup/TWIN/`v3` artifacts, and **zero** clustering/`N_eff`/`A_eff`/`S4` work. All scripts execute deterministically on existing arrays and write strictly to `$DATA_ROOT/phase8_analysis/` (outside Git).

### 8.1 Analysis Modules, Metrics, and Inputs

| Module | RQ | Existing Read-Only Inputs | Predeclared Analyses & Exact Metrics |
|---|---|---|---|
| **A1 — Full-Population VisA Geometry & Retrieval Behavior** | RQ1 | `bdup_descriptors.npy`, `bdup_descriptor_index.jsonl`, `process_a_perceptual_hashes.jsonl`, `process_a_inventory.jsonl` | Exact full `10,821 × 10,821` finite-population (`58,541,610` unordered pairs): (1) per-category & taxonomy-group (`single`, `multi`, `pcb`) cosine quantiles (`p0, p05, p25, p50, p75, p90, p95, p99, p99.9, p100`); (2) NN@`k` (`k=1, 5, 10`) similarity decay; (3) high-similarity hubness/concentration (top-10% node degree share & Gini at `cos >= 0.95, 0.98, 0.99`); (4) cross-category max cosine & cutoff counts (`0.90`–`0.999`) vs. `pHash`/`dHash` (`0`–`10`); (5) exact within-category Spearman $\rho$ between `DINOv2` cosine, `-pHash`, and `-dHash` *(computed on full category populations where feasible, or deterministic seeded node-level subsample explicitly declared)*; (6) descriptive association with native canvas resolution & `l2_norm_raw`. |
| **A2 — VisA Defect-Label-Conditioned Exposure (Descriptive Risk Only)** | RQ1 | Same as A1 + `image_anno.csv` labels in `process_a_inventory.jsonl` | Exact within-category `normal–normal`, `normal–anomaly`, and `anomaly–anomaly` cosine & Hamming quantiles and counts above fixed reference cutoffs (`0.95, 0.97, 0.98, 0.99, 0.995`); single-label vs. multi-label anomaly breakdown; subtype-pair summary. Framed strictly as **risk exposure descriptors**, never identity error rates. |
| **A3 — `v3` Enriched Packet Representativeness Audit** | RQ1/RQ2 | `blind_review_manifest.jsonl`, `pair_provenance_private.jsonl` (read-only), A1 outputs | Compare the `1,602`-pair `v3` packet against the full `58,541,610`-pair finite population by category share, cosine decile share, and cross-label share; explicitly tabulate enrichment ratios (e.g., `pcb2` and `>= 0.99` oversampling). **Zero** extrapolation of packet verifier metrics to population rates without explicit caveats. |
| **A4 — TWIN In-Domain Diagnostics (Saved Predictions Only)** | RQ2 | `twin_splits.npz`, `sklearn_preds.npz`, `mlp_preds.npz`, `twin_dinov2_small_cls_fp32.npy`, `twin_evaluation_report.json` | (1) **Prevalence-shift sensitivity:** analytically re-weight `val`/`test` `ECE`, `Brier`, `F1`, and precision-threshold curves to `balanced (0.50)` and `train (0.2763)` priors alongside observed `val (0.5113)` / `test (0.4314)`; (2) **Post-hoc val-only temperature scaling** (1-scalar logit scaling fit strictly on `val` NLL, evaluated once on `test`) checking whether abstention saturation is calibration-driven or discriminability-driven *(no backbone/head retraining!)*; (3) **Hard-negative & component-size audit:** score quantiles by `pos_pos`, `pos_real_neg`, `pos_gen_neg`, exact-dup synthetic groups, and positive component size `k` (quartile bins); (4) **Per-category failure taxonomy:** tabulate `raw_cosine`, `lr_lbfgs_769d`, and `mlp_769d` AUROC/AUPRC alongside `n_pos`, `n_neg`, component count, and synthetic-negative fraction for all 35 two-class categories (highlighting reversals like `microphone`, `items_mixer`, `lantern`, `stool`, `items_mug`). |
| **A5 — Cross-Model VisA Transfer & Candidate Label-Free Diagnostics** | RQ2/RQ3 | `sklearn_preds.npz`, `mlp_preds.npz`, `twin_dinov2_small_cls_fp32.npy`, `bdup_descriptors.npy`, `pair_provenance_private.jsonl` (post-hoc descriptive only) | (1) Compare **all 4 saved probability models** (`cosine_platt`, `lr_sgd_769d`, `lr_lbfgs_769d`, `mlp_769d`) on the `1,602`-pair `v3` sample: range, IQR, skewness, `pred_same` saturation, abstention saturation, pairwise Spearman $\rho$, and cross-model disagreement (`\|p_MLP - p_LBFGS\|`, `\|p_MLP - p_SGD\|`); (2) **Cross-category rank-inversion audit** (per-category median cosine vs. median probability across all 4 models); (3) **Descriptive embedding-space shift** between TWIN (`22,157` CLS) and VisA (`10,821` CLS) using deterministic seeded subsamples if needed for quadratic kernels: mean cosine distance, covariance-trace / Fréchet distance (regularized if needed), mean singular-value anisotropy/effective rank, and **NN-distance of each VisA image to TWIN train embeddings** (strictly labeled *descriptive geometric shift*, **not** causal proof!); (4) **Read-only `OD-29` residual correlation:** Spearman $\rho$ between saved residual `mean`/`median` pixel stats and `DINOv2` cosine, `pHash`, `dHash`, and verifier probabilities across the `1,602` pairs. |
| **A6 — Candidate Diagnostic Summary Matrix & Reproducibility Audit** | RQ3 | Outputs of A1–A5 + existing `SHA256SUMS.txt` manifests | Compile the structured **candidate warning-indicator table** (indicator name, requires target identity GT? `no`, observed value on TWIN test vs. VisA `v3` sample, failure-mode signal, explicit caveats) without claiming general validation. Re-verify all existing VisA, `models/`, `v3`, and TWIN SHA-256 digests unchanged. |

### 8.2 Sampling Methodology & Statistical Treatment

1. **Finite-population exact computation first:** Where compute/memory allows (`10,821 × 10,821` cosine matrix = `468 MB` FP32, or processed in row blocks of `1,024` using `< 45 MB` RAM!), compute **exact** finite-population statistics over all `58,541,610` unordered VisA pairs rather than sampling.
2. **Dependent-pair constraint (Refinement D):** Report exact finite-population counts, quantiles, and proportions for VisA. **No** naive i.i.d. pair-level standard errors, hypothesis tests, or confidence intervals. For any optional uncertainty band in A1–A3, use **image/node-level deterministic bootstrap** (`PCG64`, master seed `20261229`, domain-separated SHA-256 sub-seeds per `03_REPRODUCIBILITY_AND_CHANGE_CONTROL.md` §2) and state conditional scope.
3. **Subsampling rule for $O(N^2)$ shift metrics (A5 MMD only):** If full-matrix RBF-kernel MMD exceeds safe 8 GiB RAM bounds, draw a deterministic stratified-by-dataset node subsample (e.g., `n = 2,000` images per domain, `5` independent `PCG64`-derived repeats) and report mean, min, and max across repeats alongside bandwidth selection rule (median pairwise heuristic — never tuned to maximize shift!).
4. **Enriched sample disclosure (Refinement E):** Every A3/A5 statistic computed on the `1,602`-pair `v3` packet must explicitly carry the label `"enriched v3 candidate sample (n=1,602; 2,605 unique images)"` and cite A3 enrichment ratios.
5. **Post-hoc firewall:** Defect-label diagnostics (A2 and `cross_label` checks in A5) must never be described as identity-ground-truth accuracy or used to fit/select any threshold or scalar (including A4 val-only temperature scaling, which touches **TWIN `val`** only).
6. **Memory / runtime safety:** Respect the MacBook Air M2 (`8 GiB` RAM, `< 25 GB` free disk hard stop); stream blocks in NumPy/SciPy without altering `.venv`, `.runtime/bdup-venv`, or `.runtime/twin-venv`.

### 8.3 Expected P8.3 External Artifacts (`$DATA_ROOT/phase8_analysis/`)

- `scripts/` — deterministic analysis scripts (read-only over existing `visa/`, `models/`, `twin/`).
- `manifests/analysis_manifest.json` — input hashes, package versions, seeds, block/subsample settings, runtime/RAM telemetry.
- `tables/` — JSON/CSV outputs for A1 (`visa_full_population_geometry.json`), A2 (`visa_defect_label_exposure.json`), A3 (`v3_packet_representativeness.json`), A4 (`twin_extended_diagnostics.json`), A5 (`cross_model_visa_transfer_and_shift.json`), and A6 (`candidate_warning_indicators.json`).
- `plots/` — publication-grade PNG/SVG figures (full-population cosine vs. Hamming heatmaps/CDFs, hubness & NN decay curves, `normal`/`anomaly` risk-exposure ridges, TWIN prevalence-adjusted reliability & temperature-scaling panels, 4-model VisA compression & disagreement grid, embedding-space NN/shift distributions, `OD-29` residual scatter).
- `SHA256SUMS.txt` — **separate** integrity manifest covering only `$DATA_ROOT/phase8_analysis/` (never mutating existing `visa/` or `twin/` checksum manifests!).

### 8.4 P8.3 Acceptance Gates & Stop Conditions

- **Pass criteria:**
  1. All input VisA, `models/`, `v3`, and TWIN SHA-256 digests verified identical before and after P8.3.
  2. Exact pair-count reconciliation (`58,541,610` unordered VisA pairs; `1,602` `v3` pairs; `42,925` TWIN test pairs; `36,707` TWIN val pairs).
  3. Zero new model training, zero new downloads, zero fabricated labels, zero naive i.i.d. pair SEs/p-values.
  4. Deterministic replay produces bit-identical JSON summaries (excluding wall-clock timestamps).
  5. Complete `$DATA_ROOT/phase8_analysis/SHA256SUMS.txt` passes `shasum -a 256 -c`.
  6. Zero datasets, images, weights, descriptors, or large output dumps committed to Git.
- **Stop conditions:** Any input hash mismatch, free disk `< 25 GB` decimal, unexpected label leakage into temperature scaling, or RAM pressure triggering swap instability.

---

## 9. Revised Milestone Roadmap (`P8.2`–`P8.6`)

| Phase | Scope & Deliverables | Dependencies | Status |
|---|---|---|---|
| **P8.1** | Research scope reassessment (design only) | Completed `S0`–`S3` + TWIN pilot | **Completed / Accepted** (basis for P8.2) |
| **P8.2** *(current)* | Controlled Option B pivot amendment (`OD-30`), decision register, roadmap, source register (`SRC-29`), document map, README, predeclared P8.3 plan, repo doc checksums | P8.1 acceptance | **Active / Complete on commit** |
| **P8.3** | Read-only existing-artifact analyses A1–A6 under `$DATA_ROOT/phase8_analysis/` | P8.2 | **Next (not started)** |
| **P8.4** | Independent quantitative audit: recompute headline numbers from saved artifacts, verify replay determinism, audit every claim against §4 (A–F) and §6 | P8.3 | Pending |
| **P8.5** | Final research report, figures, and primary-PDF verification pass (`arXiv:2512.23592`, VisA, DINOv2, calibration/selective-prediction refs) | P8.4 | Pending |
| **P8.6** | Reproducibility package, secret/data/license scan, `OD-22` visibility confirmation, separate final archive tag | P8.5 | Pending |

**Paused original track:** `S4`–`S14` remain **paused** (original `S0`–`S3` artifacts, `protocol-v0.9-pre-data`, `OD-26`, `OD-29`, and `adjudication_v3_identity_residual` preserved unmodified). **Optional future work:** if qualified PCB/industrial domain experts become available later, resume `v3` manual adjudication → `OD-26` calibration/clustering → `S4` (`protocol-v0.95-split-locked`) → `S5`–`S14`.

---

## 10. Controlled `P8.6` Addendum (`OD-31` — TWIN Construct, Literature Remediation & Closeout Synchronization, 29 December 2026)

> **Historical preservation:** Sections 1–9 above remain **verbatim unmodified** as the historical `P8.2` `OD-30` amendment (`6dcdcf796dc25f874368042dd69244a395e02fbe`). This addendum records the prospective **`OD-31`** synchronization following completed `P8.3`–`P8.5.1` and `P8.6` closeout. **`OD-26`, `OD-29`, and `protocol-v0.9-pre-data` remain unchanged.**

### 10.1 Revised Research Title (`OD-31`)
> **AdaptiveVision: Evaluating Visual Retrieval and Cross-Domain Pair Verification Under Domain and Construct-Operational Shift**

*(Replaces the `OD-30` shorthand `"Label-Semantic Shift"` prospectively across closeout documentation and the canonical `P8.5` manuscript.)*

### 10.2 Three-Level TWIN Construct Clarification (`ERR-P85-02`)
Direct inspection of `marsili2026twin_arxiv_2512.23592.pdf` (`arXiv:2512.23592v2`, 4 Feb 2026, 22 pp.; CVPR 2026 Highlight, pp. `17303–17315`, no confirmed DOI) and `train-00000-of-00001.parquet` (`561,569` rows) shows **TWIN must NOT be described as `"SKU-only"`, and must NOT be claimed to guarantee independently verified serial-level physical-unit identity**:
1. **Author-defined construct (§1 p. 2, §3.1 p. 3, §A.2 p. 14):** *"a set of images of the same physical object under varied viewpoints, lighting, and backgrounds"* (multi-color listings removed).
2. **Operational dataset construction (§B.1–B.4 pp. 15–16, Fig. 8/9 p. 17; §3.2 p. 4, §C.1–C.2 p. 18):** De-duplicated **Amazon product listings** and noisy customer review images, CLIP-shortlisted duplicate-listing merges, CLIP real hard negatives (`k ∈ [1×, 2×]`), DreamBooth synthetic negatives (`3–5` grounding images, generic category prompts, human validation), and binary GRPO outcome reward `R(y, ŷ) = 1{y = ŷ}` (no human rationales; optional SFT ablation uses `136K` Gemini-2.5-Flash explanations).
3. **Exact uniform Parquet prompt (`561,569 / 561,569` rows; Supp. `Figure 18` p. 21; `Figure 12` is `TWIN-Eval`):** `"Are these images of the same or identical products? For two products to be considered identical, minor changes such as those that can be explained context, backgrounds or photography conditions are allowed, but characteristic features of the product (color, shape, size, etc.) should remain consistent. For images with multiple products, compare only the primary product. Explain your reasoning and then conclude with a yes or no answer in <answer> tags as <answer>yes</answer> or <answer>no</answer>"` *(PDF Fig. 18 adds a trailing period; both contain `"explained context,"`).*
4. **Row-level identity & `1,836` vs. `1,212` unmapped gap:** `pair_id` encodes `{idx}_{supercategory}_{category}` only (`22,157` opaque 8-hex image names) — **zero ASIN/listing, reviewer, or serial/unit IDs** are released, so serial-level physical-unit identity cannot be independently verified. Independent Parquet union-find reconstructs `1,212` non-singleton positive components (`1,211` cliques + `1` incomplete `k=28, 202/378` bridge; `13,956` images), `2,913` real images only in `pos_real_neg.json`, and `5,288` synthetic images only in `pos_gen_neg.json` (`8,201` singletons). The **`1,836 − 1,212 = 624`** difference remains explicitly **unmapped**.

### 10.3 Revised Shift Framing, Limitations & Closeout Status
- **Confounded shift:** Visual/acquisition domain shift, operational construct differences, negative-source composition (incl. DreamBooth synthetics), and enriched `v3` sampling (`1,602` pairs; Component 3 label-informed) change simultaneously. Transfer failure for manual-review reduction (`100.00%` `mlp_769d` abstention on `v3`) must **not** be attributed to any single cause.
- **Primary literature & licensing:** `25` bibliography entries (`19` `FULL-PDF` across `21` local PDFs; `1` `LIVE` HTML `krawetz2013dhash`; `5` `UNVERIFIED` paywalled/403). `marsili2026twin` omits DOI (none invented); `oquab2024dinov2` cites OpenReview `a68SUt6zFt`. Three-surface TWIN license note retained: HF dataset `MIT` metadata only (no standalone `LICENSE` file); GitHub code `license: None` (no `LICENSE`); checkpoints separate (`CC-BY-NC-4.0` noted on checkpoint card).
- **Completion status (`P8.6`):** `P8.2` Complete; `P8.3` (`A1`–`A6`) Complete (`A1_audit`: `PASS`; `A2_audit`–`A5_audit`: `PASS WITH CAVEATS`); `P8.4` `PASS WITH CAVEATS`; `P8.5` Complete (`ERR-P85-01` & `ERR-P85-02`); `P8.5.1` `PASS WITH CAVEATS` (`DISC-01`–`DISC-05` reconciled in `P8.6`); `P8.6` Closeout Complete on commit. **VisA physical-instance identity evaluation was NOT completed; no validated automatic identity-deduplication system exists.** Implementation is a separate future project track. Closeout release tag & `OD-22` visibility remain separately gated.
