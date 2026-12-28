# AdaptiveVision — Comprehensive Integrated Project Re-Planning and Architecture Review

> **DRAFT FOR INDEPENDENT REVIEW — NOT OWNER-APPROVED — NOT THE AUTHORITATIVE IMPLEMENTATION PLAN.**
>
> - **Original review baseline commit:** `10389a93245d4b5190382cb4bd3ef12e6d93b8fe` (`main`, `docs: reconcile owner decisions and quarantine audit`, 2026-12-28 02:49:47 +0530).
> - **Audit-revision baseline commit:** `9439a54591c7638461d2aefbf26c88a66264e5ae` (`main`, `docs: publish draft integrated master plan review for audit`, 2026-12-28 03:04:27 +0530).
> - **Revision scope (28 December 2026):** Incorporates the nine independent ChatGPT audit corrections on commit `9439a54591c7638461d2aefbf26c88a66264e5ae`: (1) acyclic `S3`–`S6` dependency graph via an independent pre-partition descriptor pass; (2) full dynamic-memory (`M_dyn`) scoring cost model; (3) exact, non-approximated batched Eval & Pixel AP procedure; (4) corrected right-censoring phrasing; (5) hardened G3 anti-freeze definition; (6) corrected per-Fit workload arithmetic (`120S` / `5S` / `125S` / `+40S` / `+80S` / `240S` / `245S`); (7) corrected and expanded primary-source literature matrix; (8) staged protocol versioning & freeze boundaries; and (9) canonical `entry_id` SHA-256 serialization, duplicate-ID/tie tests, same-specimen vs shared-template distinction, complete-linkage calibration/tie-break, `tau_patch <= 0` handling in `OD-03`, and unresolved `M_dyn` deduplication status.
> - **Authority boundary:** This document consolidates previous planning and review work for independent ChatGPT and project-owner inspection. It does **not** replace existing authoritative protocol, architecture, decision-register, or roadmap documents.
> - **Governance status:** It does **not** freeze the protocol, and it does **not** authorize `S0`, `S1`, code implementation, package installation, dataset acquisition, or experiments.
> - **Proposed roadmap status:** The proposed `S0`–`S14` roadmap inside this review is a draft proposal only and is **not** approved.

> [!IMPORTANT]
> **Original Review Metadata (Baseline Inspected at `10389a93245d4b5190382cb4bd3ef12e6d93b8fe` and `9439a54591c7638461d2aefbf26c88a66264e5ae`)**
> - **Repository:** `https://github.com/divyd162-debug/adaptivevision`
> - **Parent History:** `38bd567df03803084d0e92fcf3944e05a86ce8f8` → `7631ed7cd59928b96dc8b7ad518794128c15e1dd` → `10389a93245d4b5190382cb4bd3ef12e6d93b8fe` → `9439a54591c7638461d2aefbf26c88a66264e5ae`.
> - **Baseline Integrity:** All 24 tracked authoritative files (2,037 lines) were inspected at `10389a9`; `25/25` entries in [SHA256SUMS.txt](../../SHA256SUMS.txt) passed at `9439a54`.
> - **Scope Honored:** Zero authoritative research, architecture, governance, validation, or implementation documents modified; zero source code, packages, environments, datasets, inference runs, or benchmarks created.

## Evidence Labeling Legend

Every material claim below carries one or more explicit status tags:

- **`VERIFIED FROM CURRENT DOCUMENTATION`** — directly verified against the repository at commit `10389a93245d4b5190382cb4bd3ef12e6d93b8fe` (and draft `9439a54591c7638461d2aefbf26c88a66264e5ae` where noted).
- **`VERIFIED FROM PRIMARY/PUBLISHER METADATA`** — corroborated directly against publisher/arXiv/PMLR/official-repository records checked on 28 December 2026 (full PDF-level verification still required in `S0` where indicated).
- **`THEORETICAL REASONING`** — derived analytically from formulas, probability, IEEE-754 arithmetic, or algorithm structure; not empirically measured on VisA.
- **`REQUIRES DATASET AUDIT`** — cannot be resolved until VisA is legally acquired and inventoried/deduplicated.
- **`REQUIRES HARDWARE MEASUREMENT`** — cannot be claimed verified until measured on the target MacBook Air M2 (8 GB / 256 GB).
- **`REQUIRES PILOT EVIDENCE`** — requires running the disjoint two-category pilot.
- **`OWNER DECISION`** — requires explicit owner authorization/choice before proceeding.

---

## 1. Executive Verdict on Overall Project Viability

**Verdict: CONDITIONAL GO — Scientifically meaningful, structurally coherent, dependency-valid (after resolving the `S3`–`S6` cycle), and conditionally feasible on the target MacBook Air M2 *if and only if* pre-data specs, dynamic-memory (`M_dyn`) compute timing, literature verification, exact bounded-RAM Pixel AP, and `B=30 / m=2` exposure/anti-freeze governance are resolved before execution.**

| Dimension | Rating | Core Justification | Label |
|---|---|---|---|
| **Research Question & Validity** | **Strong (narrowed)** | Realistic observable alarm-driven FIFO queue + asymmetric D→N feedback + patch-level quarantine is a crisp, defensible empirical question that avoids overclaiming novelty over Abbas et al. (2026). | `VERIFIED FROM CURRENT DOCUMENTATION` |
| **Dependency & Architecture Validity** | **Valid after cycle fix** | Original draft coupled `S3` deep-feature duplicate retrieval to `S6` PatchCore extraction (`S3 → S4 → S6 → S3`). Fixed here by isolating an **independent pre-partition global-descriptor pass (`Process B-dup`)** strictly inside `S3`, keeping full PatchCore extraction in `S6` strictly downstream of locked `S4` manifests. | `THEORETICAL REASONING` |
| **Algorithmic Soundness (Quarantine)** | **Sound state machine; starvation & exposure risk** | `Qmax=450`, `Kmax=900`, immediate support-patch disposal, and canonical 11-step matching are mathematically consistent (`VERIFIED`). However, when `B_used=30, TTL=15`, `15` of the `30` possible creation-step positions (`r0 ∈ [16, 30]`, max capacity `450` entries) have shortened horizons `E(r0) ≤ 14` (actual right-censored fraction depends on the observed creation-step distribution), and illustrative D→N expectations (`~2.25` at 15%, `~4.5` at 30%) risk both **normal-adaptation starvation** and **low defect-corroboration exposure**. | `THEORETICAL REASONING` |
| **Literature / Novelty Safety** | **Much sharper; primary-PDF check remains for `S0`** | Abbas et al. (2026), **CLEANCON** (in *What Remains Normal?*, arXiv:2608.23299), SoftPatch (NeurIPS 2022), SoftPatch+ (*Pattern Recognition* May 2025), InReaCh (ICCV 2023), Online-InReaCh (ECCV 2024), MeDS (ICML 2026, PMLR 306), DMAD (arXiv:2403.12362), and GLAD (ECCV 2024, arXiv:2406.07487; `Online-GLAD` citation still unverified) are now precisely separated by venue, setting, and overlap type. Full-PDF table verification remains an `S0` task. | `VERIFIED FROM PRIMARY/PUBLISHER METADATA` + `S0` PDF check |
| **Technical Specification Completeness** | **Not ready to freeze** | Missing canonical specs for: `common-queue` reference queue generation, `OD-01` vs `OD-02` closure mismatch, `OD-03` fallback (incl. `tau_patch <= 0` guard), `OD-18` descriptor/threshold calibration/complete-linkage tie-break, canonical SHA-256 `entry_id` serialization, `M_dyn` deduplication disposition (kept **unresolved**), bootstrap aggregation order / `B_boot`, exact Pixel AP algorithm, ROC tie-rule inconsistency (`>` vs `>=`), 3-tuple promotion labels `(origin; s1, s2)`, and unified roadmap numbering. | `VERIFIED FROM CURRENT DOCUMENTATION` |
| **Hardware & Compute Feasibility (M2 / 8 GB / 256 GB)** | **Conditionally feasible; `M_dyn` BLAS matmul is the real compute bottleneck** | Full in-RAM category loading (~4.6 GiB) risks swap/OOM, and persisting Eval pixel maps across `1,225–2,450` total runs (`S=5` or `10`, 1 Fit, core + OFAT) would blow past 256 GB SSD limits. **Even with `d2_M0` caching**, repeated dynamic-memory distance queries `d2(p, M_dyn)` dominate compute — worst-case upper bounds reach **hundreds of TMACs** across `240S` adaptive runs (`1,040.4 TMACs` loose Stream + `780.3 TMACs` Eval at `S=10`, 1 Fit, `224×336`, `|M_dyn|=900`, before lossless union-of-`M_dyn` deduplication). **Must be measured in `S9` before locking `S` (`OD-14`) / `Fit-40` (`OD-13`).** | `THEORETICAL REASONING` / `REQUIRES HARDWARE MEASUREMENT` |
| **Reproducibility & Governance** | **Above average; needs staged freeze versioning** | Clean Git discipline, decision register, provenance rules, Eval firewall, and 16 synthetic edge cases. Protocol freeze must be **staged** (`v0.9-pre-data` → `v0.95-split-locked` → `v1.0-pilot-ready` → `v1.0-confirmatory-frozen`), NOT claimed fully frozen in `S0` while data-dependent ODs remain open. | `VERIFIED FROM CURRENT DOCUMENTATION` |

### Critical Blockers Before Pre-Data Lock (`S0`) and Execution
1. **Verify full primary PDFs** of the corrected literature matrix (especially **CLEANCON** arXiv:2608.23299 v2, **Abbas et al.** arXiv:2608.17775 v1+, **Online-InReaCh** ECCV 2024, **MeDS** ICML 2026 PMLR 306, and any source literally named `Online-GLAD`) before locking novelty boundaries.
2. **Pre-specify unresolved protocol mechanics:** `common-queue` reference sequence (Frozen Arm A recommended), canonical SHA-256 `entry_id` serialization, `OD-03` fallback **including `tau_patch <= 0` invalid-fallback guard**, `OD-18` pre-partition descriptor + threshold calibration + deterministic complete-linkage tie-break, `M_dyn` deduplication (**unresolved owner decision**), ROC strict-`>` consistency, 3-tuple promotion labels `(origin; s1, s2)`, exact Pixel AP tie-grouped algorithm, and bootstrap aggregation order / `B_boot`.
3. **Close G3 anti-freeze loophole & address `B=30 / TTL=15 / m=2` exposure:** Harden G3 definitions (originating-image vs discarded supporting-image semantics, co-joint absolute floor + relative ratio, zero-denominator rules, common-queue mechanistic check) and decide whether `m=1` joins the core reporting/budget plan (`+40S`) and whether any larger-`B` diagnostic is pre-registered *before* pilot outcomes.
4. **Adopt staged protocol versioning** (`v0.9-pre-data` in `S0`, NOT full freeze until dataset-dependent `OD-08/11/19` and hardware-dependent `OD-13/14/15` are resolved through prespecified procedures).
5. **Measure real Mac M2 resources & `M_dyn` compute throughput** (full Stream + batched Eval including dynamic queries and exact bounded-RAM Pixel AP) in `S1`/`S6`/`S9` before locking `S` and `Fit-40`.

---

## 2. Reconstructed Research Objective and Scope

From [01_PROJECT_CHARTER.md](../01_PROJECT_CHARTER.md), [01_RESEARCH_PROTOCOL_DRAFT.md](../research/01_RESEARCH_PROTOCOL_DRAFT.md), and [02_ALGORITHM_SPECIFICATION.md](../architecture/02_ALGORITHM_SPECIFICATION.md) (`VERIFIED FROM CURRENT DOCUMENTATION`):

| Element | Reconstruction |
|---|---|
| **Industrial problem** | Deployed visual anomaly detectors raise false alarms on rare legitimate normal appearances. Operators review alarms and may approve false-alarm patterns so the detector adapts without full retraining — but operators also make asymmetric inspection mistakes, occasionally passing a defective item as "normal." |
| **Research motivation** | Understand the safety–adaptation trade-off when human-reviewed alarm streams directly update a non-parametric normal memory bank without gradient retraining. |
| **Failure mechanism** | A defective image alarms (`s_t(x) > τ₀`), is mislabelled **Normal** (D→N error), and contributes novel defect-associated patch embeddings into `M_dyn`. Future similar defects match those poisoned entries with low AN-1 squared-L2 distance, lowering anomaly scores and degrading held-out detection/localization. |
| **Why frozen PatchCore-style baseline** | Training-free, non-parametric memory bank with deterministic nearest-neighbour lookup directly maps admitted vectors to local score suppression without confounding gradient dynamics, optimizer state, or catastrophic forgetting of backbone weights. Operational small-bank setting (`N_fit = 20` primary; `40` sensitivity) leaves headroom for legitimate normal adaptation while keeping `|M0|` modest. |
| **Simulated feedback errors** | Asymmetric image-level noise applied *only* to reviewed alarms: `η_D→N = P(label=N | true=D)` and `η_N→D = P(label=D | true=N)`. Main grid: `(0,0)`, `(0,10)`, `(15,10)`, `(30,10)` %. Pilot-only positive control: `(100,10)` %. |
| **Why normal-memory adaptation can harm** | Append-only memory lowers anomaly scores monotonically (`d²(p, M_t) ≤ d²(p, M0)`). One poisoned patch can mask *any* future test patch near it under AN-1 max-patch scoring — unless another defect region elsewhere on the image remains far from `M_t`. |
| **What quarantine changes** | Holds `gated_top30` candidate vectors outside `M_dyn` for up to `TTL=15` subsequent reviewed alarms and promotes the *original* FP32 vector only if `m` additional distinct deduplication-defined source clusters supply a matching `gated_top30` patch within `ε_corr` (`m=2` primary; `m=1` sensitivity). |
| **Four experimental arms** | **A (Frozen):** `M_dyn = ∅`. **B (Ungated immediate):** append `top30` M0-ranked patches on reviewer-N. **C (Novelty-gated immediate):** append `gated_top30` (`d²(p, M0) > τ_patch`) on reviewer-N. **D (Novelty-gated quarantine):** match/hold `gated_top30`; promote original vector on `m` distinct cluster votes within `TTL=15`; discard consumed support patches immediately. |
| **Central hypotheses** | **H1:** Increasing `η_D→N` from 0%→30% at `η_N→D=10%` under Arm B reduces held-out AUROC (`Π(η) = AUROC_B(η,10) − AUROC_B(0,10) < 0`). **H2:** Closed-loop `D − B` AUROC at `(30,10)` > 0 subject to anti-freeze. **H3:** Diagnostic `D − C` contrast (never pure quarantine effect in closed-loop). **H4:** Clean-feedback `(0,0)` utility — D retains non-degenerate adaptation without materially underperforming frozen A. |
| **Intended empirical contribution** | Quantifying false-normal poisoning and a deterministic patch-level quarantine policy trade-off under a *strictly observable FIFO alarm queue* (zero ground-truth queue selection), with rigorous separation of operational closed-loop vs diagnostic common-queue contrasts and transparent telemetry (including negative/starvation outcomes). |
| **Explicit NON-goals** | No backbone training/fine-tuning; no production factory deployment; no claim of universal HITL safety; no guarantee that `m=2` prevents false promotion or proves statistical independence; no claim that HITL PatchCore, cold-start banks, or novelty gating are new; no mandatory MVTec AD2 / RoboCook-TAD / ShiftBench; no web UI before core research finishes; no Eval-driven tuning. |

### Alignment Assessment: Research Question vs Algorithm vs Metrics vs Claims (`THEORETICAL REASONING`)

1. **Good alignment:** Image-level AUROC (primary) + Pixel AP (secondary) + fixed-`τ₀` FPR/TPR + on/off-mask proxy admission counts directly measure whether poisoned patches shift defect rankings and localization. Keeping `M0` immutable and backbone frozen isolates memory dynamics cleanly.
2. **Mismatch #1 — Small-bank realism vs `10%` coreset:** Operational `N_fit = 20` is clearly labelled operational (not an unproven "coverage-limited" claim). If `Fit = 20` already yields near-ceiling baseline AUROC (e.g., `≥ 0.98`) on a VisA category, poisoning headroom may be asymmetric while clean-adaptation headroom (`H4`) may be negligible. Baseline `M0` headroom should be reported transparently without swapping confirmatory categories.
3. **Mismatch #2 — AN-1 vs multi-defect robustness:** Under max-patch scoring `max_i d²(p_i, M_t)`, poisoning *one* defect subtype can still leave multi-patch/multi-defect images detected via secondary anomalous patches — making **image AUROC** less sensitive to partial poisoning than **Pixel AP** or subtype-specific recall. Reporting Pixel AP and subtype-stratified diagnostics alongside primary image AUROC is essential.
4. **Mismatch #3 — `B=30` & `m=2` vs mechanism visibility (H2):** Under illustrative expectations (`E[D→N] ≈ 4.5` at `(30%, 10%)` over the entire 30-review run; see §4.E), Arm D may beat Arm B simply by admitting almost nothing — or Arm B may barely degrade — making `D − B` uninterpretable without hardened anti-freeze + realized-dose reporting.

---

## 3. Literature and Novelty Assessment

Based on [02_LITERATURE_POSITIONING.md](../research/02_LITERATURE_POSITIONING.md), [04_SOURCE_REGISTER.md](../governance/04_SOURCE_REGISTER.md) (`VERIFIED FROM CURRENT DOCUMENTATION`), and primary publisher/arXiv/PMLR/official-repository checks performed on 28 December 2026 (`VERIFIED FROM PRIMARY/PUBLISHER METADATA`). **No bibliographic details are invented; unverified fields are explicitly flagged.**

### 3.1 Novelty Separation

