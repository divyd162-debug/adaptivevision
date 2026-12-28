# Glossary

| Term | Meaning in AdaptiveVision |
|---|---|
| `A_eff` / `N_eff` | Post-dedup effective anomaly / normal counts of **deduplication-defined source clusters** (never raw archive counts, and not proven physically or statistically independent specimens) |
| `alpha_sup` | Owner-approved (`OD-02`) normal-only Cal similarity quantile (`0.20` primary; `0.30`, `0.50` sensitivity) used in §4b `epsilon_corr` estimation — **not** an operational promotion probability or defect false-corroboration probability |
| AN-1 | One-nearest-neighbour anomaly distance |
| Anomaly | A visual pattern differing from the learned normal reference; not necessarily a known defect class |
| AP | Average precision |
| Append-only `M_dyn` (`OD-24`) | Dynamic memory with no deduplication, no distance-threshold duplicate filter, and no eviction; logs exact/near-duplicate diagnostics and distinguishes attempted admission events from actual appended vector count |
| `assignment_realized_support_count` | Distinct non-origin clusters whose patches actually win an eligible greedy assignment to a quarantine entry (`len(entry.support_cluster_ids)`); the sole operational support count for quorum/promotion |
| AU-PRO | Area under the per-region overlap curve; **excluded** from the primary evaluation suite per `OD-21` unless amended pre-Eval |
| AUROC | Area under the receiver operating characteristic curve |
| `B_boot` | Bootstrap replicate count (`2,000` per `OD-28`, 95% percentile CIs, `PCG64`, paired stratified Eval-cluster resampling) |
| `cannot-link` (`OD-26`) | Hard manual-adjudication verdict declaring two candidate images distinct physical products (e.g., shared-template items); forbids merging them into one cluster |
| Closed-loop | Primary operational mode where each arm's updated memory alters future alarms and queue membership |
| Common-queue replay (`OD-27`) | Diagnostic controlled-exposure replay using **Frozen Arm A** (immutable `M0` scoring, first `B=30` alarms or all if `<30`) shared across all arms and noise conditions; never blended with closed-loop results |
| Composite persistence key | `(run_id, entry_id)` uniquely identifying a persisted quarantine entry while keeping `entry_id` (`OD-25`) cross-run invariant |
| Coreset | Smaller representative subset selected from Fit patch embeddings (10% upstream `ApproximateGreedyCoresetSampler`) |
| D-to-N error (`eta_D_to_N`) | Defective image incorrectly labelled normal by the simulated reviewer |
| Deduplication-defined source cluster | Group of images linked by deterministic exact/RGB hashing plus `OD-18`/`OD-26` complete-linkage clustering; reduces duplicate weighting without proving physical-specimen or statistical independence |
| `E(r0)` | Remaining eligible review horizon `min(15, B_used - r0)` for a quarantine entry created at 1-based step `r0` |
| `entry_id` (`OD-25`) | Cross-run stable lowercase SHA-256 hex digest of compact UTF-8 JSON `[step_added, origin_image_id, origin_patch_idx]` (**excludes `run_id`**); used in `(distance, entry_id, input_patch_idx)` deterministic tie-breaking (not oldest-first) |
| `epsilon_corr` | FP32 corroboration distance threshold from normal-only `Cal` (§4b, FP64 raw value logged); matching uses `<= epsilon_corr`; invalid cases fail closed per `OD-03` |
| Eval leakage | Any use of held-out evaluation images, masks, labels, or metrics to choose or modify the method, thresholds, or categories |
| Feature extractor | Frozen WideResNet50-2 network (`IMAGENET1K_V1`) producing intermediate `layer2`+`layer3` representations |
| FIFO | First-in, first-out queue ordering |
| `gated_top30` | Subset of `top30` strictly passing `d2(p, M0) > tau_patch`; sole eligible candidate set for Arm C admissions and Arm D votes/insertions |
| `geometric_support_opportunity_count` | Pre-competition diagnostic count of distinct non-origin clusters in `[r0+1, min(r0+15, B_used)]` with a reviewer-normal alarm and `>=1` `gated_top30` patch within `epsilon_corr`; never guaranteed operational support |
| `H4` fixed-`tau0` measures | Three paired clean-feedback `(0%,0%)` comparisons of Arm D vs Frozen A at fixed Cal `tau0`: Eval-normal FPR change, Eval-defect TPR change, and AUROC non-inferiority (represented-distribution scope; 5 inference choices open in `OD-17` until pre-S9) |
| `Kmax` | Maximum cumulative quarantine entries created in one run (`900` for `B<=30`, `top30`); distinct from max patch-entry comparisons per step (`13,500`) |
| `M0` | Immutable initial normal memory constructed from Fit data |
| `M_cal` | Number of normal-only emitting `Cal` clusters (`|C_emit|`); `M_cal < 5` triggers fail-closed `OD-03` ineligibility |
| `M_dyn` | Dynamically appended memory vectors admitted during adaptation (`OD-24` append-only) |
| Mask-overlap proxy (`OD-12`) | Reported trio: binary nominal `8×8` stride-cell overlap, positive-pixel fraction in `8×8`, and labelled `3×3` neighbourhood sensitivity proxy; **none** equals the CNN's true receptive field or exact causal attribution |
| Memory bank | Collection of normal feature vectors used as nearest-neighbour references (`M_t = M0 ∪ M_dyn`) |
| MPS | Apple Metal Performance Shaders backend for PyTorch |
| `must-link` (`OD-26`) | Manual-adjudication verdict confirming two candidate images are the same physical specimen / duplicate; diameter/contradiction conflicts escalate instead of auto-overriding |
| N-to-D error (`eta_N_to_D`) | Normal image incorrectly labelled defective by the simulated reviewer |
| `N_admit_C` | Total immediate `gated_top30` patch admissions by Arm C in the matched run |
| `N_norm_correct` | True-normal Stream image that alarmed (`score > tau0`) and was labelled normal by the reviewer |
| `N_promo_D` | Count of original quarantined vectors actually promoted by Arm D into `M_dyn` |
| `OD-23` | Owner-approved immediate sequential FIFO review timing (`B=30`; post-budget alarms do not advance `r` or TTL) |
| Originating candidate image | Correctly reviewed normal alarm image whose unmatched `gated_top30` patch(es) create `>=1` quarantine entry; a supporting image does **not** count as an originating image for the entry it supports |
| Patch | Local `[1024]` FP32 feature-grid vector representing a spatial region/neighbourhood of an image |
| `pending` (right-censored) | Status of an active quarantine entry remaining in `Q` at budget/stream end (`B_used`); distinct from `expired` |
| `Pi(eta)` | Paired poisoning estimand `AUROC_B(eta, 10%) - AUROC_B(0%, 10%)` (main `eta in {15%, 30%}`; pilot G2 `Pi(100)` under Frozen-A common-queue) |
| Pixel AP | Exact average precision over pooled Eval pixels via bounded external descending sort, deterministic k-way merge, exact tie grouping, `-0.0 -> +0.0`, and `Σ ΔRecall × Precision` (no histograms/quantization/persistent FP32 maps) |
| `Process B-dup` (`OD-26`) | Pre-partition global-descriptor pass in `S3`, completely independent of PatchCore `S5`/`S6` extraction, used solely for near-duplicate retrieval and discarded after `S4` |
| Promotion label tuple | Offline-only ground-truth tuple preserving origin label: `(origin; s1, s2)` for `m=2`, `(origin; s1)` for `m=1` |
| `Qmax` | Maximum concurrent `pending` quarantine entries in `Q` (`450`, proven under match→promote→expire→insert order) |
| Quarantine | Temporary store `Q` of `gated_top30` candidates awaiting corroboration across `m` additional distinct deduplication-defined source clusters within `TTL=15` |
| `R_D_to_C` | Relative adaptation ratio `N_promo_D / N_admit_C` (always reported with numerator/denominator; zero denominator fails; bounded by `1/(1+m)` under clean-feedback Frozen-A common-queue replay) |
| Rank-then-gate | Candidate selection order against immutable `M0`: rank all patches descending by `d2(p, M0)` (tie-break ascending `patch_idx`), slice `top30`, then gate strictly `> tau_patch` for Arms C/D |
| Review step (`r`) | 1-based counter incremented by every reviewed alarm (including reviewer-labelled defects); advances quarantine TTL |
| Same-specimen vs shared-template | Same-specimen views are multiple captures of one physical item; shared-template products are distinct physical objects manufactured from the same layout/mold (must not be over-merged) |
| Split-vote dilution | Failure mode where correlated sibling quarantine entries from one `origin_image_id` hold disjoint partial votes from distinct supporting clusters without promoting |
| Squared-L2 | Squared Euclidean distance (no square root) |
| Staged protocol tags | Progressive lock milestones: `v0.9-pre-data` → `v0.95-split-locked` → `v0.98-gates-locked` → `v1.0-pilot-ready` → `v1.0-confirmatory-frozen` |
| Support-patch disposal | Owner-approved rule immediately consuming and discarding an incoming patch after it casts a support vote, regardless of supported-entry fate (`promoted`, `expired`, or `pending`) |
| `tau0` / `tau_patch` | Normal-only Cal thresholds via `np.quantile(..., method="higher")` at `q=0.90` (strict `>` alarm) and `q=0.80` (strict `>` novelty gate) |
| `top30` | First at-most-30 patches ranked descending by `d2(p, M0)` (tie-break ascending `patch_idx`) |
| TTL | Time-to-live measured in subsequent reviewed alarm steps (`TTL=15`, origin review excluded) |
| `U_promo_D` | Count of distinct `N_norm_correct` originating candidate images contributing `>=1` promoted original vector in Arm D (excludes supporting-only images) |