| Category | Items | Evidence Basis |
|---|---|---|
| **1. Already established in literature** | • **PatchCore** (Roth et al., 2021, arXiv:2106.08265; `amazon-science/patchcore-inspection`).<br>• **HITL training-free PatchCore memory correction, novelty-gated insertion & cold-start banks**: Abbas, Abbas & Adhikari (2026), arXiv:2608.17775 (median pool-normal novelty gate; 10/20-sample cold start; 30 standard / 90 cold-start rounds; **ground-truth disagreement/error pool**; **perfect simulated feedback**).<br>• **Noisy training data / patch-level denoising & softened memory boundaries**: *SoftPatch* (NeurIPS 2022) and *SoftPatch+* (*Pattern Recognition* Vol. 161, May 2025).<br>• **Near-defect normal patches & out-of-bag cross-image support gating**: **CLEANCON** method in Chae, Wang & Qin (2026), *What Remains Normal? Clean Images Miss Useful Near-Defect Normal Patches for Anomaly Detection* (arXiv:2608.23299 v2, 18 Sep 2026).<br>• **Inter-realization patch association & online TTL-based nominal streaming**: *InReaCh* (ICCV 2023) and *Online-InReaCh* (ECCV 2024).<br>• **Subsampled memory-ensemble distillation for noisy AD**: *MeDS* (ICML 2026, PMLR Vol. 306, arXiv:2605.26676).<br>• **Semi-supervised dual normal/abnormal memory bank**: *DMAD* (arXiv:2403.12362, Mar 2024). | `SRC-02`–`05`, `SRC-09`–`10` + primary publisher/arXiv/PMLR records (§3.2). |
| **2. What AdaptiveVision reuses** | • Frozen WRN50-2 (`IMAGENET1K_V1`), `layer2+layer3`, `patchsize=3`, `stride=1`, 1024-D embeddings, 10% approximate greedy coreset, Gaussian `σ=4` map smoothing.<br>• VisA dataset (AWS Open Data / Spot-Diff, CC BY 4.0) — public registry totals 10,821 images (9,621 normal, 1,200 anomaly) across 12 classes.<br>• Standard image AUROC/AP, Pixel AP, cluster bootstrap. | `VERIFIED FROM CURRENT DOCUMENTATION` |
| **3. What AdaptiveVision changes** | • **Scoring/index:** AN-1, squared-L2, chunked exact FP32 search without FAISS (vs Abbas et al.'s `scikit-learn` `ball_tree` 9-NN).<br>• **Queue constraint:** Strictly observable FIFO alarm-only queue with `B=30` immediate sequential reviews (`OD-23`) — zero ground-truth error-pool selection.<br>• **Feedback model:** Explicit asymmetric image-level reviewer errors (`η_D→N`, `η_N→D`) instead of perfect simulated oracle feedback.<br>• **Novelty gate threshold:** `q=0.80` `method="higher"` on disjoint normal `Cal` (vs Abbas et al.'s median pool-normal distance).<br>• **Admission control:** Patch-level deterministic quarantine (`m=2`, `TTL=15`, `ε_corr` normal-only Cal heuristic, immediate support-patch disposal, distinct deduplication-defined cluster corroboration).<br>• **Custom VisA canvas:** Aspect-ratio-preserving no-padding short-side-224, long-side multiple of 16 (non-canonical vs PatchCore `256→224` center-crop). | `VERIFIED FROM CURRENT DOCUMENTATION` |
| **4. Plausible empirical contribution** | Empirical quantification of **whether asymmetric false-normal reviewer errors under a strictly observable alarm-driven FIFO queue measurably poison a frozen PatchCore bank**, and **how delayed patch-level cross-cluster quarantine trades off contamination reduction against starvation/utility loss** relative to ungated and novelty-gated immediate admission — including honest reporting of common-queue vs closed-loop identifiability gaps and negative/starvation outcomes. | Safe framing ([02_LITERATURE_POSITIONING.md](../research/02_LITERATURE_POSITIONING.md) §5) |
| **5. CANNOT be called novel without stronger search** | • "First" HITL PatchCore / training-free memory update / cold-start editing / novelty gate.<br>• "First" cross-image patch corroboration or support filtering (directly overlaps **CLEANCON**, **InReaCh**, **Online-InReaCh**!).<br>• "First" observation that aggressive cleaning / clean-only filtering misses useful normal patches or harms Pixel AP (**CLEANCON** directly studies this!).<br>• "First" noisy-data / contaminated-memory AD study (**SoftPatch / SoftPatch+ / MeDS / InReaCh**).<br>• "Guarantee" against false promotion or memory poisoning. | `VERIFIED FROM PRIMARY/PUBLISHER METADATA` |

### 3.2 Structured Primary-Source Literature Matrix (Checked 28 December 2026)

| Paper / Method & Exact Citation | Research Question | Data & Eval Setting | Memory / Adaptation Method | Feedback / Noise Model | Overlap With AdaptiveVision | Material Differences | Relationship | Verification Status |
|---|---|---|---|---|---|---|---|---|
| **Abbas et al. (2026)** — *Training-Free Human-in-the-Loop Anomaly Detection via Memory Bank Correction* — Ayusha Abbas, Saram Abbas, Kabita Adhikari. [arXiv:2608.17775](https://arxiv.org/abs/2608.17775) (`v1`, 18 Aug 2026, `cs.LG`); HTML [arxiv.org/html/2608.17775](https://arxiv.org/html/2608.17775) *(preprint; verify latest version in `S0`)* | Can a domain expert directly edit a frozen PatchCore memory bank without retraining or original training data to fix errors on scarce-data lines? | MVTec AD (per `SRC-05`/`10` & search); 30% held-out test split; standard **30 rounds** (`R=30`) and cold-start (`k=10/20` golden samples, **90-round** budget; `78`/`156` initial patches per `SRC-10`); 90th-percentile threshold `τ`. | Direct training-free PatchCore memory-bank editing; median pool-normal novelty gate; `scikit-learn` `NearestNeighbors(algorithm='ball_tree')`, 9-NN distance (`SRC-10`). | **Ground-truth disagreement/error pool** (FP/FN errors identified against GT labels) + **perfect simulated feedback** (live expert mislabelling noted as future work per `SRC-10`). | Frozen PatchCore editing, training-free expansion, novelty gating, cold-start (`k=10/20`) small initial banks, held-out eval. | **Pool & noise:** GT error pool + perfect feedback vs AV's alarm-only FIFO queue + asymmetric `(η_D→N, η_N→D)` noise; **budget:** 30/90 vs AV's fixed `B=30`; **gate:** median vs `q=0.80`; **NN:** 9-NN ball-tree vs AN-1 exact sq-L2; **no quarantine**. | **Directly competing / closest prior work** | Abstract + snippet corroborated; full-PDF check of `v1`/`v2+` & exact coreset ratio still required in `S0`. |
| **CLEANCON** *(method)* in **Chae, Wang & Qin (2026)** — *What Remains Normal? Clean Images Miss Useful Near-Defect Normal Patches for Anomaly Detection* — Joongwon Chae, Runming Wang, Peiwu Qin. [arXiv:2608.23299](https://arxiv.org/abs/2608.23299) (`v1` 24 Aug 2026; **`v2` 18 Sep 2026**; OpenReview record exists — verify venue in `S0`) | Are clean defect-free training images sufficient to cover normal near-defect patches needed at test time? | Industrial AD (incl. MVTec AD Pixel AP; verify VisA/other datasets in `S0`). | Evaluates candidate patch/image admission and out-of-bag cross-image support gating (**CLEANCON**) regulating memory contamination and eligibility from clean + defect-containing images. | Offline training-pool contamination / candidate eligibility (NOT an online human-feedback alarm queue). Verify exact noise protocol in `S0` PDF. | Cross-image support gating for memory-based AD; explicitly challenges naive "cleaner memory = better Pixel AP" assumption. | **Offline** pool filtering vs AV's **online FIFO alarm stream**; **no human reviewer error rates `(η_D→N, η_N→D)`**; includes near-defect normal patches from defective images rather than image-level reviewer labels. | **Directly competing (mechanism overlap: cross-image support gating)** | `v1`/`v2` dates & authors verified; exact CLEANCON equations, VisA results & venue check required in `S0`. |
| **SoftPatch** — *SoftPatch: Unsupervised Anomaly Detection with Noisy Data* — Xi Jiang, Jianlin Liu, Jinbao Wang, Qiang Nie, Kai Wu, Yong Liu, Chengjie Wang, Feng Zheng. **NeurIPS 2022** (Main Conference); [arXiv:2403.14233](https://arxiv.org/abs/2403.14233) (posted Mar 2024; DOI: `10.48550/arXiv.2403.14233`) | How to perform unsupervised PatchCore-style AD when the training set contains unlabeled noisy/defective samples? | Offline noisy training sets (verify exact benchmark ratios in `S0` PDF). | Patch-level denoising via outlier scores (e.g., LOF/distance) prior to coreset construction; stores outlier scores to *soften* memory boundary. | Unlabeled static dataset contamination (no human reviewer loop, no sequential alarm queue). | Patch-level robustness of PatchCore memory banks to defective patches admitted as nominal. | **Offline batch denoising** over full pool vs AV's **sequential online admission under noisy HITL**; softens distances instead of delayed quarantine + binary promotion. | **Adjacent (memory-robustness baseline family)** | Venue, authors, arXiv ID & DOI verified; full-PDF check of VisA/ratio details in `S0`. |
| **SoftPatch+** — *SoftPatch+: Fully unsupervised anomaly classification and segmentation* — Chengjie Wang, Xi Jiang, Bin-Bin Gao, Zhenye Gan, Yong Liu, Feng Zheng, Lizhuang Ma. ***Pattern Recognition*, Vol. 161, Article 111295, May 2025**; DOI: `10.1016/j.patcog.2024.111295`; [arXiv:2412.20870](https://arxiv.org/abs/2412.20870) (DOI: `10.48550/arXiv.2412.20870`) | Extended journal formulation of fully unsupervised AD/segmentation under severe training contamination. | MVTec AD, VisA, BTAD; severe noise ratios (e.g., 10–40%; verify exact table in `S0`). | Extended patch-level outlier weighting/denoising over memory-bank coreset construction. | Static unlabeled training contamination (no online HITL reviewer). | Evaluates PatchCore-lineage patch memory under contamination on VisA. | Offline batch uncurated training vs AV's online FIFO alarm-driven human review with `B=30` and quarantine. | **Adjacent (journal extension of SoftPatch)** | Journal Vol/Article/May 2025/DOI/arXiv verified; exact VisA numbers check in `S0`. |
| **InReaCh** — *Inter-Realization Channels: Unsupervised Anomaly Detection Beyond One-Class Classification* — Declan McIntosh, Alexandra Branzan Albu. **ICCV 2023**; code: [DeclanMcIntosh/InReaCh](https://github.com/DeclanMcIntosh/InReaCh) *(pin exact CVF OpenAccess URL/DOI in `S0`)* | Can nominal patches be extracted from uncurated datasets containing anomalies without one-class clean curation? | Offline uncurated training datasets (up to ~40% anomalies; verify exact datasets in `S0`). | Forms mutual nearest-neighbour patch channels across distinct image realizations ("high span, low spread"); anomalies fail to form consistent channels. | Unlabeled uncurated batch (no human reviewer or feedback error model). | **Core concept overlap:** requiring recurring cross-image patch correspondence across distinct realizations to accept nominal patches! | Offline global channel building over whole dataset vs AV's online causal `TTL=15` FIFO quarantine with reviewer labels and immediate support-patch disposal. | **Directly competing (concept: cross-image corroboration)** | ICCV 2023 venue/authors/repo verified; exact CVF PDF URL & VisA results to pin in `S0`. |
| **Online-InReaCh** — *Unsupervised, Online and On-The-Fly Anomaly Detection for Non-Stationary Image Distributions* — Declan McIntosh. **ECCV 2024** (Springer LNCS); code: [DeclanMcIntosh/Online_InReaCh](https://github.com/DeclanMcIntosh/Online_InReaCh) *(note: confirm co-authors/ECVA/arXiv URL in `S0`)* | How to detect and localize anomalies online, on-the-fly, in non-stationary streams without static clean training data? | Streaming MVTec AD (mixed anomaly stream; reports 0.936 image / 0.961 pixel AUROC in snippet — verify exact split/stream protocol in `S0`). | Online dynamic nominal patch model updated per frame using cross-realization association + **TTL-based purging of stale patches**. | **Fully unsupervised** stream (zero human feedback; anomalies enter stream unlabeled). | **High overlap:** online streaming memory updates + cross-image patch corroboration + **TTL** mechanics! | Fully unsupervised non-stationary drift adaptation (purges stale patches, single-frame adaptation) vs AV's frozen-`M0` + append-only `M_dyn` + human-in-the-loop asymmetric review noise. | **Directly competing (online streaming + corroboration + TTL)** | ECCV 2024 venue/author/repo verified; exact ECVA/Springer DOI, co-author check & PDF read required in `S0`. |
| **MeDS** — *Memory-Distilled Selection for Noise-Robust Anomaly Detection* — Sirojbek Safarov, Jaewoo Park, Yoon Gyo Jung, Kuan-Chuan Peng, Wonchul Kim, Seongdeok Bang, Octavia Camps. **ICML 2026, PMLR Vol. 306**; [arXiv:2605.26676](https://arxiv.org/abs/2605.26676) (26 May 2026) | How to train noise-robust anomaly detectors without knowing the dataset's contamination ratio? | MVTec AD, VisA, Real-IAD; contamination up to 40% without noise-ratio tuning. | 3-stage training: (1) bootstrap subsampled partial memory ensemble (low-pass filter), (2) distill distances into reconstruction network, (3) progressive self-selection fine-tuning (on backbones like Dinomaly/INP-Former). | Offline unlabeled dataset contamination (no human reviewer loop). | Noise-robust selection against defective patches entering nominal modeling on VisA. | **Trains/fine-tunes** reconstruction networks offline vs AV's **training-free frozen-backbone** online memory editing with human errors. | **Adjacent (training-based noise-robust AD)** | Venue, PMLR 306, authors & arXiv:2605.26676 verified; verify exact PMLR URL/pages & VisA metrics in `S0`. |
| **DMAD** — *DMAD: Dual Memory Bank for Real-World Anomaly Detection* — Jianlong Hu, Xu Chen, Zhenye Gan, Jinlong Peng, Shengchuan Zhang, Jiangning Zhang, Yabiao Wang, Chengjie Wang, Liujuan Cao, Rongrong Ji. [arXiv:2403.12362](https://arxiv.org/abs/2403.12362) (19 Mar 2024; preprint — verify any subsequent conference publication in `S0`) | How to leverage both normal data and a small number of annotated anomalies in unified multi-class industrial AD? | Real-world multi-class unsupervised / **semi-supervised** AD (few annotated anomalies available). | **Dual memory bank** (normal `M_n` + abnormal `M_a`) with feature-distance & attention-based learned anomaly scoring. | Known/annotated semi-supervised anomalies (no simulated human mislabelling of an online alarm queue). | Uses memory-bank representations of normal and anomalous patterns in industrial inspection. | **Semi-supervised dual-bank + learned scoring** vs AV's **unsupervised normal-only `M0`, single-bank append-only PatchCore, frozen weights, and noisy HITL quarantine**. | **Background / adjacent (different scope: semi-supervised dual memory)** | Authors, title, arXiv:2403.12362 & date verified; verify any post-2024 venue in `S0`. |
| **GLAD (ECCV 2024) & unverified `Online-GLAD` reference** — *GLAD: Towards Better Reconstruction with Global and Local Adaptive Diffusion Models for Unsupervised Anomaly Detection* — [arXiv:2406.07487](https://arxiv.org/abs/2406.07487) (ECCV 2024; verify authors in `S0`). **Note:** `Online-GLAD` named in `02_LITERATURE_POSITIONING.md` §4 has **no verified primary source retrieved** in this audit. | GLAD: adaptive diffusion denoising steps (ADS), synthetic anomaly-oriented training (ATP), and spatial-adaptive feature fusion (SAFF) for reconstruction AD. | Unsupervised reconstruction AD (not PatchCore memory editing). | **Diffusion-based reconstruction** (not PatchCore memory-bank editing or quarantine). | Clean normal training (+ synthetic anomalies in GLAD ATP). No HITL alarm queue or noisy reviewer labels. | Broad industrial AD context only (`Online-GLAD` cited earlier as adjacent online distribution-adaptation work — **verify exact identity in `S0`**). | Fundamentally different model family (generative diffusion reconstruction / online distribution adaptation vs training-free PatchCore memory editing). | **Background (NOT a PatchCore memory-editing method)** | GLAD arXiv:2406.07487 & ECCV 2024 verified; **`Online-GLAD` primary paper UNVERIFIED — must locate or remove in `S0`!** |
| **Supporting Baseline / Dataset / Runtime Sources (`SRC-01`, `02`–`04`, `06`–`09`)** | **PatchCore:** Roth et al. (2021), [arXiv:2106.08265](https://arxiv.org/abs/2106.08265); repo [patchcore-inspection](https://github.com/amazon-science/patchcore-inspection) (**40-char SHA unpinned**). **VisA:** [AWS Open Data](https://registry.opendata.aws/visa/) (10,821 imgs, CC BY 4.0 listed) & [Spot-Diff](https://github.com/amazon-research/spot-diff). **PyTorch 2.16.0:** [release blog](https://pytorch.org/blog/pytorch-2-16-release-blog/) (17 Dec 2026) & [releases](https://github.com/pytorch/pytorch/releases). | Foundational method, benchmark, and runtime dependencies. | Static PatchCore WRN50-2 baseline. | Clean training assumed in PatchCore. | Reused baseline & dataset. | No feedback loop or quarantine. | **Foundation / infrastructure** | VisA/PyTorch/PatchCore URLs verified; commit SHA pin & archive license inspection pending. |

*(Other papers named in [02_LITERATURE_POSITIONING.md](../research/02_LITERATURE_POSITIONING.md) §4 — `TTT4AS`, `UCAD`, `IUF`, `ShiftBench`, `AnomalyDINO`, `Dinomaly`, `EfficientAD`, `MVTec AD`/`AD2`, `Real-IAD`, `RoboCook-TAD` — remain unverified background items; RoboCook-TAD remains excluded due to unverified public archive/terms.)*

### Missing Literature Searches Required in `S0`
1. **Full-PDF verification** of all rows marked "check in `S0`" above (especially **CLEANCON** equations & VisA metrics, **Abbas et al.** latest arXiv version & exact coreset fraction, **Online-InReaCh** exact co-authors/ECVA URL/TTL design, **MeDS** PMLR page numbers & VisA table, and **whether a distinct `Online-GLAD` paper exists** or was conflated with `GLAD` / `Online` distribution-adaptation work).
2. **Adjacent search:** (a) active/continual AD under *observable* detector-alarm querying with *noisy* human labels; (b) adversarial/label-flip memory poisoning attacks on kNN/PatchCore detectors; (c) industrial inspection deferral/two-hit confirmation rules.
3. **Update [04_SOURCE_REGISTER.md](../governance/04_SOURCE_REGISTER.md)** with immutable versioned links/DOIs (do not request Elicit — quota exhausted per `03_REVIEW_HISTORY_AND_CHANGELOG.md` line 7).

---

## 4. Scientific Protocol Audit (Connected System)

### 4.A Dataset & Integrity Protocol ([01_DATASET_AND_INTEGRITY_PROTOCOL.md](../data/01_DATASET_AND_INTEGRITY_PROTOCOL.md))

| Topic | Assessment | Status / Issue |
|---|---|---|
| **VisA as primary dataset** | 12 classes, public CC BY 4.0 listing, pixel masks, multi-instance & complex PCB domains. `pcb4`, `pcb1`, `pcb2`, `capsules`, `candle` proposed; `pcb3` provisionally excluded pending audit. | `VERIFIED` / `REQUIRES DATASET AUDIT` (archive structure, CSV metadata, subtype availability, internal `LICENSE`). |
| **Pre-partition duplicate retrieval (`S3` — NO cycle with `S6`!)** | Exact SHA-256 (raw bytes + decoded RGB) + pHash/dHash + **independent pre-partition global-descriptor pass (`Process B-dup`)** using a separately pinned off-the-shelf frozen backbone (e.g., `torchvision` `ResNet50` ImageNet global average-pooled vector, L2-normalized, simple fixed resize — **NOT** PatchCore `layer2+layer3` embeddings and **completely discarded after `S3`/`S4`**!). Zero dependence on `S4` splits or `S5` upstream pin! | `THEORETICAL REASONING` — resolves the `S3`–`S6` circular dependency cleanly. Exact descriptor enum/SHA-256/resize to pin in `S0` (`OD-18` companion spec). |
| **Same-specimen views vs shared-template products** | **Crucial distinction:**<br>• **Same-specimen views** = multiple captures of the *same physical item* (e.g., shifted pose/lighting/minor crop). Desired to group when detectable, though pose/lighting-shifted repeats may survive deduplication.<br>• **Different physical products sharing a template** = two distinct nominal boards/objects manufactured from the same PCB layout/mold. **Must NOT be merged** merely because global embedding similarity is high! Aligned residual/difference maps + stratified manual review prevent template over-merging. | `VERIFIED` / `OWNER DECISION` (`OD-18` operationalization in `S0`–`S3`). |
| **Duplicate threshold calibration & deterministic complete-linkage tie-breaking (`OD-18`)** | Prespecified procedure (no model scores / no Eval!):<br>1. **Metric:** deterministic cosine distance `d_cos(u, v) = 1 − (u·v)/(‖u‖₂‖v‖₂)` in FP64 on L2-normalized `Process B-dup` global descriptors (plus Hamming distance for pHash/dHash retrieval).<br>2. **Threshold calibration:** retrieve candidate pairs across similarity deciles (high/medium/low bands) *plus* exact SHA/RGB matches; run stratified blind manual inspection with aligned residual/difference contact sheets to lock a precision-safe **auto-merge band** (if any — exact byte/RGB only is safest!), a **manual-adjudication band**, and an **auto-reject floor**.<br>3. **Deterministic complete-linkage tie-breaking:** initialize singleton clusters sorted ascending by `image_id`; at each merge step compute exact max pairwise distance `D(A, B) = max_{a∈A, b∈B} d(a, b)` for all pairs with `D(A, B) ≤ θ_diam`. If multiple pairs tie on `D(A, B)`, merge the pair minimizing the canonical tuple `(min_image_id(A), min_image_id(B))` with `min_image_id(A) < min_image_id(B)`. Guarantees permutation-invariant, reproducible cluster IDs! | **GAP CLOSED IN PROPOSAL** — pin exact `θ_diam` only after `S3` manual-review calibration (zero Eval visibility!). |
| **Canonical representative (`OD-07`)** | Lexicographically smallest POSIX relative path; excluded members kept in audit manifest. | **OK** (`OWNER-APPROVED`). Check cross-subtype duplicate anomalies (if two near-duplicate anomalies carry different subtype labels, adjudicate manually — do not silently pick lowest path's subtype!). |
| **Cross-label duplicate handling** | Entire mixed-label cluster excluded from all partitions and reported. Never silently relabelled. | **OK** (`VERIFIED`). |
| **Effective counts terminology** | `N_eff`, `A_eff` are **deduplication-defined source clusters**, NOT proven physically/statistically independent specimens. | **INCONSISTENCY:** `01_DATASET_AND_INTEGRITY_PROTOCOL.md` line 66 and `01_RESEARCH_PROTOCOL_DRAFT.md` line 36 still say `"independent cluster counts"`. |
| **Allocation formula & `OD-06` boundary cases** | **Tier A (`pcb1, pcb2, pcb4, candle`):** `Cal = min(150, max(100, N_eff−640))` for `N_eff ≥ 140`; `G = N_eff−40−Cal`; `k = min(40, ⌊G/15⌋, max(0, A_eff−50))`.<br>**Capsules:** `Cal=100`, `G=N_eff−140`, `k = min(30, ⌊G/14⌋, max(0, A_eff−50))`.<br>**`OD-06` continuous rule:** `anomaly_cap = max(0, A_eff − 50)` eliminates the M0.4.1 `50/51` discontinuity (`17→1`). | **MINOR BOUNDARY GAP:** Tier A explicitly guards `N_eff ≥ 140`; **Capsules omits the `N_eff ≥ 140` guard** (negative `G` if `N_eff < 140`). Add explicit guard! `REQUIRES DATASET AUDIT`. |
| **Fixed `split_seed=0` (`OD-10`) & nested Fit** | `order_key = SHA256("order_v1|0|" + cluster_id)` with partition-independent `cluster_id`. `Fit-20` is exact prefix of `Fit-40`. | **OK** (`OWNER-APPROVED`). Between-seed SD excludes split-partition variance (`TV-10`). |
| **Pilot/confirmatory separation** | Two pilot categories from `{cashew, chewinggum, fryum, macaroni1, macaroni2, pipe_fryum}`, strictly disjoint from `{pcb4, pcb1, pcb2, capsules, candle}`. | `OWNER DECISION` (`OD-08`) selected in `S4` from `S3` counts only (zero scores). |
| **Subtype stratification** | Largest-remainder within subtype; tie-break by canonical subtype string. | **GAP:** Define "reliable metadata," check VisA CSV subtype coverage in `S3`, and specify rounding target (`Stream_A` vs `Eval_A`). `REQUIRES DATASET AUDIT`. |

### 4.B PatchCore Baseline Contract ([01_RESEARCH_PROTOCOL_DRAFT.md](../research/01_RESEARCH_PROTOCOL_DRAFT.md) §7, [02_ALGORITHM_SPECIFICATION.md](../architecture/02_ALGORITHM_SPECIFICATION.md) §§1–3)

| Contract Item | Status | Missing Pin / Risk |
|---|---|---|
| Backbone & checkpoint | `WideResNet50-2`, `IMAGENET1K_V1` | Record exact `torchvision` version + checkpoint SHA-256. |
| Upstream source pin | `amazon-science/patchcore-inspection` (`SRC-02`–`04`) | **Missing 40-char commit SHA** and file SHA-256s for `patchcore.py`, `common.py`, `sampler.py`, `backbones.py` (+ segmentor/utils). |
| Feature layers & patch extraction | `layer2`, `layer3`, `patchsize=3`, `patchstride=1` | Confirm exact `unfold` padding, `layer3 → layer2` resize `mode`/`align_corners`, `Preprocessing` & `Aggregator` pooling (`1024 → 1024`), and absence of L2-norm directly from pinned commit. |
| Coreset sampler | 10% approximate greedy coreset | Verify exact upstream `sampler.py` linear projection (`torch` RNG), start selection (`np` RNG), chunked vs full `N×N` matrix (avoid `11.7 GiB` OOM on `Fit=40`!), and per-seed `M0(s)` provenance. |
| Distance & image score | AN-1 squared-L2 (no `sqrt`), `max_i d²(p_i, M_t)` | Compute `d²(p, M0)` once (FP32) and `d²(p, M_dyn)` separately, then take `min(d²_M0, d²_Mdyn)` — guarantees IEEE-754 monotonicity `d²(p, M_t) ≤ d²(p, M0)` against norm-expansion roundoff! Validate vs float64 SciPy `cdist(..., "sqeuclidean")`. |
| Anomaly map & smoothing | Upsample to input canvas + Gaussian `σ=4` | Pin exact upsampling `mode`, `align_corners`, `scipy.ndimage.gaussian_filter` `mode`/`truncate`, and order relative to canvas size from pinned commit. |
| VisA preprocessing | No-padding short=224, `long = 16·⌊(224·long/short)/16 + 0.5⌋`, `exif_transpose`, L→RGB, Pillow bilinear, FP32 `[0,1]`, ImageNet norm | `mult-16` ensures exact integer `layer2` (`÷8`) and `layer3` (`÷16`) grids; `floor(x+0.5)` avoids banker's rounding. Open (`OD-11`, `OD-19`): alpha/mode exceptions, anti-alias, Pillow pin, float64 ratio division, mask resize policy. Keep **strictly separate** from MVTec `256→224` center-crop parity path! |
| CPU/MPS parity | Proposed rel-L2 `≤1e-6` CPU; `≤1e-4` rel-L2/max-abs MPS + zero decision flips | Specify exact denominator (`max(‖ref‖₂, 1e-12)`) and norm scope. `REQUIRES HARDWARE MEASUREMENT`. |
| **`OD-03` fallback guard (`tau_patch <= 0`)** | Open (`OD-03`) | **CRITICAL EDGE CASE:** Candidate fallback `0.50 × tau_patch` collapses to `0.0` (or negative/NaN) if `tau_patch <= 0` or nonfinite! **Explicit rule:** `OD-03` fallback **MUST hard-fail / flag category ineligible for owner adjudication whenever `tau_patch <= 0` or nonfinite** — NEVER treat `epsilon_corr = 0.0` from `0.50 × tau_patch` as a valid fallback! |

### 4.C Four Experimental Arms

| Arm | Candidate Set (on reviewer-`N` alarm) | Memory Update | What It Contrasts Cleanly | Confounds to Guard Against |
|---|---|---|---|---|
| **A — Frozen** | None | `M_dyn = ∅` | Static baseline reference | `X − A` mixes clean adaptation + poisoning harm + queue divergence. **Never use `B − A` for H1 or G2.** |
| **B — Ungated immediate** | `top30` ranked by `d²(p, M0)` | Immediate append | `Π(η) = AUROC_B(η,10) − AUROC_B(0,10)` isolates D→N harm within Arm B | In closed-loop, higher `η_D→N` shifts future alarms/queues; pair with common-queue `Π(η)`. |
| **C — Novelty-gated immediate** | `gated_top30` (`p ∈ top30` and `d²(p, M0) > τ_patch`) | Immediate append | Common-queue `C − B` isolates novelty gate on identical inputs | Alters admission volume & closed-loop future queue. |
| **D — Novelty-gated quarantine** | Same `gated_top30` | Hold in `Q`; promote original FP32 vector at `m` distinct cluster votes within `TTL=15` | Closed-loop `D − B` (primary operational policy contrast); diagnostic `D − C` | Closed-loop `D − C` is **NOT** pure quarantine effect (queue diverges). Even common-queue `D − C` combines delay + lower volume + disposal loss. |

> **`M_dyn` deduplication status (`OWNER DECISION` — UNRESOLVED):** Neither [01_RESEARCH_PROTOCOL_DRAFT.md](../research/01_RESEARCH_PROTOCOL_DRAFT.md) line 147 nor [02_ALGORITHM_SPECIFICATION.md](../architecture/02_ALGORITHM_SPECIFICATION.md) line 74 approves a deduplication rule for `M_dyn`. This review **does NOT select no-dedup silently**. Candidate options for owner review in `S0`: (a) pure append-only (no dedup, log nearest-neighbour distance to `M_dyn` as diagnostic — simplest, preserves vector-admission counts directly); (b) exact vector-hash dedup only (removes bit-identical copies, leaves near-duplicates); (c) epsilon-ball dedup against `M_dyn` (adds a new distance threshold coupling with `ε_corr`). Keep **unresolved** until owner decides! *(Note: pure-compute exact-reference union `U` inside batched Eval (§6.3) is strictly a read-only cache across runs and never changes any arm's logical `M_dyn`!)*

### 4.D Review Queue, Reviewer Simulation & Missing `common-queue` Spec

- **Alarm-only FIFO & `OD-23` immediate sequential review:** Verified consistent (`01_RESEARCH_PROTOCOL_DRAFT.md` §9, `02_ALGORITHM_SPECIFICATION.md` §7). No delayed-review backlog in primary study.
- **Hidden ground-truth isolation:** Enforce structurally via immutable `PolicyInput` (no GT/masks) vs `AuditRecord`.
- **CRN & domain-separated RNG:** `SHA-256` canonical JSON → PCG64, separate D→N and N→D domains. Pin exact JSON field names and integer bits in `S0`.
- **CRITICAL GAP — Undefined `common-queue` Replay Protocol:** Neither `02_ALGORITHM_SPECIFICATION.md` nor `01_RESEARCH_PROTOCOL_DRAFT.md` formally specifies: (1) reference alarm sequence generator (**recommend Frozen Arm A** scoring all stream images against immutable `M0`, taking first `B=30` alarms — arm- and noise-independent), (2) `M_t` updates applied for final-state Eval while ignored for queue membership, (3) identical `r`, `TTL`, `B_used`, post-budget freeze, (4) shared Frozen-A queue across `C−B`, `D−C`, `Π(η)`, and G3 common-queue anti-freeze diagnostic.

### 4.E Deep Quarantine Algorithm Audit (`02_ALGORITHM_SPECIFICATION.md` §§4b, 5, 9–12)

**Verified mathematically sound (`VERIFIED`):**
- `Qmax = 450` proof holds strictly because step 7 (expiry) precedes step 8 (insertion); reversed order hits `480` at `r=16`.
- `Kmax = 900` (`B ≤ 30 × 30`) holds and is distinct from max patch-entry comparisons (`450 × 30 = 13,500`/step; worst-case `297,000` comparisons/run = `304.13 MMACs` at 1024-D — `<0.1%` of dynamic-memory scoring!).
- `tau_patch ≤ tau0` guarantees ≥1 gated patch in `top30` on any alarm (modulo the `min(d²_M0, d²_Mdyn)` IEEE-754 guard).
- `OD-02` quantile indices verified exact: Tier A (`n=150`) → `q=0.80` idx `120` (121st), `M_cal=29, K=28`, `α=0.20` idx `6` (7th), `α=0.30` idx `9` (10th), `α=0.50` idx `14` (15th); Capsules (`n=100`) → idx `80` (81st), `M_cal=19, K=18`, `α=0.20` idx `4` (5th).
- Canonical match order **`(distance, entry_id, input_patch_idx)`** preserved unchanged!
- **Canonical `entry_id` serialization (precision spec for `S0` approval):** Define `entry_id = SHA256(json.dumps([run_id, step_added, origin_image_id, origin_patch_idx], separators=(",", ":"), ensure_ascii=True).encode("utf-8")).hexdigest()`, where `run_id` and `origin_image_id` are canonical lowercase strings and `step_added` and `origin_patch_idx` are JSON integers (1-based `step_added`, 0-based `origin_patch_idx`). This eliminates delimiter-collision ambiguity while preserving exact `(distance, entry_id, input_patch_idx)` determinism. *(Transparency note: because a SHA-256 hex digest is pseudo-random with respect to creation step, exact FP32 distance ties break deterministically by digest rather than oldest-first age; oldest-first ordering would require an owner-approved change to the sort key.)*

**Key mechanistic vulnerabilities (`THEORETICAL REASONING`):**

1. **Right-censoring horizon truncation (corrected phrasing!):** When `B_used = 30` and `TTL = 15`, **`15` of the `30` possible creation-step positions** (`r0 ∈ [16, 30]`) have shortened remaining TTL windows `E(r0) = min(15, 30 − r0) ≤ 14` (`r0 = 29` has `E = 1`, unreachable for `m=2`; `r0 = 30` has `E = 0`, unreachable for `m=1,2`). The **maximum absolute entry creation capacity** in those final 15 positions is `15 × 30 = 450` entries. **Do NOT assume that at most 50% of actual created entries are right-censored:** the actual right-censored fraction depends strictly on the **observed creation-step distribution** (e.g., `< 50%` if reviewer-normal alarms occur mostly early, or `> 50%` — even up to `100%` — if entries are created predominantly in steps `16..30`). The exact per-entry **`E(r0)`** (with `pending` / `expired` / `promoted` counts stratified by `E(r0)`) remains the authoritative diagnostic!
2. **Low defect-corroboration exposure at `(15%, 10%)` and `(30%, 10%)` with `B=30`:** Illustrative binomial calculation (assuming uniform random order & `~15` true-D alarms inside `B=30` when recall ~80–95% and FPR ~10%, *NOT measured VisA values!*):
   - At `η_D→N = 30%`: `E[D→N] ≈ 4.5` across the entire 30-review run; `P(≤ 2 total D→N) ≈ 12.7%` (and expected *additional* D→N inside one 15-step window is ~`2.25` before even requiring matching defect subtype and `d² ≤ ε_corr`!).
   - At `η_D→N = 15%`: `E[D→N] ≈ 2.25` total; `P(≤ 2 total D→N) ≈ 60.4%`.
   - **Implication:** Low false-promotion count for Arm D at `(30%, 10%)` does **not** prove quarantine stops recurrent defects if `≤2` false-normal reviews occur inside any TTL window!
3. **Cross-label poisoning path `(D; N, N)` (and `(D; N, D)`):** A defective origin entry needs only 2 normal-labelled patches within `ε_corr` to promote the **original defective vector `entry.vector`** into `M_dyn` — poisoning memory even from **1 single D→N error**! Logging all three labels `(origin; s1, s2)` is mandatory.
4. **Greedy distance-first matching & support-patch disposal:** Distance-first assignment ignores entry urgency/vote count (a closer 0-vote entry steals and discards a support patch from a 1-vote expiring entry). Preserved as an owner-approved conservative rule; must be quantified via lost-opportunity and disposed-patch-fate telemetry.
5. **Memory-volume growth (`|M_dyn| / |M0|`):** Illustrative `224×336` (`1,176` patches/img): `Fit=20` 10% coreset has `|M0| ≈ 2,352` (`~1,568` at `224×224`). `18` reviewer-N alarms in Arm B/C append `540` vectors (`23%–34%` bank growth; max `900` = `38%–57%`).
6. **`M_cal` tail selection bias:** `ε_corr` estimated on the 20%-tail emitting `Cal` pool (`~29` Tier A / `~19` Capsules) measures rare-normal-to-rare-normal similarity; heterogeneous rare normals can yield an overly loose `ε_corr` (false promotion) or overly tight `ε_corr` (starvation). `REQUIRES PILOT EVIDENCE`.

### 4.F Evaluation, Hardened G3 Anti-Freeze & Exact Workload Arithmetic ([01_EVALUATION_AND_STATISTICS.md](../evaluation/01_EVALUATION_AND_STATISTICS.md))

#### Hardened G3 Anti-Freeze Definition (Closing the Branch-2 Loophole)

| Defined Quantity | Exact Meaning (zero ambiguity) |
|---|---|
| **Correctly reviewed normal alarm image (`N_norm_correct`)** | Stream image with `true_label == N`, detector alarm (`score(x, M_t) > τ₀` in closed-loop; `score(x, M0) > τ₀` in Frozen-A common-queue), and `reviewer_label == N`. (In `(0%,0%)`, equals all alarming true-normal images.) |
| **Originating candidate image** | A correctly reviewed normal alarm image whose unmatched `gated_top30` patch(es) create ≥1 quarantine entry `e` in `Q` at step `r0`. |
| **Original vector promoted (`N_promo_D`)** | Count of quarantine entries `e` whose **original** FP32 `entry.vector` reaches quorum `m` within `TTL=15` and is appended to `M_dyn`. |
| **Unique originating normal images promoted (`U_promo_D`)** | Count of distinct correctly reviewed normal alarm images that served as the **originating candidate image** of ≥1 promoted original vector. |
| **Supporting image (discarded patch)** | A subsequent reviewer-`N` image whose `gated_top30` patch matches an existing entry `e` and is **immediately consumed and discarded**. It does **NOT** count toward `U_promo_D` (nor `N_promo_D`) for the entry it supported — it counts as an originating contribution **only** if a *different*, unmatched patch from that same image creates its own entry that later promotes! |
| **Relative admission ratio (`R_D_to_C`)** | `N_promo_D / N_admit_C`, where `N_admit_C` is Arm C's total immediate `gated_top30` patch admissions in the matched run. Always report raw numerator & denominator alongside the ratio! |
| **Zero-denominator handling** | If `N_norm_correct == 0`, Branch 1 (`U_promo_D / N_norm_correct`) is **undefined / FAIL** (never pass). If `N_admit_C == 0`, Branch 2 (`R_D_to_C`) is **undefined / FAIL** (never pass). |

- **Closing the Branch-2 loophole:** Existing draft G3 allows Branch 2 (`R_D_to_C ≥ 10%`) to pass with **1 promoted patch** if Arm C admits only 10 patches! **Revised structure (`OWNER DECISION` required before pilot):** require **co-joint** thresholds on Branch 2 — `R_D_to_C ≥ θ_rel` **AND** (`N_promo_D ≥ K_min` and/or `U_promo_D ≥ U_min`) — rather than a bare relative ratio!
- **Queue mode recommendation:** Use **Frozen-A common-queue replay** as the **mechanistic anti-freeze comparison** (so Arms C and D see the exact same correctly reviewed normal alarms and identical `N_norm_correct` / `N_admit_C` exposure!), and report **closed-loop G3** separately as operational telemetry.
- **No invented floor:** This review deliberately does **NOT** invent numeric values for `K_min`, `U_min`, `θ_rel`, or the `H4` noninferiority margin. **Evidence & owner decision required before pilot:** (1) `S4` post-audit `Stream_N` counts and expected normal-alarm volume at `q=0.90` (`~0.10 × Stream_N`), (2) `S7` `|M0|` baseline size and `Cal` `gated_top30` patch-count distribution (no Eval!), and (3) explicit owner judgment on the minimum practically meaningful normal adaptation count (recorded in `OD-09` / `OD-17` prior to `S11`).

#### Exact Main-Study Workload Arithmetic (Per Fit Size — Corrected!)

| Line Item | Formula (5 confirmatory categories, `S` seeds, 4 main noises, 2 queue modes) | `S = 5` | `S = 10` |
|---|---|---:|---:|
| **Core adaptive** (Arms B, C, D) | `5 × S × 3 × 4 × 2 =` **`120S`** | `600` | `1,200` |
| **Frozen baseline** (Arm A cached per cat-seed) | `5 × S =` **`5S`** | `25` | `50` |
| **Core total** | **`125S`** | **`625`** | **`1,250`** |
| **`m = 1` sensitivity** (Arm D only) | `5 × S × 1 × 4 × 2 =` **`+40S`** | `+200` | `+400` |
| **Two `ε_corr` sensitivities** (`α_sup ∈ {0.30, 0.50}`, Arm D only) | `5 × S × 2 × 4 × 2 =` **`+80S`** | `+400` | `+800` |
| **Adaptive total (core + OFAT)** | `120S + 40S + 80S =` **`240S`** | **`1,200`** | **`2,400`** |
| **Overall total (core + OFAT + frozen)** | `240S + 5S =` **`245S`** | **`1,225`** | **`2,450`** |

- **Fit-40 sensitivity (kept strictly separate — `OD-13`):**
  - If **full `Fit-40`** runs across the entire matrix: doubles each row above (`240S` core adaptive, `10S` frozen, **`250S` core total** = `1,250` at `S=5`, `2,500` at `S=10`; **`480S` adaptive total**, **`490S` overall total** w/ OFAT = `2,450` at `S=5`, `4,900` at `S=10`).
  - If **subset `Fit-40`** is predeclared in `OD-13` (e.g., core arms only at `(0%,10%)` and `(30%,10%)` without OFAT): `5 × S × 3 × 2 × 2 = +60S` adaptive + `5S` frozen = **`+65S` total** (`325` at `S=5`, `650` at `S=10`).
- **Pilot arithmetic (separate 2 categories, 3 seeds, 3 adaptive arms, 5 noises incl. `(100,10)`, 2 queue modes):**
  - Per Fit size: `2×3×3×5×2 = 180` core adaptive + `6` frozen = **`186` core total** (Fit-20 primary gates).
  - Both Fit sizes (`20, 40`): **`360` core adaptive + `12` frozen = `372` core total**.
  - Optional pilot `m=1` (`+60`/Fit) and 2 `α_sup` (`+120`/Fit) are **not** inside `372`; budget separately (`+180`/Fit → `366` overall/Fit, `732` both Fits) if included.

#### Other Evaluation & Statistics Findings

| Audit Item | Finding | Status |
|---|---|---|
| **Primary estimand `Δ_primary`** | Equal-weight category mean of seed-averaged paired `D−B` image AUROC at `(30%,10%)` closed-loop. Numerical rule & anti-freeze open (`OD-16`, `OD-17`). | `OWNER DECISION` |
| **Poisoning estimand `Π(η)` & G2** | Properly fixed to `AUROC_B(η,10) − AUROC_B(0,10)` (and `Π(100)` + Pixel AP delta in common-queue replay for pilot G2). `≥ 1` on-mask-proxy admission is a weak dose floor; fixed `0.020`/`0.030` drops ignore baseline headroom. | `VERIFIED` / `OWNER DECISION` (`OD-09`) |
| **Promotion ground-truth tuple bug** | `01_EVALUATION_AND_STATISTICS.md` line 81 writes `"(N,N), (N,D), (D,D) for m=2"` — omits origin label! Must be **3-tuples**: `(N; N,N)`, `(N; N,D)`, `(N; D,D)`, `(D; N,N)`, `(D; N,D)`, `(D; D,D)`. | `VERIFIED` doc defect |
| **Retrospective ROC tie inconsistency** | Line 62 uses strict `>` for TPR@FPR (matching `score > τ₀`) but inclusive `>=` for FPR@TPR! Align both to strict `>` (or report exact `[>, >=]` tie bounds). | `VERIFIED` math defect |
| **Bootstrap spec incomplete** | Specify `B_boot` (e.g., 2,000/10,000), percentile/BCa method, PCG64 RNG domain, **order** (one paired cluster resample per category per replicate applied to all arms/noises/seeds *before* averaging over seeds then categories), and scope (image AUROC/AP primary; Pixel AP bootstrap deferred/chunked if unbudgeted). | `VERIFIED` spec gap |
| **Five-category ceiling & `Eval_A=50`** | Strictly conditional on 5 purposively chosen categories & fixed `split_seed=0`. Minimum exact two-sided Wilcoxon p at `n=5` is `2/32 = 0.0625` (no confirmatory cross-category Wilcoxon claims). Wide CIs spanning 0 ≠ proof of equivalence. | `THEORETICAL REASONING` / `VERIFIED` |
| **AU-PRO (`OD-21`)** | Exclude unless exact integration limit, connectivity, resolution, license-clean code pinned pre-Eval. | `OWNER DECISION` |

---

## 5. Full System Architecture (Acyclic `S3`–`S6` Redesign)

### 5.1 Logical Pipeline & Eval Firewall

```mermaid
flowchart TD
    subgraph P1["Process A — Metadata, Integrity & Hashing (No Torch / No FAISS)"]
        C1["1. Dataset Acq & Integrity Auditor"] --> C2["2. Image/Mask Preprocessor (OD-11/19)"]
        C1 --> C3a["3a. Exact Byte/RGB SHA-256 + pHash/dHash Retrieval"]
    end

    subgraph P2dup["Process B-dup — Pre-Partition Descriptor Pass (Independent Frozen Backbone; No FAISS)"]
        C3b["3b. Independently Pinned Global Image Descriptor (e.g., ResNet50 GAP; Discarded After S4)"]
    end

    C3a --> C3b
    C3b --> C3c["3c. Calibrated Thresholds + Deterministic Complete-Linkage (OD-18) + Residual Manual Review"]
    C3c --> C3d["3d. Canonical Rep (OD-07) + OD-06 Split Builder (split_seed=0)"]
    C3d --> MAN["Signed Cluster & Split Manifests (Eval Segregated; S4)"]

    subgraph P2["Process B-ext — Full PatchCore Feature Extraction (After S4 + S5; No FAISS)"]
        C4["4. Pinned PatchCore WRN50-2 Extractor (layer2, layer3)"]
        C5["5. Patch Embedding Pipeline (3x3, stride 1, 1024-D)"]
    end

    MAN --> C4
    PIN["S5: Pinned patchcore-inspection 40-char Commit"] --> C4
    C4 --> C5 --> SHARD[("Disk-Backed FP32 Patch Shards + SHA-256")]

    subgraph P3["Process C — CPU Coreset & Calibration (Torch CPU / No FAISS)"]
        SHARD --> C6["6. Chunked Coreset & Immutable M0 Builder (Per-Seed)"]
        C6 --> C7["7. Calibration Engine (Cal Only: tau0, tau_patch, eps_corr, d2_M0 Cache)"]
    end

    subgraph P4["Process D — Simulation, Batched Exact Eval & Analysis (NumPy/SciPy Only)"]
        C7 --> C8["8. Alarm & FIFO Queue Simulator (OD-23 / Frozen-A Common Queue)"]
        C8 --> C9["9. Reviewer-Noise Simulator (CRN, Hidden Truth Isolated)"]
        C9 --> C10["10. Memory Adaptation Policies (A/B/C/D)"]
        C10 --> C11["11. Quarantine State Machine (11-step, TTL=15, Qmax=450)"]
        C11 --> C10
        C11 --> LOG[("Append-Only JSONL Event Logs & Final M_dyn Refs")]
        SHARD -.->|"Eval Firewall: Read ONLY in Post-Run Eval Pass"| C12["12. Exact Batched Eval Engine (Chunked Temp Scores + Exact Sort Pixel AP)"]
        LOG --> C12
        C12 --> C13["13. Statistical Analysis (Cluster Bootstrap, Seed SD, Estimands)"]
        C13 --> C16["16. Reporting & Visualization"]
    end

    subgraph SHARED["Cross-Cutting Shared Infrastructure"]
        C14["14. Reproducibility, Config & Provenance Manager"]
        C15["15. Resource Monitor & Checkpoint/Resume Orchestrator"]
    end

    SHARED -.-> P1
    SHARED -.-> P2dup
    SHARED -.-> P2
    SHARED -.-> P3
    SHARED -.-> P4
```

**Why this fixes the `S3`–`S6` cycle:** `Process B-dup` (Component `3b`) uses an **independently pinned, off-the-shelf global image descriptor** (`[N_images, 2048]` or similar — tiny, `< 100 MiB` per dataset, discarded after `S4`!) solely to retrieve near-duplicate candidates *before* split manifests exist. It does **not** touch `patchcore-inspection` (`S5`), `split_manifest.json` (`S4`), `layer2+layer3` patch matrices (`S6`), `M0`, `Cal`, or `Eval`!

### 5.2 Complete 16-Component Architecture Matrix

| # | Component | Inputs | Outputs | Responsibility | Persistent Artifacts | Dependencies | Validation Requirements | Failure Handling | Packaging |
|---:|---|---|---|---|---|---|---|---|---|
| 1 | **Dataset Acquisition & Integrity Auditor** | Official VisA archive URL/path, license text | Raw inventory table, decode/EXIF/mask flags | Verify archive SHA-256, license, image–mask pairing, empty masks, modes, dims | `raw_inventory.parquet`/`csv`, `acquisition_manifest.json` | Pillow, hashlib, stdlib | Pair completeness, exact byte + RGB SHA-256, zero silent skips | Hard-fail on corrupt file, missing mask, unapproved mode (`OD-19`) | Standalone (`data/integrity.py`, Process A) |
| 2 | **Image / Mask Preprocessing** | Raw image/mask, frozen `OD-11`/`OD-19` config | Canonical RGB FP32 tensor + binary canvas mask | `exif_transpose`, L→RGB, `short=224, long=mult16`, ImageNet norm, mask resize; separate MVTec `256→224` path | Config hash only (on-the-fly) | Pillow, NumPy | Golden resize/rounding fixtures, mask non-erasure report, orientation parity | Hard-fail on non-opaque alpha, unsupported mode, shape mismatch | Shared (`data/preprocess.py`) |
| 3 | **Pre-Partition Duplicate Auditor & Partition Builder** | Raw inventory, pHash/dHash, **`Process B-dup` independent global descriptors**, manual review decisions | Verified cluster manifest, excluded cross-label list, `split_manifest.json` (`split_seed=0`) | Run independent global-descriptor pass (`3b`, separate enum/SHA-256, NOT PatchCore!), calibrate threshold bands, distinguish same-specimen vs shared-template, deterministic complete-linkage (`OD-18`), canonical rep (`OD-07`), `OD-06` allocation | `dup_descriptors.npy` (disposable after S4), `duplicate_candidates.csv`, `threshold_calibration.json`, `manual_review.csv`, `cluster_manifest.json`, `split_manifest.json` | Process A + isolated Torch (`Process B-dup`), hashlib, SciPy | Zero cross-partition clusters, exact count sum, Fit-20 ⊂ Fit-40, deterministic linkage tie-break replay, zero Eval leakage | Hard-fail on unreviewed cross-label conflict, cross-subtype dup ambiguity, `N_eff<140` | Standalone (`data/dup_descriptor.py`, `data/clusters.py`, `data/splits.py`) |
| 4 | **PatchCore Backbone & Feature Extractor** | Preprocessed RGB tensor (from `S4`-locked manifest), pinned WRN50-2 `IMAGENET1K_V1`, `S5` pin | Intermediate `layer2`, `layer3` feature maps | Load frozen backbone in `.eval()` / `inference_mode()`, verify checkpoint SHA-256 | Checkpoint SHA-256 log (weights outside Git) | Torch, torchvision (`Process B-ext`), `S4` + `S5` | Upstream CPU parity, MPS vs CPU parity, weight hash verification | Fail-closed on hash mismatch; fallback entire study to CPU if MPS fails | Standalone (`features/backbone.py`, `Process B-ext`) |
| 5 | **Patch Embedding Pipeline** | `layer2`, `layer3` tensors, pinned `patchsize=3, stride=1` | `[P, 1024]` FP32 patch matrix/img + `(H_g, W_g)` | Replicate pinned upstream PatchCore unfold, `layer3→layer2` resize, 1024-D pooling, atomic disk write | FP32 shard files + `.sha256` sidecars, `cache_manifest.json` (skip `Reserve` & excluded dups!) | Torch CPU (`Process B-ext`), Comp. 14 | Golden fixture vs pinned `patchcore-inspection`, dim/dtype/finite checks, atomic round-trip | Hard-fail on nonfinite tensor, corrupt shard, cache-key mismatch | Standalone (`features/patches.py`, `features/cache.py`) |
| 6 | **Coreset & Memory Builder** | Fit-20/40 shards, coreset ratio (10%), per-seed NumPy+Torch seeds | Immutable `M0` (`[N_m0, 1024]` FP32), coreset indices, `M_dyn` append container | Chunked upstream-compatible `approx_greedy_coreset` on CPU; enforce `M0.flags.writeable=False` | `m0_<cat>_fit<N>_seed<s>.npy`, coreset index JSON, checksum | Torch CPU (Process C), NumPy | Determinism, upstream index match, no `N×N` matrix allocation | Hard-fail on `M0` write attempt or nonfinite vector | Standalone (`memory/coreset.py`, `memory/bank.py`) |
| 7 | **Calibration Engine** | Immutable `M0`, disjoint normal `Cal` shards, `α_sup`, `OD-03` rule | `τ₀`, `τ_patch`, `ε_corr` (FP64 raw + FP32), tie logs, `M_cal`, `K`, **`d2_M0` cache** (`Cal`/`Stream`, lazy `Eval`) | `method="higher"` quantiles, §4b estimator, `OD-03` fallback (**incl. `tau_patch <= 0` hard-fail!**); precompute `d2(p, M0)` & `top30` | `cal_<cat>_fit<N>_seed<s>.json`, `d2_m0_<cat>_fit<N>_seed<s>/` | NumPy/SciPy (Process D) | Exact estimator unit test, `n=100/150` indices, `M_cal<2` / `tau_patch<=0` guards, zero Eval IDs | Hard-fail on Eval/Stream/Fit ID in Cal or `tau_patch<=0` | Standalone (`calibration/calibrate.py`) |
| 8 | **Alarm & Review-Queue Simulator** | Deterministic `Stream` order, `d2_M0` + `M_dyn`, `τ₀`, `B=30`, mode (`closed_loop` \| `common_queue`) | Alarm events, FIFO review steps `1..B_used`, post-budget telemetry | `OD-23` immediate sequential review (closed-loop) or Frozen-A queue (common-queue); unique `image_id` check | Stream order manifest, run event log | NumPy (Process D), Comp. 10 | FIFO invariance to labels, duplicate `image_id` hard-fail, exact `B_used`, post-budget TTL freeze | Hard-fail on duplicate `image_id` or GT access | Standalone (`stream/queue.py`) |
| 9 | **Reviewer-Noise Simulator** | True label (encapsulated), `(η_D→N, η_N→D)`, domain-separated CRN seed | Simulated reviewer label (`N` \| `D`) + draw metadata | Independent D→N / N→D draws keyed by `(proto, master_seed, domain, cat, image_id, cluster_id)` | Inside `AuditRecord` / event log only | NumPy PCG64 (Process D) | Determinism, statistical rate sanity check, domain independence | Hard-fail on missing seed domain or rate outside `[0,1]` | Standalone (`stream/reviewer.py`) |
| 10 | **Memory Adaptation Policies (A/B/C/D)** | `PolicyInput` (no GT!), reviewer label, `gated_top30`/`top30`, `M0`, `M_dyn` | Updated `M_dyn`, admission/rejection telemetry | Rank-then-gate (§5), route A/B/C/D; `M_dyn` dedup policy parameterized pending owner decision | `m_dyn_final` ref list + hash, admission events | NumPy (Process D), Comp. 11 | `M0` immutable, exact rank-then-gate, `d²(p, M_t) ≤ d²(p, M0)` monotonicity | Hard-fail on GT access, nonfinite admission, `M0` write | Shared policy interface (`adaptation/policies.py`) |
| 11 | **Quarantine State Machine** | `gated_top30` (on reviewer-`N`), `cluster_id`, `image_id`, `step r`, `ε_corr`, `m`, `TTL=15` | Promotions (original FP32), expiries, pending right-censored entries, disposal/dilution telemetry | Canonical 11-step matching `(distance, entry_id, input_patch_idx)`, SHA-256 `entry_id`, inline re-check, immediate disposal, `match→promote→expire→insert` | Detailed events in JSONL log | NumPy (Process D) | All 16 edge cases + duplicate `entry_id` hard-fail + exact tie tests + invariants 1–16 | Hard-fail on invariant breach (`|Q|>450`, reused patch, dup `entry_id`, non-original vector) | Standalone pure (`adaptation/quarantine.py`) |
| 12 | **Exact Batched Evaluation Engine** | Final `(M0, M_dyn)` batch per `(cat, seed)`, untouched `Eval` shards + masks, `d2_M0` | Image scores (`[N_eval]`), image AUROC/AP, **exact Pixel AP** (& Pixel AUROC), matched FPR/TPR, fixed-`τ₀` rates | Chunked (`R_chunk`) single-pass `Eval` shard read, lossless `M_dyn` union lookup, temp per-run raw FP32 pixel-score files + exact descending tie-grouped sort (or external K-way merge), immediate `unlink()` (§6.3) | `eval_scores.npz` (image-level only!), `metrics.json`, optional 1–2 visual plots; **0 persistent pixel maps!** | NumPy/SciPy/sklearn (Process D) | Exact equivalence vs naive `d²(p, M0∪M_dyn)` and vs `sklearn` `average_precision_score` with deliberate ties + tiny defects + all-zero normal masks | Hard-fail on Eval-ID contamination, temp-disk shortage, NaN metrics, `0` positives; `try/finally` temp cleanup | Standalone (`evaluation/metrics.py`) |
| 13 | **Statistical Analysis** | `metrics.json`, `eval_scores.npz`, `cluster_id` map | `Δ_primary`, `Π(η)`, `D−C`, `X−A`, Level-1 paired cluster bootstrap CIs, Level-2 seed stats, Level-3 table | Paired stratified bootstrap (resample clusters before seed/category averaging), sign consistency, anti-freeze check | `summary_tables.csv`, `bootstrap_results.json`, `statistical_report.json` | NumPy/SciPy (Process D) | Exact replay on synthetic score matrix, CRN pairing, zero-denom handling | Hard-fail on missing runs, mismatched split hash, silent category drop | Standalone (`evaluation/stats.py`) |
| 14 | **Reproducibility & Artifact Manager** | Configs, code hashes, manifests, OS/package/thread metadata | Deterministic `image_id`/`cluster_id`/`run_id`/`entry_id`, atomic cache writes, SHA-256 sidecars | Strict config schema validation, canonical JSON hashing, `os.replace` + `fsync`, Eval firewall assertions | `run_config.json`, `env_lock`, `provenance.json`, `SHA256SUMS` | hashlib, json, stdlib/pydantic | Schema rejection, atomic write/corrupt-load fail-closed, SHA-256 `entry_id` collision test | Hard-fail on checksum/schema/commit mismatch | Shared (`provenance/`, `config/`) |
| 15 | **Resource & Experiment Orchestrator** | Experiment grid config, free-disk/RAM thresholds, checkpoint state | Executed run grid, per-stage RSS/swap/disk/time logs, resume state | One category at a time, enforce disk gates (incl. `R_chunk` temp-score headroom!), orphan-temp cleanup, safe resume | `orchestrator_state.json`, `resource_telemetry.jsonl` | stdlib + `vm_stat`/`psutil` | Crash-resume test, free-disk gate refusal, temp-cleanup on simulated exception | Pause cleanly at `<25 GB` free or high swap | Standalone CLI (`experiments/runner.py`) |
| 16 | **Reporting & Visualization** | `summary_tables.csv`, `statistical_report.json`, telemetry summaries | Static SVG/PNG figures & Markdown tables | Read-only generation from saved artifacts (no metric recomputation) | `figures/*.svg`/`png`, `tables/*.md` | matplotlib (optional) | Visual cross-check vs CSV tables | Warn/fail if artifact missing | Standalone (`reporting/plots.py`) |

---

## 6. Hardware, Storage, Dynamic-Memory Cost Model & Exact Batched Eval Strategy

**Target machine (user-reported; NOT locally measured):** MacBook Air M2, 8 GB unified memory, 256 GB SSD. All figures below are **`THEORETICAL REASONING` upper bounds/formulas**, **NOT** measured runtime or hardware results (`REQUIRES HARDWARE MEASUREMENT`).

### 6.1 FP32 Patch-Byte Formulas (`1024-D FP32 = 4,096 B = 4 KiB` / patch)

| Aspect Geometry (`mult-16`) | `layer2` Grid (`÷8`) | Patches/Img (`P`) | FP32 Bytes/Img | `Fit=20` Coreset (`10%`, `|M0|`) | `Fit=40` Raw Matrix |
|---|---:|---:|---:|---:|---:|
| `224 × 224` (1:1) | `28 × 28` | `784` | **`3.06 MiB`** | `1,568` (`6.13 MiB`) | `31,360 × 1024` (`122.5 MiB`) |
| `224 × 288` (5:4) | `28 × 36` | `1,008` | **`3.94 MiB`** | `2,016` (`7.88 MiB`) | `40,320 × 1024` (`157.5 MiB`) |
| `224 × 336` (3:2) | `28 × 42` | `1,176` | **`4.59 MiB`** | `2,352` (`9.19 MiB`) | `47,040 × 1024` (`183.8 MiB`) |
| `224 × 400` (16:9) | `28 × 50` | `1,400` | **`5.47 MiB`** | `2,800` (`10.94 MiB`) | `56,000 × 1024` (`218.8 MiB`) |

*(Actual VisA aspect ratios & retained counts are `REQUIRES DATASET AUDIT`.)*

### 6.2 Complete Dynamic-Memory (`M_dyn`) Scoring Cost Model (`THEORETICAL REASONING` — Upper Bounds!)

Let: `P` = patches/image, `d = 1024`, `M0` = immutable coreset size, `M_dyn(t) ≤ 900` = dynamic bank size (`B=30 × 30`), `N_stream` = stream images (Tier A max `400`), `N_eval` = eval images (Tier A max `300 = 240 + 60`). One GEMM-equivalent multiply-add = `1 MAC = 2 FLOPs` (ignoring negligible norm/clamp/min overhead).

**Illustrative reference geometry:** `224 × 336` (`P = 1,176`, `d = 1,024`, `|M0| = 2,352` for `Fit=20`, `|M_dyn|_max = 900`):

- **Single-image worst-case dynamic query:**
  $$P \times |M_{\text{dyn}}|_{\max} \times d = 1{,}176 \times 900 \times 1{,}024 = 1{,}083{,}801{,}600\text{ MACs} \approx \mathbf{1.084\text{ GMACs}}\ (\mathbf{2.168\text{ GFLOPs}})$$
  *(Compare: one-time query vs `M0` at `Fit=20` is `1,176 × 2,352 × 1,024 = 2.832 GMACs`; at `Fit=40`, `5.665 GMACs`.)*

| Cost Component | Operation-Count Formula | Illustrative Upper Bound (`224×336`, Tier A, `|M_dyn|=900`) | Scaled Across `S=5` / `S=10` (1 Fit, `240S` Adaptive) | Dominant Bottleneck? |
|---|---|---|---|---|
| **1. Cached `d2(p, M0)` precompute** (once per `(cat, seed)`) | `(N_stream + N_eval) · P · |M0| · d` | `700 × 2.832 GMACs =` **`1.98 TMACs`** (`Fit=20`) / `3.96 TMACs` (`Fit=40`) per `(cat, seed)` | `5 × S`: `49.6` / **`99.1 TMACs`** (`Fit=20`; saves **`48×`** vs naive `2,039 TMACs` on Eval alone at `S=10`!) | Moderate (eliminated from per-run loop by caching!) |
| **2. Closed-loop stream scoring `d2(p, M_dyn)`** (per closed-loop run) | `Σ_{t=1}^{N_stream} P · |M_dyn(t)| · d ≤ N_stream · P · 900 · d` | **`≤ 433.5 GMACs`** (`867.0 GFLOPs`) per closed-loop run *(note: common-queue half needs **0** `M_dyn` queries to form its Frozen-A queue!)* | Closed-loop half (`120S` runs): `S=5` **`≤ 260.1 TMACs`**, `S=10` **`≤ 520.2 TMACs`** *(loose all-400-at-900 bound: `520.2` / `1,040.4 TMACs` if charged to all `240S`!)* | **YES — co-dominant compute bottleneck!** (Real Arm D `|M_dyn|` & partial-run growth will be smaller; `REQUIRES HARDWARE MEASUREMENT`.) |
| **3. Final-state Eval `d2(p, M_dyn)`** (per adaptive run; naive vs batch-union) | `N_eval · P · |M_dyn_final| · d ≤ N_eval · P · 900 · d` | **`≤ 325.1 GMACs`** (`650.3 GFLOPs`) per run (`7.80 TMACs` for 24 core runs; `15.61 TMACs` for 48 core+OFAT runs per `(cat, seed)`) | All `240S` adaptive runs: `S=5` **`≤ 390.2 TMACs`**, `S=10` **`≤ 780.3 TMACs`** (`1,560.7 TFLOPs`!) — *lossless exact-ref union `U = ⋃ M_dyn(r)` inside a `(cat, seed)` batch reduces repeated vector matmuls when queues overlap!* | **YES — dominant Eval compute bottleneck!** (Lossless `U` reduction factor depends on real queue overlap; unmeasured!) |
| **4. Quarantine matching (Arm D only)** | `≤ 297,000 · d` (exact worst-case 30-step sum: `30·(0+…+14)·30 + 15·450·30`) | **`0.304 GMACs`** (`0.608 GFLOPs`) per run (**`0.070%`** of one closed-loop stream upper bound!) | `80S`–`160S` Arm D runs: `< 0.5 TMACs` total | **No — completely negligible** |
| **5. Eval feature-shard reading & reuse** | `N_eval · P · d · 4 B` per pass (`~1.35 GiB`/cat at 300 imgs) | **Naive (1 read/run):** `48 × 1.346 = 64.6 GiB` read per `(cat, seed)` → `~3.15 TiB` at `S=10`!<br>**Batched (`R_chunk=24` or `48`):** `1–2` passes = **`1.35–2.69 GiB`** per `(cat, seed)` → **`~67.3–134.6 GiB`** at `S=10`! | **24×–48× SSD read reduction** | Mitigated completely by batching |

> **Critical takeaway (NOT measured speed):** The M2 throughput (GFLOP/s) on FP32 BLAS/Accelerate under fanless thermal throttling is **`REQUIRES HARDWARE MEASUREMENT`** — this document makes **zero** claim about seconds/run! What the math *proves* is that **`d2(p, M_dyn)` matmuls dominate CPU time by >1,000× over quarantine matching**, so **`S9` MUST benchmark full closed-loop Stream + full batched Eval including `M_dyn` queries (and measure actual `|U|` union size)** before locking `OD-14` (`S=5` vs `10`) and `OD-13` (`Fit-40`).

### 6.3 Exact Batched Eval & Exact Pixel AP Procedure (Zero Histograms, Zero Quantization!)

To read each Eval shard once per batch chunk *without* keeping all full-resolution pixel maps in RAM or persisting `53–105+ GiB` of maps on SSD:

1. **Pre-run / chunk setup (bounded RAM & temp disk):**
   - For a `(cat, seed)` batch of `R` adaptive runs (`R = 24` core or `48` core+OFAT), partition into chunks of size `R_chunk` based on verified free temp disk (e.g., `R_chunk = 8` uses `~711 MiB` temp disk; `R_chunk = 24` uses `~2.04 GiB`; `R_chunk = 48` uses `~4.06 GiB` at `300` imgs × `224×336` FP32!).
   - Build the **lossless read-only union bank** `U = ⋃_{r ∈ chunk} M_dyn(r)` keyed strictly by exact `(image_id, patch_idx)` reference (plus map `idx_list[r]` pointing each run to its exact subset of `U`). Bit-exact identical distances to scoring each `M_dyn(r)` separately!
   - Write the canonical Eval canvas binary ground-truth masks (`uint8`, `0`/`1`) **once** to `tmp_labels.bin` (`21.53 MiB` for `300 × 224 × 336`). Open `R_chunk` unbuffered append handles `tmp_scores_<run_id>.bin` (raw IEEE-754 **FP32** — **zero quantization, zero binning!**).
2. **Single-pass Eval shard streaming loop (for each Eval image `x` in deterministic order):**
   - Load **one** Eval image shard (`[P, 1024]` FP32, `~4.59 MiB`) and its cached `d2_M0(x)` (`[P]` FP32, `~5.47 KiB`).
   - Compute `D_U = d2(P_x, U)` **once** in chunked FP32 (peak `< 50 MB`).
   - For each run `r` in the chunk:
     - `d2_r = min(d2_M0(x), min_{u ∈ idx_list[r]} D_U[:, u])` (guarantees IEEE-754 `d2_r ≤ d2_M0(x)`!).
     - Record image-level score `s_r(x) = max(d2_r)` into RAM (`[N_eval]` FP32 = `1.2 KiB`/run!).
     - Reshape `d2_r` to `(H_g, W_g)`, upsample to `(H, W)` and apply pinned Gaussian `σ=4` (`294 KiB` FP32 — tiny!).
     - Append the raw contiguous FP32 flattened map (`[H·W]` bytes) directly to `tmp_scores_<run_id>.bin` (never retain maps in RAM across images or runs!).
   - Close all `tmp_scores_<run_id>.bin` handles and release `U`.
3. **Exact per-run Pixel AP (and optional Pixel AUROC) via tie-grouped descending sort:**
   - Process **one run `r` at a time**, reading `tmp_scores_<run_id>.bin` (`86.13 MiB`) and `tmp_labels.bin` (`21.53 MiB`):
     - **In-memory exact sort path** (when `13 × N_px ≤ RAM_budget`, e.g., `22.6M` px → `~280 MiB` total for FP32 scores + uint8 labels + int64 `argsort`!): perform exact stable argsort descending by FP32 score; group **every tied distinct FP32 score** (`s[i] != s[i−1]`); accumulate `TP_k`, `FP_k` in `int64`; compute **`AP = Σ_k (R_k − R_{k−1}) · P_k` in `float64`** (mathematically identical to `sklearn.metrics.average_precision_score(y_true, y_score)`!). Hard-fail/flag if `total_pos == 0`.
     - **Bounded-RAM external-sort fallback** (if a high-aspect category exceeds `RAM_budget`): stream `(score_fp32, label_u8)` in fixed blocks (e.g., `5M` px ≈ `25 MiB`), sort each block descending into temp sorted runs (exact FP32 + uint8 — **zero approximation**!), run a streaming exact `K`-way min/max-heap merge that coalesces **all tied FP32 scores across run boundaries** before emitting `(distinct_score, total_cnt, pos_cnt)` to the same `float64` AP accumulator!
   - Persist **only** scalar metrics (`metrics.json`) and image-level scores (`eval_scores.npz`: `~2.8 MiB` for all `2,450` runs at `S=10`!).
   - **`unlink()` `tmp_scores_<run_id>.bin` immediately** after run `r`'s metrics are written; **`unlink()` `tmp_labels.bin` and external-sort temp files inside a `try/finally` block** at chunk/batch exit (and purge orphan `*.tmp_eval_*` files on runner startup!).
4. **Required validation:** Synthetic fixture test confirming exact numerical match (within `float64` rounding, `≤ 1e-12`) against naive `sklearn.metrics.average_precision_score` on **deliberate score ties (including boundary ties across external-sort chunk splits!), all-zero normal images, and single-pixel defects**; plus equivalence check between union `U` scoring and naive per-run `d2(p, M0 ∪ M_dyn)`.

### 6.4 Stage-by-Stage Storage, Memory & Execution Summary

| Stage | RAM / Unified Mem | Persistent Disk | Bottleneck | Backend | Caching / Mode |
|---|---|---|---|---|---|
| **Raw VisA + masks** | `< 200 MB` | Multi-GB (`REQUIRES DATASET AUDIT`) | SSD free space | CPU | Outside Git; keep hash manifest |
| **Pre-partition `Process B-dup`** | `< 1 GB` (`batch=1` global descriptor) | `< 100 MiB` disposable | One-time pass | CPU or MPS | Discard descriptors after `S4` |
| **Decoded images (PatchCore)** | `< 100 MB` (`batch=1`) | `0 B` (on-the-fly) | Pillow CPU | CPU | None |
| **Backbone `WRN50-2` (`Process B-ext`)** | Weights ~275 MB + MPS/act overhead (unmeasured) | ~275 MB checkpoint | Unified RAM / thermals | **MPS vs CPU** (1 backend for study!) | Sequential `batch=1`, category-wise |
| **FP32 Patch Shards** | `< 50 MB`/write; **`memmap` read** (NEVER load full `4.6 GiB` cat!) | `~3–5 GiB`/cat illustrative (`15–25 GiB` 5 cats; skip `Reserve`/dups!) | **256 GB SSD!** | N/A | 1-cat-at-a-time if `25–54 GB` free; `<25 GB` hard stop |
| **Coreset (`Fit=40`)** | `122–219 MiB` raw + `27 MiB` 128-D proj (**NO `N×N` `11.7 GiB` matrix!**) | `< 15 MiB`/seed (`M0`) | CPU GEMM | **Torch CPU** | Cache `M0` per `(cat, seed)` |
| **Logs & `M_dyn` refs** | Streaming write | Sparse refs `≪ 2 GiB`; JSONL `~0.6–6 GiB` illustrative | Minor disk | CPU | Compress completed logs if needed |
| **Batched Eval temp** | `~280–450 MiB` sort + `< 100 MB` streaming | **Temp only:** `0.7–4.1 GiB` (`unlink()`d immediately!); **0 persistent maps!** | `M_dyn` BLAS matmul | **NumPy CPU** | `R_chunk` bounded; image scores `< 3 MiB` total |

> **Free isolated parity option:** Paid cloud hardware is **not** mandatory. For the small `S5` upstream `patchcore-inspection` + `faiss-cpu` fixture check (5–10 images, NOT VisA), use an isolated local venv or a free-tier Linux CPU runner (GitHub Actions / Google Colab CPU).

---

## 7. Complete Dependency-Aware Implementation Roadmap (`S0`–`S14`, Draft — NOT Approved)

*(Consolidates legacy `M0`–`M11` and stray `"Stage 5"`/`"Stage 6"` references. **Zero cycle:** `S3` uses independent `Process B-dup`; `S6` depends on `S4` AND `S5`!)*

```mermaid
flowchart LR
    S0["S0: Lit, Specs & Pre-Data Lock (v0.9)"] --> S1["S1: Env Foundation & Mac Baseline"]
    S0 --> S2["S2: Dataset Rights & Acq Plan"]
    S1 --> S3["S3: VisA Inventory & Independent Dup Audit"]
    S2 --> S3
    S3 --> S4["S4: Splits, OD-08/11/19 & Manifests (v0.95)"]
    S1 --> S5["S5: Upstream Pin & Golden Fixture"]
    S4 --> S6["S6: Full PatchCore Extraction & Parity"]
    S5 --> S6
    S6 --> S7["S7: M0 Coreset, Cal & d2_M0"]
    S1 --> S8["S8: Synthetic Algo Verification"]
    S7 --> S9["S9: Sim Engine, M_dyn Bench & Exact Eval"]
    S8 --> S9
    S9 --> S10["S10: E2E Dry Run & Firewall (v1.0-pilot)"]
    S10 --> S11["S11: Disjoint Pilot (G1–G3)"]
    S11 --> S12["S12: Confirmatory Runs (v1.0-confirm / v1.1)"]
    S12 --> S13["S13: Stats, Repro Audit & Report"]
    S13 --> S14["S14: Portfolio Packaging"]
```

| Stage (legacy) | Objective | Why Here | Prereqs | Exact Tasks & Subtasks | Key Artifacts | Validation & Tests | Acceptance Criteria | Failure / Fallback | OD / Protocol Version | Reviewers | Owner Gate? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **S0 — Lit & Pre-Data Spec Closure** *(M0)* | Verify full primary PDFs, close Group-A reasoning specs, fix stale docs, lock *data-dependent selection procedures* | Eliminates novelty traps & moving specs without pretending data-dependent choices are resolved | Owner authorizes `S0` | 1. Full-PDF matrix check (CLEANCON v2, Abbas v1+, Online-InReaCh, MeDS, SoftPatch/+, DMAD, verify `Online-GLAD`).<br>2. Lock `common-queue`=Frozen A, SHA-256 `entry_id`, ROC `>`, 3-tuple promos, exact Pixel AP, bootstrap order, `OD-01`, `OD-03` (incl. `tau_patch<=0` hard-fail!), `OD-12`, `OD-16`, `OD-21`, `M_dyn` dedup (`OWNER DECISION`), `OD-18` descriptor & tie-break procedure, hardened G3 formula structure.<br>3. Fix §14 stale docs & unify roadmap numbering.<br>4. Tag **`protocol-v0.9-pre-data`** (explicitly listing still-open data/hardware items!). | Updated `docs/*`, `04_SOURCE_REGISTER.md`, tag `protocol-v0.9-pre-data` | Cross-doc consistency & SHA256SUMS; independent diff review | All reasoning-resolvable specs closed; data-dependent *procedures* locked | Hold `v0.9` until conflicts resolved | Preserves `OD-02/04/05/06/07/10/18/23`; `OD-08/11/19/13/14/15` remain procedure-locked | Gemini, Claude, ChatGPT, Antigravity | **YES — Pre-Data Lock (`v0.9`)** |
| **S1 — Env Foundation & Local Baseline** *(M1)* | Measure target Mac baseline, build single no-FAISS venv, scaffold config/provenance | Grounds disk/OS/RAM facts before downloads | `S0` + impl auth | Measure macOS/arch/`df -h`/idle RAM/swap; lock deps; update `.gitignore` (`.bin`, `.h5`, `.pkl`, `.joblib`, `/logs/`); scaffold `config/` + `provenance/` + atomic cache. | `pyproject.toml`, lockfile, `env_baseline.json` | Clean install, config rejection, atomic/corrupt-load fail-closed, 0 data in Git | Tests green; `≥25 GB` free disk | `<25 GB` free → halt for disk plan | None | Antigravity, ChatGPT | **YES — Impl Auth** |
| **S2 — Dataset Rights & Acq Plan** *(M2a)* | Verify VisA official download, size, CC BY 4.0 terms, external `DATA_ROOT` | Legal & disk gate before multi-GB download | `S0`, `S1` | Verify AWS/Spot-Diff links, expected layout, free SSD margin; decide `OD-20`. | `acquisition_plan.json` | URL/license/free-space checks | Owner approves download | External volume or defer | `OD-20` | Antigravity, ChatGPT | **YES — Download Auth** |
| **S3 — Inventory & Independent Pre-Partition Dup Audit** *(M2b; legacy "Stage 5")* | Acquire VisA, audit integrity/modes/masks, run **independent `Process B-dup`** descriptor retrieval + complete-linkage | Supplies verified `N_eff`/`A_eff`, mask stats & mode stats **without touching `S6`!** | `S1`, `S2` | 1. Archive SHA-256 + internal `LICENSE`/CSV inspection.<br>2. Process A raw/RGB SHA-256 + pHash/dHash + dims/modes/EXIF/mask stats.<br>3. **`Process B-dup`:** independently pinned global descriptor (NOT PatchCore!).<br>4. Calibrate high/med/low similarity bands blind to Eval; aligned residuals + manual review (distinguishing same-specimen vs shared-template!); deterministic complete-linkage (`OD-18`) + cross-label/cross-subtype adjudication. | `raw_inventory.parquet`, `threshold_calibration.json`, `manual_review.csv`, `stage3_audit_report.md` | 100% pairing, 0 silent decode drops, deterministic tie-break replay, diameter bound check | Complete raw vs dedup report, `pcb3` status, mask/mode exception tables | Unexpected alpha/mode → hold for `OD-19`; template over-merge → tighten `θ_diam` | Generates evidence for **`OD-11`, `OD-19`, `OD-08`** | Antigravity, ChatGPT | **YES — Audit Sign-Off** |
| **S4 — Verified Partitions, Data-Dependent ODs & Manifests** *(M2c)* | Finalize `OD-11`, `OD-19`, `OD-08` from `S3` counts/stats only; emit signed splits | Locks `Eval` firewall before any model score exists | `S3` | Discard `dup_descriptors.npy`; finalize `OD-11`/`OD-19`/`OD-08` using `S3` evidence only (zero scores!); canonical rep (`OD-07`), `order_key` (`split_seed=0`, `OD-10`), `OD-06` + Capsules `N_eff≥140` guard; emit signed `cluster_manifest.json` & `split_manifest.json`. Tag **`protocol-v0.95-split-locked`**. | `cluster_manifest.json`, `split_manifest.json`, tag `protocol-v0.95-split-locked` | 0 cross-partition clusters, exact count sums, `Fit-20 ⊂ Fit-40`, `pilot ∩ confirm == ∅` | Manifests hashed; eligibility flags approved | Flag ineligible (`k=0`/`k≤16`); never substitute post-hoc | Locks **`OD-08`, `OD-11`, `OD-19`** | ChatGPT, Claude | **YES — Split Lock (`v0.95`)** |
| **S5 — Upstream PatchCore Pin & Golden Fixture** *(M3a)* | Pin 40-char `patchcore-inspection` commit & generate golden reference tensors | Prevents PatchCore-by-prose drift; isolated from VisA splits | `S1` | Pin 40-char SHA + hashes (`patchcore.py`, `common.py`, `sampler.py`, `backbones.py`); verify `unfold`/`layer3→2`/pooling/Gaussian/RNG; generate 5–10 img fixture in isolated FAISS venv or free Linux CPU runner. | `upstream_pin.json`, `upstream_diff.md`, `tests/fixtures/golden_ref.npz` | Reproducible ref; zero FAISS in main venv | Exact commit, hashes, RNG & golden arrays locked | Free Linux CPU runner if local FAISS fails | `OD-20` (optional MVTec) | Antigravity, ChatGPT | No (unless upstream diverges) |
| **S6 — Full PatchCore Extraction, Parity & Timing** *(M3b)* | Extract `layer2+layer3` `1024-D` shards strictly for `S4` manifests; lock CPU vs MPS | Depends acyclically on `S4` + `S5`; measures real bytes/img & thermals | `S4`, `S5` | Implement `preprocess.py`, `backbone.py`, `patches.py`, atomic `cache.py`; CPU parity vs `golden_ref.npz`; MPS vs CPU parity on Fit/Cal sample (never Eval labels!); measure RSS, swap, thermals, bytes/img; extract pilot shards (or 1 cat at a time). | `parity_report.json`, `hardware_benchmark.json`, shard cache + SHA-256 | CPU rel-L2 `≤1e-6`, MPS `≤1e-4` & 0 flips (pinned denom), cache round-trip | ONE backend locked for whole study; real bytes/img logged | MPS fails → lock CPU-only; `<55 GB` free → 1-cat-at-a-time | Feeds `OD-14`/`OD-15` | Antigravity, ChatGPT | **YES — Backend Lock** |
| **S7 — M0 Coreset, Cal & `d2_M0` Cache** *(M4)* | Build immutable `M0`, Cal-only `τ₀/τ_patch/ε_corr`, precomputed `d2_M0` | Establishes baseline parity & removes `M0` recompute from per-run loop | `S4`, `S6` | Chunked CPU coreset (`M0.flags.writeable=False`); Cal-only `method="higher"` + `OD-02` + `OD-03` (incl. `tau_patch<=0` hard-fail); cache `d2_M0` + `top30` for Cal/Stream (lazy Eval). | `m0_*`, `cal_*`, `d2_m0_*` | Upstream score/map parity, SciPy `cdist` `≤1e-5` & 0 flips, `n=100/150` indices, 0 Eval IDs | Parity green; `OD-03` status logged | Nondeterm coreset → audit RNG; `tau_patch<=0` → halt for owner | Exercises `OD-03` if fired | Antigravity, ChatGPT | No (unless `OD-03` fires) |
| **S8 — Pure Synthetic Algorithm Verification** *(M6/M7 core)* | Verify quarantine, rank-then-gate, arms, CRN, exact Pixel AP & bootstrap *synthetically* | Kills logic bugs in ms with zero VisA/Torch cost | `S1` (parallel to `S2`–`S7`!) | Pure NumPy `quarantine.py`, `policies.py`, `reviewer.py`, `metrics.py`, `stats.py`. Test **16 edge cases**, **invariants 1–16**, **duplicate `entry_id` hard-fail**, **exact tie tests (SHA-256 `entry_id` + score ties)**, exact Pixel AP (in-memory & external sort!) vs `sklearn`, 3-tuple promos, ROC `>`, bootstrap order. | `tests/unit/*`, `tests/synthetic/*` | 100% pass of 16 edge cases, dup-ID crash, exact ties, Pixel AP `≤1e-12` vs `sklearn`, bitwise replay | Zero failed invariants | Stop & fix spec/code | Validates `S0` specs | Claude, Antigravity | No |
| **S9 — Sim Engine, Full `M_dyn` Benchmark & Batched Eval** *(M5+M6+M7; legacy "Stage 6")* | Wire `d2_M0` + `OD-23` + Frozen-A common queue + exact batched Eval + crash-resume; **benchmark full `M_dyn` cost!** | Measures real dynamic-memory matmul wall time (stream + Eval + Pixel AP + union `|U|`) **before locking `S` (`OD-14`) & `Fit-40` (`OD-13`)!** | `S7`, `S8` | Implement `queue.py`, `runner.py`, exact chunked Pixel AP (§6.3), `try/finally` temp cleanup. Benchmark **1 full pilot `(cat, seed)` block** (all **24 core + 24 OFAT = 48 adaptive runs**): closed-loop stream `d2(p, M_dyn)`, batched Eval `d2(p, U)`, exact Pixel AP sort/cleanup, peak RSS/swap/temp disk! Extrapolate `125S` / `245S` / `Fit-40` vs `T_budget`. | `runtime_extrapolation.md`, crash-resume logs, `union_reduction_stats.json` | Kill-resume identical output; union vs naive Eval exact match; temp files deleted = 0 left; RSS/swap within 8 GB | Measured ms/run incl. `M_dyn` matmuls; owner locks **`OD-13`, `OD-14`, `OD-15`**, **`OD-09`** (incl. G3 absolute floor!), **`OD-17`** | Exceeds `T_budget` → owner pre-declares `S=5` / `Fit-40` subset *before* pilot/confirm | Locks **`OD-09`, `OD-13`, `OD-14`, `OD-15`, `OD-17`** | Antigravity, ChatGPT | **YES — Budget, `S` & Pilot Lock (`v1.0-pilot`)** |
| **S10 — E2E Dry Run & Eval Firewall Audit** | Run tiny synthetic 2-category E2E + verify Eval firewall | Catches wiring or leakage bugs pre-pilot | `S9` | Full CLI round-trip (raw → split → extract → M0 → Cal → sim → batched exact Eval → bootstrap → plots); assert confirmatory Eval never opened. | `tests/e2e/*`, `firewall_audit.log` | Double-run bitwise discrete replay; negative leakage tests | Zero leakage, 0 orphan temp files | Fix before `S11` | None | ChatGPT, Antigravity | No |
| **S11 — Disjoint Pilot Validation (`G1`–`G3`)** *(M8)* | Execute 2-category pilot (`372` core; Fit-20 gates = `186`; optional OFAT) | Tests `G1` exposure, `G2` `Π(100)`, hardened `G3` anti-freeze (common-queue primary + closed-loop diag) | `S9`, `S10`, `v1.0-pilot` | Full telemetry (`E(r0)`, geometric vs realized support, 3-tuple promos, disposed-patch fate, `U_promo_D`, `N_promo_D`, `R_D_to_C`). Evaluate `G1`–`G3` per block + approved aggregation. | `pilot_results/`, `pilot_gate_report.md` | Exact gate arithmetic, zero-denom checks, block tables | All gates PASS → tag **`protocol-v1.0-confirmatory-frozen`**; else STOP/diagnose (amendments bump `v1.1` & keep pilot cats excluded!) | Failed gate → halt & diagnose; NEVER tune on confirmatory Eval! | `REQUIRES PILOT EVIDENCE` | ChatGPT, Claude, Gemini | **YES — Go/No-Go (`v1.0-confirmatory` / `v1.1`)** |
| **S12 — Confirmatory Experiments** *(M9)* | Run 5-cat locked matrix (`125S` core / **`245S` overall w/ OFAT** per Fit size + `OD-13` Fit-40 scope) | Produces locked confirmatory dataset | `S11` Go + frozen tag | Extract shards 1 cat at a time if needed; checkpointed sim runs; batched exact Eval (`R_chunk`, immediate `unlink()`); archive manifests/logs/`eval_scores.npz`/`metrics.json`. | `confirmatory_results/` (outside Git) + hashes | 0 missing cells, checksum integrity, 0 orphan temp files | 100% predeclared grid complete; 0 substitutions | Resume checkpoint; corrupt shard → halt | Frozen at `S11` | Antigravity, ChatGPT | No (only on anomaly) |
| **S13 — Statistical Analysis & Replay Audit** *(M10)* | Compute predeclared estimands, Level-1/2/3 uncertainty, ablations, clean replay | Converts artifacts to audited scientific findings | `S12` | Run `stats.py` from saved outputs only; report `Δ_primary`, `Π(η)`, `D−C`, `X−A`, per-cat/seed, sign consistency, worst-cat, quarantine diagnostics, OFAT; clean replay of 3–5 random runs. | `analysis_outputs/`, `reproducibility_audit.md` | Replay diff = 0 on discrete events; Eval-leakage log audit | Independent reviewer verifies headline numbers from artifacts | Report negative/starved/inconclusive findings honestly | None | ChatGPT, Claude, Antigravity | **YES — Results Sign-Off** |
| **S14 — Report & Portfolio Packaging** *(M11)* | Deliver report/manuscript, static figures, reproducible README, optional release | Durable verifiable output without unnecessary UI/service bloat | `S13`, `OD-22` | Final report (threats, negative findings, verified literature matrix); static plots/tables; secret/data/license scan; optional static HTML viewer. | `REPORT.md`, `figures/`, release tag | Repro walkthrough, link/secret scan | Every claim traces to script + artifact hash | Keep private (`OD-22`) if needed | `OD-22` | All | **YES — Release Auth** |

### Staged Protocol Versioning & Freeze Rules (No Premature "Full Freeze" in `S0`!)

Do **NOT** claim the entire protocol is frozen in `S0` while dataset-dependent (`OD-08`, `OD-11`, `OD-19`) and hardware-dependent (`OD-13`, `OD-14`, `OD-15`) decisions remain open! Use **four explicit versioned tags** with owner signature, date, Git SHA, and `SHA256SUMS.txt`:

| Tag / Version | Issued After | What Is **Locked** | What Remains **Procedure-Locked Only (Still Open)** |
|---|---|---|---|
| **`protocol-v0.9-pre-data`** | `S0` | All reasoning-resolvable specs (`OD-01`, `OD-03`, `OD-12`, `OD-16`, `OD-21`, `common-queue`, `entry_id`, exact Pixel AP, ROC `>`, 3-tuple promos, bootstrap, `M_dyn` dedup), literature matrix, approved `OD-02/04/05/06/07/10/18/23`, **and deterministic selection rules** for data/hardware ODs. | `OD-08`, `OD-11`, `OD-19` (await `S3` counts/modes); `OD-13`, `OD-14`, `OD-15` (await `S6`/`S9` timings); `OD-09` numeric floors / `OD-17` margins (must close pre-`S11`/`S12`). |
| **`protocol-v0.95-split-locked`** | `S4` | Adds `OD-08` (2 disjoint pilot categories), `OD-11` (mask resize), `OD-19` (mode/alpha exceptions), `OD-18` `θ_diam` calibrated blind to Eval, and signed `cluster_manifest.json` / `split_manifest.json`. | `CPU`/`MPS` backend lock (`S6`), `OD-13`/`OD-14`/`OD-15` (`S9`), `OD-09`/`OD-17` pre-pilot lock. |
| **`protocol-v1.0-pilot-ready`** | `S9`/`S10` | Adds `S5` 40-char upstream commit, `S6` backend lock, `S9` measured `T_budget` (`OD-15`), `S` (`OD-14`), `Fit-40` scope (`OD-13`), hardened `OD-09` G1–G3 numeric thresholds, and `OD-17` primary rule/margin. | Pilot execution (`S11`) has not yet run. |
| **`protocol-v1.0-confirmatory-frozen`** *(or **`v1.1`** if amended)* | `S11` Go | Full confirmatory freeze prior to touching any confirmatory `Eval` score. Signed with owner approval, date, SHA, and manifest checksums. | **Zero open scientific parameters.** Any subsequent change requires a formal controlled amendment (`v1.1`, `v1.2`, …): issue ID, old→new values, motivating evidence, **explicit certification of whether pilot or confirmatory Eval was visible**, affected hypotheses/caches/runs, owner signature, date, and new Git tag. *(If pilot outcomes drove an amendment, pilot categories stay permanently excluded from confirmatory claims; if confirmatory Eval was ever inspected, affected data become development data and cannot support a fresh confirmatory claim!)* |

---

## 8. Testing and Validation Matrix

| Test Layer | Primary Components | Concrete Evidence That Proves Correctness | What These Tests **CANNOT** Prove |
|---|---|---|---|
| **1. Pure unit tests** | Config, hashing, `preprocess`, quantiles, `rank-then-gate`, `OD-02`/`OD-03`, ROC `>`, CRN RNG | Hand-computed fixtures (`n=100/150` `method="higher"`, ties, `floor(x+0.5)`, `M_cal=29/19`, `M_cal<2 → OD-03`, **`tau_patch <= 0` hard-fail!**) | Upstream PatchCore faithfulness; real VisA behavior |
| **2. Synthetic state-machine tests** | Quarantine (`quarantine.py`), policies A–D, FIFO queue | All **16 synthetic edge cases** + **16 invariants** + **duplicate `entry_id` hard-fail test** + **exact tie-break tests** (distinct SHA-256 `entry_id`s on identical FP32 distance; identical patch distances) + canonical SHA-256 `entry_id` serialization test + `|Q|≤450`, `created≤900`, `E(r0)`, disposal fate, original-vector byte equality | Whether `m=2`/`TTL=15` starves or stops real defects on VisA |
| **3. Dataset integrity tests** | Inventory, `Process B-dup`, complete-linkage, splits | 100% pairing; **deterministic complete-linkage tie-break replay** under shuffled input rows; **same-specimen vs shared-template synthetic check**; zero cross-partition `cluster_id`; sum = `N_eff`/`A_eff`; `Fit-20 ⊂ Fit-40`; Capsules `N_eff≥140` guard; `OD-06` (`49/50/51`); `pilot ∩ confirm == ∅` | Whether complete-linkage caught all lighting/pose-shifted same-specimen captures |
| **4. Golden feature tests** | `backbone.py`, `patches.py` | Match vs `golden_ref.npz` from pinned `patchcore-inspection` commit; `[P, 1024]` shapes for each `mult-16` geometry; checkpoint SHA-256 | Unseen defect morphologies / shift |
| **5. Numerical reference tests** | Distance backend, coreset, `RescaleSegmentor`, **exact Pixel AP**, union `U` | Chunked FP32 `d²` vs float64 `cdist`; `d²(p, M_t) ≤ d²(p, M0)`; MPS vs CPU rel-L2/max-abs + 0 flips; **union `U` vs naive `d²(p, M0∪M_dyn)` equivalence**; **exact Pixel AP (both in-memory sort AND external K-way merge) vs `sklearn` `average_precision_score` `≤1e-12` on deliberate ties (incl. chunk-boundary ties!), all-zero normal masks, & 1-pixel defects** | Statistical significance or industrial safety margins |
| **6. Integration tests** | `S7+S8+S9` boundaries | `Cal → d2_M0 → queue → reviewer → policy → quarantine → batched Eval` on miniature synthetic shards; Eval IDs rejected in `Cal`/sim; **`0` orphan temp files post-run** | Real-world swap scaling at `1,400` patches × `1,000` imgs |
| **7. End-to-end pipeline tests** | `S0`–`S13` CLI flow | Tiny synthetic 2-category archive completes end-to-end with zero manual edits | Real VisA performance or runtime |
| **8. Determinism / reproducibility tests** | Entire pipeline (fixed device + threads) | Two identical runs give identical IDs, SHA-256-matched discrete JSONL logs, metrics within tol; `OMP_NUM_THREADS` / `torch` thread pinning logged | Cross-OS / cross-GPU bitwise identity |
| **9. Failure / recovery tests** | Cache, runner, Eval temp cleanup | Corrupt shard sidecar → hard-fail; missing mask → hard-fail; GT field accessed by policy → hard-fail; killed mid-run → clean resume; simulated exception mid-Eval → `try/finally` deletes temp files; `<25 GB` free → refuses start | Hardware SSD failure |
| **10. Hardware / resource tests** | `WRN50-2`, coreset, **full `M_dyn` Stream + Eval + Pixel AP** | Measured RSS, swap delta, `vm_stat`, temp/persistent disk, thermals on **1 full pilot `(cat, seed)` 48-run block** (incl. actual `|U|` union size & Pixel AP sort time!) | Concurrent heavy user apps |
| **11. Scientific acceptance tests** | Pilot `G1–G3`, confirmatory `H1–H4`, anti-freeze | Realized D→N dose, `Π(100)`/`Π(30)`, `D−B` conditional CI, hardened G3 (`U_promo_D`, `N_promo_D`, `R_D_to_C`), 3-tuple promos, geometric vs realized support | Population generalization beyond 5 VisA cats or real human reviewers |

> **Principle:** A 100% green software test suite proves *implementation faithfulness*, **never** scientific validity, empirical power, or real-world safety.

---

## 9. Ranked Research and Engineering Risk Register

*(Qualitative likelihood only — zero fabricated numerical probabilities.)*

| Rank | ID | Category | Risk | Severity | Likelihood | Detectability | Early Warning Signal | Mitigation | Contingency | Stage |
|---:|---|---|---|---|---|---|---|---|---|---|
| 1 | R-01 | Quarantine starvation | `m=2, TTL=15, B=30` starves normal adaptation (shortened horizons on positions `16..30`, disposal loss, split-vote dilution → Arm D ≈ Frozen A) | **Critical** | High | High (`S11` G3) | `geometric ≫ realized`; `0/1`-vote expiries dominate; high `pending` at low `E(r0)` | Exact `E(r0)` + fate + split-vote telemetry; `m=1` (`+40S`); hardened G3 (`OD-09/17`) | Diagnose in `S11`; report negative finding honestly OR `v1.1` amendment (exclude pilot cats!) | `S0, S8, S11` |
| 2 | R-02 | Algorithmic / Power | Low D→N density at `B=30, η=15–30%` (~2.25–4.5 expected D→N/run) under-exposes H1 and recurrent-defect corroboration under `m=2` | **Critical** | High | Medium | Many seeds with `≤2` D→N reviews; wide `Π(η)` CI spanning 0 | Report realized dose; check G1/G2 in pilot; keep `m=1` (`+40S`); pre-decide if larger-`B` diagnostic belongs in `v0.9` | Report "insufficient exposure" instead of claiming "quarantine prevents poisoning" | `S0, S11, S13` |
| 3 | R-03 | Experimental runtime | **Dynamic-memory `d2(p, M_dyn)` matmuls** (`≤1,040 TMACs` loose Stream + `≤780 TMACs` Eval at `S=10`, 1 Fit, `224×336`) exceed `T_budget` under fanless M2 throttling | **High** | Medium–High | High (`S9`) | `S9` 48-run `(cat, seed)` benchmark extrapolates `> T_budget` | Lossless union `U = ⋃ M_dyn(r)` in Eval; `d2_M0` cache; **benchmark full `M_dyn` cost in `S9`** before locking `OD-13`/`OD-14` | Owner chooses `S=5` (`125S`/`245S`) or `Fit-40` subset *before* `S11`/`S12`; checkpoint/resume | `S6, S9` |
| 4 | R-04 | Literature / Novelty | High conceptual overlap with **CLEANCON** (arXiv:2608.23299), **InReaCh**, **Online-InReaCh** (TTL + online patch corroboration), **SoftPatch/+**, **MeDS** | **High** | Medium | Medium | Full-PDF `S0` review reveals narrower gap than framed | Complete full-PDF matrix in `S0` before `v0.9`; verify `Online-GLAD` identity; keep narrow claim | Reframe strictly as empirical evaluation of noisy HITL feedback under observable FIFO queue | `S0` |
| 5 | R-05 | Scientific validity | False promotion via recurring defects *or* `(D; N,N)` cross-label corroboration under loose `ε_corr` | **High** | Medium | High | 3-tuple promo logs show `(D; D,D)`, `(D; N,D)`, `(D; N,N) > 0` | Log 3-tuples, `M_cal`/ties, `α_sup ∈ {0.20, 0.30, 0.50}` (`+80S`) | Report trade-off honestly as core finding | `S0, S11, S12` |
| 6 | R-06 | Hardware / Storage | 256 GB SSD exhausted by raw VisA + shards + logs + Eval pixel maps (if persisted!) or orphaned chunk temp files | **High** | High (if unmitigated) | High | `df -h < 55 GB` (`<25 GB` hard stop) | **Zero persistent per-run pixel maps**; `R_chunk` temp files `unlink()`ed immediately (`try/finally` + startup purge); skip `Reserve`/dups | External SSD or 1-cat-at-a-time extract→run→delete with owner approval & hashes | `S1, S2, S6, S9` |
| 7 | R-07 | Hardware / Memory | 8 GB unified RAM swap/OOM from loading full cat patches (`~4.6 GiB`), naive `56k×56k` coreset (`11.7 GiB`), or full-RAM Pixel AP across 24 runs (`2.04 GiB`) | **High** | Medium | High | Rising swap / `vm_stat` / RSS `> 4 GB` | `memmap`/batch=1; chunked CPU coreset; 1-run-at-a-time exact Pixel AP + external-sort fallback; subprocess exit before next process | Close background apps; CPU-only extraction; reduce `R_chunk` | `S1, S6, S7, S9` |
| 8 | R-08 | Dataset integrity | Same-specimen leakage, **shared-template over-merging**, cross-label/cross-subtype dups, or `A_eff≤50` / `k≤16` disqualifying categories | **High** | Medium | High | `S3` dup calibration / count report flags anomalies | Independent `Process B-dup`, residual + manual review, deterministic complete-linkage tie-break, `OD-06` continuous rule | Flag insufficient categories; never substitute post-hoc | `S3, S4` |
| 9 | R-09 | Numerical parity | MPS/CPU or norm-expansion roundoff flips `d²(p, M_t) ≤ d²(p, M0)`, alarms, Pixel AP ties, or coreset indices | **Medium–High** | Medium | High | Parity diff `>` tol or any flip in `S6`/`S7`/`S8` | Pin upstream SHA, `min(d²_M0, d²_Mdyn)`, 1 backend for whole study, float64 `cdist` + exact Pixel AP vs `sklearn` | CPU-only entire study; free Linux CPU runner for FAISS fixture | `S5, S6, S7, S8` |
| 10 | R-10 | Statistical validity | 5 purposive categories, `Eval_A=50`, fixed `split_seed=0`, G3 Branch-2 loophole allowing spurious wins | **Medium–High** | Medium | High | Sign reversals; D wins with tiny `N_promo_D` | Hardened co-joint G3 (`U_promo_D`, `N_promo_D`, `R_D_to_C`), Level-1/2/3 separation, no `n=5` Wilcoxon | Downgrade to descriptive/exploratory where CIs span 0 | `S0, S9, S11, S13` |
| 11 | R-11 | Software integration | Spec drift (`common-queue` undefined, `>=` vs `>`, `tau_patch<=0` → `eps=0`, `dup entry_id`, GT leak) | **Medium** | Medium | High | Failing `S8`/`S10` tests | Single canonical spec, `M0` `writeable=False`, `PolicyInput` type, dup-ID & `tau_patch<=0` hard-fails | Halt, fix, invalidate affected cache keys | `S0, S8, S10` |
| 12 | R-12 | Reproducibility | Mutable upstream `main`, unpinned NumPy/Pillow/threads, undocumented amendments | **Medium** | Low–Medium | Medium | Replay diff `≠ 0` | 40-char SHAs, lockfile, `OMP_NUM_THREADS`, staged tags `v0.9→v0.95→v1.0` | Event-log diff debug until root cause fixed | `S1, S5, S13` |
| 13 | R-13 | Scope creep | Premature UI, extra datasets (`MVTec AD2`, `ShiftBench`), ML tuning | **Medium** | Medium | High | Tasks outside `S0`–`S14` | Gate optional work post-`S13` | Defer to separate branch | All |
| 14 | R-14 | Portfolio presentation | Unverified claims, leaked data/weights, hidden negative results | **Low–Medium** | Low | High | Secret/data scan flags | Sanitized README, explicit limits, honest negative findings | Keep private (`OD-22`) | `S14` |

---

## 10. Final Deliverables and Portfolio Outcomes

### Essential Scientific Outputs (Core Definition of Done)
1. **Reproducible source repository** (`src/adaptivevision/`, `tests/`, lockfile, CLI runner, 0 data/weights/caches in Git).
2. **Staged, versioned protocol tags** (`protocol-v0.9-pre-data` → `v0.95-split-locked` → `v1.0-pilot-ready` → `v1.0-confirmatory-frozen` + signed amendments if any).
3. **Dataset audit & partition manifests** (raw counts, `Process B-dup` pin & threshold calibration, manual-review record distinguishing same-specimen vs shared-template, cross-label exclusions, `N_eff`/`A_eff`, `OD-06` arithmetic, signed `split_manifest.json` — no images redistributed).
4. **Pinned PatchCore reference** (40-char commit SHA, file SHA-256s, checkpoint SHA-256, VisA vs MVTec paths).
5. **Artifact provenance manifests** (cache keys, SHA-256 sidecars, `M0`/`Cal`/`d2_M0` metadata, hardware/OS/thread records).
6. **Test & parity evidence** (16 edge cases, dup-`entry_id`/exact-tie tests, CPU/MPS parity, `cdist` float64, union `U` equivalence, exact Pixel AP vs `sklearn`, `S9` full `M_dyn` benchmark, replay determinism).
7. **Experiment configs & pilot report** (hashes, seed derivations, hardened `G1`–`G3` report).
8. **Structured event logs & telemetry** (JSONL, 3-tuple promos, `E(r0)`, geometric vs realized support, disposed-patch fate, `U_promo_D`/`N_promo_D`/`R_D_to_C`, RSS/swap/disk/wall time).
9. **Evaluation & statistical results** (`eval_scores.npz`, `metrics.json`, `Δ_primary`, `Π(η)`, `D−C`, `X−A`, Level-1/2/3 uncertainty, sign consistency, worst-cat).
10. **OFAT sensitivity analyses** (`m=1` `+40S`, `α_sup ∈ {0.30, 0.50}` `+80S`, `Fit-40` per `OD-13`, closed-loop vs common-queue, `3×3` mask proxy).
11. **Threats-to-validity & primary-source literature matrix** (incl. honest negative/starved/inconclusive findings).
12. **Research report / manuscript** (reproducible commands, zero unverified claims).

### Optional Presentation Outputs (Post-`S13` Only)
Portfolio `README.md` with diagrams, static SVG/PNG plots (with CC BY 4.0 attribution check before showing any VisA image derivatives), optional read-only static HTML viewer (no React/FastAPI requirement).

---

## 11. Approved Decisions Preserved (28 December 2026 — Unchanged!)

All owner-approved decisions in [01_DECISION_REGISTER.md](../governance/01_DECISION_REGISTER.md) at commit `10389a9` remain **100% unchanged**:

| ID / Rule | Preserved Approved Value | Verification Note |
|---|---|---|
| **`OD-02`** | `α_sup = 0.20` primary; `0.30`, `0.50` sensitivity; §4b estimator (`method="higher"`, within-cluster then across-cluster median, FP32 cast) | Math verified exact (`M_cal=29/19`, indices `6/4` at `0.20`). |
| **`OD-04`** | Quorum `m=2` primary (2 extra distinct dedup clusters; 3 total); `m=1` sensitivity | Preserved intact; caveats flagged in §12. |
| **`OD-05`** | `TTL = 15` subsequent reviewed alarms; origin excluded; defects advance TTL; match/promote before expiry; post-budget freeze; active = `pending` (right-censored) | Preserved intact; `Qmax=450`/`Kmax=900` verified. |
| **`OD-06`** | `anomaly_cap = max(0, A_eff − 50)`; `k = min(k_max, ⌊G/d⌋, anomaly_cap)`; `A_eff ≤ 50 → k=0` flagged insufficient | Preserved intact. |
| **`OD-07`** | Canonical representative = lexicographically smallest POSIX relative path; excluded members kept in audit manifest | Preserved intact. |
| **`OD-10`** | Fixed `split_seed = 0` across all runs; `Fit-20` nested prefix of `Fit-40` | Preserved intact. |
| **`OD-18`** | Complete-linkage / diameter-bounded duplicate clustering + exact/RGB hashing + retrieval & manual adjudication | Preserved intact (`S0`/`S3` pin descriptor, threshold calibration & tie-break). |
| **`OD-23`** | Immediate sequential FIFO review (`B=30`) in primary closed-loop; post-budget scoring telemetry-only | Preserved intact. |
| **Support-patch disposal** | Immediate consumption/discard after casting a vote regardless of entry fate (`promoted`/`expired`/`pending`) | Preserved intact. |
| **Canonical 11-step matching & rank-then-gate** | Rank desc `d²(p, M0)` tie-break `patch_idx` → top-30 → strict `> τ_patch`; pre-filter ineligible; sort **`(distance, entry_id, input_patch_idx)`**; inline re-check; unmatched insert at step 8 | Preserved intact (canonical SHA-256 `entry_id` serialization proposed in §4.E). |

---

## 12. Decisions That Should Be Reconsidered / Tightened (With Evidence)

None of the approved decisions contain a fatal bug requiring unilateral reversal; these items warrant explicit owner review/confirmation in `S0` or `S9`:

| Item | Current Status | Exact Issue / Counterexample | Proposed Alternatives (`OWNER DECISION`) |
|---|---|---|---|
| **1. `OD-04` (`m=2`) + `OD-05` (`TTL=15`) + `B=30` exposure** | Owner-approved provisional primary | When `B_used=30`, `15` of `30` possible creation positions (`r0 ∈ [16, 30]`, max capacity `450`) have shortened TTL windows `E(r0) ≤ 14` (actual right-censored fraction depends on observed creation distribution). Illustrative `E[D→N] ≈ 4.5` at 30% (`P(≤2) ≈ 12.7%`) and `2.25` at 15% (`P(≤2) ≈ 60.4%`) risks starvation and low defect-corroboration exposure. | **(a)** Keep `m=2, TTL=15, B=30` primary + budget `m=1` (`+40S`) as co-reported sensitivity (minimal change). **(b)** Add predeclared diagnostic larger `B` *only if* `S4` stream alarms allow. **(c)** Reopen `OD-04` only if `S11` proves `m=2` starved (never via confirmatory Eval!). |
| **2. `OD-01` vs `OD-02` governance mismatch** | `OD-01` open; `OD-02` approved | `OD-02` already approves §4b mechanics while `OD-01` (same estimator form) stays `PROPOSED`. | Close `OD-01` explicitly alongside `OD-02` in `S0` (keeping `OD-03` open). |
| **3. `01_EVALUATION_AND_STATISTICS.md` §5 ROC tie rule** | Draft | TPR@FPR uses `>` (matches `score > τ₀`), FPR@TPR uses `>=`. | Align both to strict `>` (or report `[>, >=]` bounds). |
| **4. G3 Branch-2 loophole (`≥10%` of Arm C)** | Open (`OD-09`) | If Arm C admits `10` patches and Arm D promotes `1` patch, `1/10 = 10%` passes despite near-total freeze! | Co-joint requirement (`R_D_to_C ≥ θ_rel` **AND** `N_promo_D ≥ K_min` / `U_promo_D ≥ U_min`), using Frozen-A common-queue for mechanistic anti-freeze (§4.F). Numeric floors set by owner pre-`S11`! |
| **5. `entry_id` SHA-256 tie-break semantics** | Unspecified serialization | SHA-256 hex digest breaks exact FP32 distance ties arbitrarily rather than oldest-first age. | **(a)** Lock canonical SHA-256 of JSON `[run_id, step_added, origin_image_id, origin_patch_idx]` (keeps exact current prose & hash format). **(b)** Change sort key to oldest-first tuple only if owner approves amending `02_ALGORITHM_SPECIFICATION.md`! |

---

## 13. Remaining Unresolved Decisions — Grouped by Resolution Path

| Resolution Path | ID / Item | Question | Recommended Option / Next Action |
|---|---|---|---|
| **A. Reasoning-resolvable (`S0` — `v0.9-pre-data`)** | **`OD-01`** | Confirm §4b epsilon estimator | Confirm Option (a) to match `OD-02`. |
| | **`OD-12`** | Mask spatial proxy | Binary `8×8` + positive fraction + labelled `3×3` neighbourhood (none = true RF). |
| | **`OD-16`** | Primary cross-category summary | Equal-weight **mean** of seed-averaged paired `D−B` deltas (+ median, worst-cat, all 5). |
| | **`OD-21`** | AU-PRO inclusion | Exclude unless exact, license-clean implementation pinned pre-Eval. |
| | **`NEW-01`** | `common-queue` reference sequence | **Frozen Arm A** scoring stream against immutable `M0` (arm- & noise-independent). |
| | **`NEW-02`** | **`M_dyn` deduplication policy** | **UNRESOLVED `OWNER DECISION` — do NOT silently assume no-dedup!** Owner chooses in `S0`: (a) pure append-only + nearest-neighbour diagnostic; (b) exact vector-hash dedup; (c) distance-threshold dedup. |
| | **`NEW-03`** | `OD-18` `Process B-dup` descriptor, calibration & tie-break | Independently pinned frozen global descriptor (enum + SHA-256), `d_cos`, blind decile calibration + aligned residual review, canonical `(min_image_id(A), min_image_id(B))` complete-linkage tie-break. |
| | **`NEW-04`** | Canonical `entry_id` serialization | `SHA256(json.dumps([run_id, step_added, origin_image_id, origin_patch_idx], separators=(",", ":"), ensure_ascii=True).encode("utf-8")).hexdigest()` (preserving `(distance, entry_id, input_patch_idx)`). |
| | **`NEW-05`** | Bootstrap spec (`B_boot`, method, order) | `B_boot = 2,000` (or `10,000`), percentile 95% CI, PCG64 domain-separated seed, paired cluster resample *before* seed/category averaging; image AUROC/AP primary. |
| | **`NEW-06`** | Exact Pixel AP, ROC tie rule & 3-tuple promos | Exact descending tie-grouped sort matching `sklearn` `average_precision_score` (all category Eval pixels incl. all-zero masks, §6.3); strict `>` ROC rule; 3-tuples `(origin; s1, s2)`. |
| | **`NEW-07`** | `OD-03` fallback trigger, value & **`tau_patch <= 0` guard** | Trigger on `M_cal < 5`, `ε_corr ≤ 0`, nonfinite, **OR `tau_patch <= 0`/nonfinite (hard-fail / flag ineligible — never use `0.0` fallback!)**; otherwise confirm predeclared `0.50 × τ_patch` (`0.25`/`0.75` sensitivity) with category flagged. |
| | **`NEW-08`** | Parity tolerance denominator | Explicit `max(‖ref‖₂, 1e-12)` and per-patch vs tensor Frobenius scope. |
| **B. Dataset-inventory-dependent (`S3`–`S4` — `v0.95-split-locked`)** | **`OD-08`** | 2 disjoint pilot categories | Deterministic selection from 6 non-confirmatory VisA categories using `S3` counts only (zero scores). |
| | **`OD-11`** | Mask resize policy | Audit native tiny-defect counts; compare `any-positive` vs `nearest` empty-mask & dilation rates before locking. |
| | **`OD-19`** | Preprocessing exceptions (alpha, modes, EXIF) | Confirm fail-closed policy once `S3` lists actual VisA image modes/EXIF tags. |
| **C. Hardware/runtime-dependent (`S6`/`S9` — `v1.0-pilot-ready`)** | **`OD-14`** | Main-study seed count (`S=5` vs `10`) | Pick largest `S ∈ {10, 5}` whose **`S9`-measured full Stream + Eval `M_dyn` runtime** (covering `125S` core / **`245S` overall w/ OFAT**) fits `T_budget`. |
| | **`OD-13`** | `Fit-40` sensitivity scope | Full `Fit-40` (`+125S` core → `250S` combined; `+245S` overall w/ OFAT → `490S` combined) if `T_budget` permits, else predeclared subset (`+65S` total) locked pre-`S11`. |
| | **`OD-20`** | Optional MVTec AD parity check | Skip unless `S5` fixture parity leaves ambiguity and SSD headroom suffices. |
| **D. Pre-pilot & pilot-gated (`S9`/`S11`)** | **`OD-09`** | Pilot `G1`–`G3` thresholds, hardened G3 floors (`K_min`, `U_min`, `θ_rel`), aggregation | Lock **before `S11`** using `S4` `Stream_N` / `S7` `|M0|` (zero Eval!) + owner judgment; `S11` outcomes gate `S12`. |
| **E. Owner preference / budget** | **`OD-15`** | Wall-clock budget `T_budget` | Declare max unattended runtime & multi-session policy. |
| | **`OD-17`** | Primary `Δ_primary` margin & anti-freeze floor | Lock minimum meaningful AUROC delta & co-primary anti-freeze rule pre-Eval. |
| | **`OD-22`** | Repository visibility | Private through `S13`; sanitize before optional `S14` release. |

---

## 14. Documentation Gaps and Contradictions Found at Baseline `10389a9`

| # | Document & Line(s) | Exact Gap / Contradiction | Fix Needed (Separate `S0` PR — NOT Modified Here) |
|---:|---|---|---|
| 1 | [README.md](../../README.md#L5), [README.md](../../README.md#L33), [README.md](../../README.md#L52), [00_DOCUMENT_MAP.md](../00_DOCUMENT_MAP.md#L3), [01_PROJECT_CHARTER.md](../01_PROJECT_CHARTER.md#L75), [02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md](../implementation/02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md#L11) | Cite initial publication commit `38bd567...` without noting subsequent reconciliation commits (`7631ed7`, `10389a9`). | Keep `38bd567` as historical SHA and add current baseline pointer. |
| 2 | [01_DECISION_REGISTER.md](../governance/01_DECISION_REGISTER.md#L41) | Says `"Recorded pending commit on main following baseline 7631ed7..."` — already committed as `10389a9`. | Replace with actual SHA `10389a93245d4b5190382cb4bd3ef12e6d93b8fe`. |
| 3 | [01_DATASET_AND_INTEGRITY_PROTOCOL.md](../data/01_DATASET_AND_INTEGRITY_PROTOCOL.md#L64) | Heading `"## 6. Allocation rules and unresolved anomaly cap"` contradicts line 83 (`OD-06` approved). | Rename heading. |
| 4 | [03_REVIEW_HISTORY_AND_CHANGELOG.md](../research/03_REVIEW_HISTORY_AND_CHANGELOG.md#L23) | Says anomaly cap `"remains owner approval"`; stops before `7631ed7` and `10389a9`. | Append reconciliation rows & update item 5. |
| 5 | [04_CLAUDE_GEMINI_CROSSWALK.md](../research/04_CLAUDE_GEMINI_CROSSWALK.md#L9-L11) | Rows **S3**, **S4**, **S5** stale relative to `OD-02`, `OD-04`, `OD-06` approvals. | Update S3–S5 status. |
| 6 | [01_DECISION_REGISTER.md](../governance/01_DECISION_REGISTER.md#L10-L11) | `OD-01` (`PROPOSED`) overlaps `OD-02` (`OWNER-APPROVED`). | Close `OD-01` explicitly alongside `OD-02` (keep `OD-03` open). |
| 7 | [01_DATASET_AND_INTEGRITY_PROTOCOL.md](../data/01_DATASET_AND_INTEGRITY_PROTOCOL.md#L66), [01_RESEARCH_PROTOCOL_DRAFT.md](../research/01_RESEARCH_PROTOCOL_DRAFT.md#L36) | Say `"independent cluster counts"`, contradicting caveat (`≠` physical/statistical independence). | Standardize to `"deduplication-defined source clusters"`. |
| 8 | [01_DATASET_AND_INTEGRITY_PROTOCOL.md](../data/01_DATASET_AND_INTEGRITY_PROTOCOL.md#L79) | Capsules allocation omits `N_eff ≥ 140` guard (present in Tier A line 72). | Add explicit guard. |
| 9 | [01_EVALUATION_AND_STATISTICS.md](../evaluation/01_EVALUATION_AND_STATISTICS.md#L81) | Promotion tuple `"(N,N), (N,D), (D,D)"` omits origin label. | Replace with 3-tuples `(origin; s1, s2)`. |
| 10 | [01_EVALUATION_AND_STATISTICS.md](../evaluation/01_EVALUATION_AND_STATISTICS.md#L62) | TPR@FPR uses `>` while FPR@TPR uses `>=`. | Align tie inequality (or report `[>, >=]`). |
| 11 | [02_ALGORITHM_SPECIFICATION.md](../architecture/02_ALGORITHM_SPECIFICATION.md) + [01_RESEARCH_PROTOCOL_DRAFT.md](../research/01_RESEARCH_PROTOCOL_DRAFT.md#L134) | No canonical `common-queue` replay reference sequence / step spec. | Add §7b `Common-Queue Replay`. |
| 12 | [01_EVALUATION_AND_STATISTICS.md](../evaluation/01_EVALUATION_AND_STATISTICS.md#L116-L124) | Missing OFAT cell arithmetic (`+40S` `m=1`, `+80S` `2×α_sup`, `240S` adaptive, `245S` overall) & bootstrap order / `B_boot`. | Add exact table & canonical bootstrap algorithm. |
| 13 | [03_DATA_AND_ARTIFACT_CONTRACTS.md](../architecture/03_DATA_AND_ARTIFACT_CONTRACTS.md#L94) vs [01_HARDWARE_AND_ENVIRONMENT.md](../validation/01_HARDWARE_AND_ENVIRONMENT.md#L19-L25) | `"evaluation score arrays"` omits explicit ban on persisting per-run FP32 pixel maps (`53–105+ GiB` trap!). | Restrict persistent arrays to image-level scores + exact temp-file Pixel AP spec. |
| 14 | Multiple docs vs [01_IMPLEMENTATION_ROADMAP.md](../implementation/01_IMPLEMENTATION_ROADMAP.md) | Cite `"Stage 5"`/`"Stage 6"`, absent from `M0`–`M11`. | Unify numbering (e.g., `S0`–`S14` if approved). |
| 15 | [01_RESEARCH_PROTOCOL_DRAFT.md](../research/01_RESEARCH_PROTOCOL_DRAFT.md#L147) & [02_ALGORITHM_SPECIFICATION.md](../architecture/02_ALGORITHM_SPECIFICATION.md#L74) | `M_dyn` dedup, `entry_id` serialization, `OD-18` descriptor/tie-break, `common-queue` ref, bootstrap spec lack `OD-XX` IDs. | Assign `OD-24`–`OD-28` in `S0`. |
| 16 | [02_LITERATURE_POSITIONING.md](../research/02_LITERATURE_POSITIONING.md#L41) vs [04_SOURCE_REGISTER.md](../governance/04_SOURCE_REGISTER.md) | SoftPatch/+, CLEANCON, InReaCh, Online-InReaCh, MeDS, DMAD, `Online-GLAD` lack source-register entries. | Populate from §3.2 after full-PDF check in `S0`. |
| 17 | [GLOSSARY.md](../appendix/GLOSSARY.md) | Missing 15+ key terms (`N_eff`/`A_eff`, `α_sup`, `M_cal`, `gated_top30`, `rank-then-gate`, `geometric` vs `realized` support, `split-vote`, `pending`, `E(r0)`, `Qmax`/`Kmax`, `Π(η)`, disposal, `OD-23`, `originating candidate image`, `same-specimen` vs `shared-template`). | Expand in `S0`. |
| 18 | [.gitignore](../../.gitignore) | Missing `*.bin`, `*.h5`, `*.hdf5`, `*.pkl`, `*.joblib`, `/logs/`. | Add conservatively in `S1`. |

---

## 15. Recommended Revised Master Plan (Draft — Not Approved)

1. **Preserve the scientific core & all 28 Dec 2026 owner approvals** (`OD-02`, `OD-04`, `OD-05`, `OD-06`, `OD-07`, `OD-10`, `OD-18`, `OD-23`, disposal, 11-step matching `(distance, entry_id, input_patch_idx)`).
2. **Adopt the acyclic `S0`–`S14` dependency structure** (pending approval), isolating `Process B-dup` inside `S3` so `S6` depends strictly on locked `S4` + `S5`, and pulling `S8` pure synthetic verification forward in parallel.
3. **Adopt the four engineering safeguards before VisA scale:**
   - `d2(p, M0)` + `top30` precomputation per `(cat, seed)` (IEEE-754 monotonicity + `48×` M0 Eval savings);
   - Full **`M_dyn` compute benchmarking** in `S9` (closed-loop Stream + batched Eval + lossless union `U`), acknowledging `M_dyn` BLAS matmul dominates runtime by `>1,000×` over quarantine matching;
   - **Exact chunked batched Eval & tie-grouped descending sort Pixel AP** (temp raw FP32 files, immediate `unlink()`, external-sort fallback — zero histograms/quantization, zero persistent pixel maps);
   - One main no-FAISS venv + subprocess isolation, optional free Linux CPU runner strictly for the tiny `S5` FAISS fixture.
4. **Harden scientific rigor:** Fix G3 (`U_promo_D`, `N_promo_D`, `R_D_to_C`, co-joint floor, zero-denom fail, Frozen-A common-queue primary mechanistic test), report exact `E(r0)` horizon distributions (no misleading "≤50%" generalization), keep `M_dyn` dedup open until decided, handle `tau_patch <= 0` hard-fail in `OD-03`, and budget `125S` core / **`245S` overall** (`120S` core + `40S` `m=1` + `80S` `2×α_sup` + `5S` frozen) cleanly per Fit size.
5. **Enforce staged protocol versioning** (`v0.9-pre-data` → `v0.95-split-locked` → `v1.0-pilot-ready` → `v1.0-confirmatory-frozen` / `v1.1`) and strict Eval firewall.

---

## 16. Exact First Stage to Begin *If* Authorized After Audit

**Proposed first stage (NOT yet authorized): `S0 — Literature, Specs & Pre-Data Protocol Lock` (strictly documentation-only, issuing `protocol-v0.9-pre-data` — NOT full freeze!).**

Exact bounded deliverables for `S0`:
1. Full-PDF verification & update of [04_SOURCE_REGISTER.md](../governance/04_SOURCE_REGISTER.md) + [02_LITERATURE_POSITIONING.md](../research/02_LITERATURE_POSITIONING.md) covering every row of §3.2 (incl. confirming/removing `Online-GLAD`, checking CLEANCON v2 & Abbas v1+ exact tables).
2. Reconcile all 18 documentation gaps/contradictions in §14 (stale SHAs, `OD-06` heading, Capsules `N_eff≥140`, crosswalk `S3`–`S5`, `deduplication-defined source clusters`, 3-tuple promos, strict-`>` ROC, Glossary, unified numbering, pixel-map persistence ban, exact `125S`/`245S` workload table).
3. Put to explicit owner vote: Group A specs (`OD-01`, `OD-12`, `OD-16`, `OD-21`, `NEW-01`–`NEW-08` — explicitly keeping `M_dyn` dedup as an owner choice, adding `tau_patch <= 0` hard-fail in `OD-03`, canonical SHA-256 `entry_id`, `OD-18` descriptor & tie-break procedure, hardened G3 formula structure, `B=30 / m=2` sensitivity plan) **and** prespecified selection rules for data/hardware-dependent `OD-08/11/19/13/14/15`.
4. Regenerate `SHA256SUMS.txt`, verify exact diff independently with ChatGPT + Claude, tag `protocol-v0.9-pre-data` upon owner approval — **explicitly documenting which items remain open until `S4` and `S9`!**

> **Hard Stop:** This revised draft ends here. Waiting for owner and independent ChatGPT review of these corrections before modifying any authoritative document or authorizing `S0`.
