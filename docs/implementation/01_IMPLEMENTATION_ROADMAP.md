# Implementation Roadmap (`S0`–`S14` Acyclic Dependency Plan)

**Status:** **Option B Research Closeout Complete (`OD-30` / `OD-31`, `P8.6`, 29 December 2026).** **`S0`–`S3`** are preserved (`S3` manual adjudication unexecuted; `protocol-v0.9-pre-data` target `bee219ee021d26dfe0fa1236ebe1795b91919a16` unchanged). **`P8.2`–`P8.5.1`** are complete (`P8.4` & `P8.5.1`: **`PASS WITH CAVEATS`**) and **`P8.6`** closes out Option B governance, inventory, and hygiene. **VisA physical-instance identity evaluation was NOT completed; no validated automatic identity-deduplication system exists.** **Original `S4`–`S14` PatchCore research remains PAUSED** (optional future expert-assisted work). Any future software/system implementation is a **separate future project track** (see `$DATA_ROOT/phase8_analysis/P8_6_closeout/implementation_readiness_and_handoff.md`). **Active separate application track (`V0`–`V1` complete; `V2` not started):** [`docs/visual_retrieval/04_IMPLEMENTATION_ROADMAP.md`](../visual_retrieval/04_IMPLEMENTATION_ROADMAP.md) and [`V1_BASELINE_AUDIT.md`](../visual_retrieval/V1_BASELINE_AUDIT.md) record the *AdaptiveVision Visual Retrieval & Review* specification and V1 audit baseline (documentation only; not the resumed PatchCore experiment; does not authorize implementation beyond what the owner separately authorizes for `V2`).
**Standing authorization (28 December 2026):** Planned software/documentation phases remain authorized without recurring per-phase permission requests, subject to per-phase dependencies, acceptance criteria, and stop conditions. **Separately gated:** closeout release tag, dataset/model-weight downloads, experiment execution, public release, repository visibility changes (`OD-22`, observed `PUBLIC`), global/system-level modifications, and destructive deletion.

## Completed Option B Research Track (`P8.2`–`P8.6`, `OD-30` / `OD-31`)

```mermaid
flowchart LR
    HIST["S0-S3: Completed & Preserved\n(S3 manual adjudication unexecuted)"] --> TWIN["TWIN Pilot: Completed\n(transfer unsuccessful on v3)"]
    TWIN --> P81["P8.1: Scope Reassessment\n(Accepted)"]
    P81 --> P82["P8.2: OD-30 Pivot (Complete)"]
    P82 --> P83["P8.3: A1-A6 Analyses (Complete)"]
    P83 --> P84["P8.4: Audit (PASS WITH CAVEATS)"]
    P84 --> P85["P8.5: Report & Figs (Complete)"]
    P85 --> P851["P8.5.1: Construct/Lit Audit\n(PASS WITH CAVEATS)"]
    P851 --> P86["P8.6: Closeout & OD-31\n(Complete on commit)"]
    HIST -. "Optional future work\n(if PCB experts available)" .-> PAUSED["Paused: OD-26 Adjudication -> S4-S14"]
    P86 -. "Separate future track\n(not started)" .-> IMPL["Future Implementation Track"]
```

| Track / Phase | Scope & deliverables | Dependencies | Status |
|---|---|---|---|
| **S0–S2** | Pre-data protocol (`protocol-v0.9-pre-data`, unchanged), `S1` env/Mac baseline, `S2` VisA rights & `OD-20` exclusion | — | **Completed & preserved** |
| **S3** *(partial — adjudication unexecuted)* | VisA archive verified, Process A (`10,821` images), `pHash`/`dHash`, `Process B-dup` (`facebook/dinov2-small`), `OD-29` identity-grid residual, `v3` blind packet (`1,602` pairs, `0/1,602` reviewed) | `S1`, `S2` | **Completed & preserved** *(manual adjudication unexecuted)* |
| **TWIN Pilot** *(external)* | Official `glab-caltech/TWIN` acquisition, audit, leakage-safe splits, `DINOv2-small` CLS features, LR/MLP training & test eval, VisA `1,602`-pair transfer assessment (`34/34` external `SHA256SUMS.txt`) | `S3` | **Completed & preserved** *(transfer unsuccessful for review reduction)* |
| **P8.1** | Option B research-design reassessment (`RQ1`–`RQ3`, excluded claims, threats) | TWIN Pilot | **Completed / Accepted** |
| **P8.2** | Controlled `OD-30` amendment (historical record preserved), predeclared P8.3 plan | `P8.1` | **Complete** (`6dcdcf7...`) |
| **P8.3** | Read-only existing-artifact analyses **A1–A6** under `$DATA_ROOT/phase8_analysis/` (`A1_audit`: `PASS`; `A2_audit`–`A5_audit`: `PASS WITH CAVEATS`) | `P8.2` | **Complete (`A1`–`A6`)** |
| **P8.4** | Independent quantitative audit (`82/82`, `36` claims, `16` lims, `123/123` input digests) | `P8.3` | **`PASS WITH CAVEATS`** |
| **P8.5** | Final manuscript, `12` polished figures, `16` tables, `25`-entry bib (`ERR-P85-01` fixed) | `P8.4` | **Complete** |
| **P8.5.1** | TWIN construct & primary-literature remediation (`ERR-P85-02`, `21` PDFs / `19/25` full-PDF verified) + independent audit (`DISC-01`–`DISC-05`) | `P8.5` | **`PASS WITH CAVEATS`** |
| **P8.6** | `OD-31` & `SRC-29` governance sync, `DISC-01`–`DISC-05` closeout fixes, consolidated artifact inventory, security/hygiene scan, implementation handoff, docs-only commit | `P8.5.1` | **Complete on commit** *(closeout tag separately gated)* |
| **S4–S14** *(original PatchCore study)* | Manual `v3` adjudication → `OD-26` band calibration & clustering → `S4` (`v0.95`) → `S5`–`S14` | Qualified PCB/domain experts | **PAUSED — optional future work** |
| **Future Implementation Track** | Separate engineering track (data pipelines, multi-backbone/local-matcher R&D, validated target GT) | New owner approval & target GT | **Not started — separate future project** |

---

## Separate Application Track — AdaptiveVision Visual Retrieval & Review (`V0`–`V1` complete; `V2` not started)

`V0` (`7a1a646`) and `V1` ([`V1_BASELINE_AUDIT.md`](../visual_retrieval/V1_BASELINE_AUDIT.md)) are complete on the active **separate application track** — **not** the resumed PatchCore `S4`–`S14` experiment. Option B research (`P8.2`–`P8.6`, `OD-30`/`OD-31`) remains complete and closed. See [`docs/visual_retrieval/04_IMPLEMENTATION_ROADMAP.md`](../visual_retrieval/04_IMPLEMENTATION_ROADMAP.md) for the ordered `V0`–`V7` milestones, exit criteria, and stop conditions, and [`docs/visual_retrieval/00_PRODUCT_SPECIFICATION.md`](../visual_retrieval/00_PRODUCT_SPECIFICATION.md) for product scope. **Authorization boundary:** `V0`–`V1` documentation does **not** authorize implementation (`V2`+), package installation, dataset/model downloads, inference, experiments, release tags, visibility changes (`OD-22`), or public release beyond whatever the owner separately authorizes for `V2`.

---

## Paused Original Dependency Graph (`S0`–`S14`, preserved for historical reference & optional future resumption)

```mermaid
flowchart LR
    S0["S0: Lit, Specs & Pre-Data Closure (v0.9)"] --> S1["S1: Env Foundation & Mac Baseline"]
    S0 --> S2["S2: Dataset Rights & Acq Plan"]
    S1 --> S3["S3: Inventory & Independent B-dup Audit"]
    S2 --> S3
    S3 --> S4["S4: Splits, OD-08/11/19/26 & Manifests (v0.95)"]
    S1 --> S5["S5: Upstream Pin & Golden Fixture"]
    S4 --> S6["S6: Full PatchCore Extraction & Parity"]
    S5 --> S6
    S6 --> S7["S7: M0 Coreset, Cal & d2_M0 Cache"]
    S7 --> PG["Pre-S9 Owner Gate: OD-09 & OD-17 (v0.98)"]
    S1 --> S8["S8: Synthetic Algo & Metric Verification"]
    PG --> S9["S9: Label-Blind Synthetic Runtime/I-O/Pixel AP Bench"]
    S8 --> S9
    S9 --> S10["S10: E2E Dry Run & Eval Firewall (v1.0-pilot)"]
    S10 --> S11["S11: Disjoint Pilot & Gate Eval"]
    S11 --> S12["S12: Confirmatory Execution (v1.0-confirm)"]
    S12 --> S13["S13: Stats, Replay & Audit"]
    S13 --> S14["S14: Report & Portfolio Packaging"]
```

**Crucial dependency rule:** `S3` uses the **independent `Process B-dup`** global-descriptor pass (`OD-26`), **never** full PatchCore feature extraction. `S6` depends on **both** `S4` (signed manifests) and `S5` (pinned upstream PatchCore commit & golden fixture). There is no `S3`–`S6` cycle. `S8` (pure synthetic quarantine/state-machine verification) may run in parallel with data-dependent work once its algorithm spec is closed.

## Stage definitions

| Stage (legacy mapping) | Scope & deliverables | Dependencies | Key gates / stop conditions | Protocol tag |
|---|---|---|---|---|
| **S0** *(M0)* | Literature verification (honest status notes), pre-data protocol & spec closure (`OD-01`–`OD-07`, `OD-10`, `OD-12`, `OD-16`, `OD-18`, `OD-21`, `OD-23`–`OD-25`, `OD-27`, `OD-28`; procedures for `OD-08`, `OD-11`, `OD-19`, `OD-26`), 19-gap reconciliation, `SHA256SUMS.txt`. **Docs only.** | Baseline `60daf9f` | **Accepted & signed-tagged** (local SSH verification passed; GitHub API reports `unknown_key`, not a Verified badge). | `protocol-v0.9-pre-data` (published, object `f64e66184af18bc60179e95278fa84b3fdbee47e` → `bee219ee021d26dfe0fa1236ebe1795b91919a16`) |
| **S1** *(M1)* | Project-local Python environment (no FAISS in main venv), pinned dependency lockfile, local Mac M2 baseline (`macOS`, arch, `df -h`, RAM/swap), conservative **`.gitignore` hardening** (`.bin`, `.h5`, `.hdf5`, `.pkl`, `.joblib`, `/logs/`), `config/` & `provenance/` skeletons, atomic cache helper, sync legacy `"Stage 6"` in `01_HARDWARE_AND_ENVIRONMENT.md`. | `S0` | Stop if `<25 GB` free disk, dependency conflict, or unapproved global/system changes. | — |
| **S2** *(M2a)* | Dataset rights, official AWS/Spot-Diff links, archive layout, CC BY 4.0 verification, external `DATA_ROOT` storage plan, and **`OD-20` exclusion of optional MVTec AD**. **No dataset download occurred in `S2`.** | `S0`, `S1` | Future **VisA download remains separately gated**. Any MVTec AD reintroduction requires a **controlled protocol amendment and separate download authorization**. | — |
| **S3** *(M2b; legacy "Stage 5")* | Download-gated VisA acquisition, Process A raw inventory/SHA-256/RGB-SHA-256/pHash/dHash/modes/EXIF/alpha/masks/multi-label CSV, **independent `Process B-dup`** descriptor pass (exact checkpoint/hash pinned pre-S3; not PatchCore), label-blind similarity-band calibration, aligned residual/manual **`must-link`/`cannot-link`** review, conflict escalation, deterministic smallest-distance-first complete-linkage (`OD-18`/`OD-26`). | `S1`, `S2` | Separate **model-weight download gate** if B-dup weights fetched. Stop on unreviewed mixed-label cluster, `must-link`/`cannot-link` collision, or unexpected image modes. | — |
| **S4** *(M2c)* | Discard `Process B-dup` descriptors; finalize **`OD-08`** (Option P-1 counts-only pilot selection), **`OD-11`** (mask resize), **`OD-19`** (preprocessing exceptions), and **`OD-26`** records from `S3` evidence only (zero detector scores); apply `OD-06` (+ Capsules `N_eff >= 140`), `OD-07`, `OD-10` (`split_seed=0`); emit signed `cluster_manifest.json` & `split_manifest.json`. | `S3` | Zero cross-partition clusters; `Fit-20 ⊂ Fit-40`; `pilot ∩ confirm == ∅`; exact count sums. | `protocol-v0.95-split-locked` |
| **S5** *(M3a)* | Pin exact 40-char upstream `patchcore-inspection` commit & SHA-256s (`patchcore.py`, `common.py`, `sampler.py`, `backbones.py`); verify `unfold`, `layer3→2`, `MeanMapper`/`Aggregator`, per-`(H, W)` `RescaleSegmentor`, RNG behaviour; generate multi-canvas golden fixture (`>=2` distinct `(H, W)` canvases) in isolated FAISS venv or free Linux CPU runner. | `S1` | No FAISS in main venv. Separate **weight download gate** if backbone weights downloaded. | — |
| **S6** *(M3b)* | Full PatchCore `layer2+layer3` `1024-D` FP32 extraction strictly for `S4`-locked manifests; CPU parity vs `S5` golden fixture (multi-canvas segmentor parity); MPS vs CPU parity (`max(\|\|ref\|\|_2, 1e-12)` + 0 discrete flips); lock one backend for whole study; measure real bytes/img & thermals. | `S4`, `S5` | Stop on parity diff, shape mismatch, corrupt shard, or `<25 GB` free disk. | — |
| **S7** *(M4)* | CPU 10% `ApproximateGreedyCoresetSampler` (`torch.no_grad()`, legacy NumPy + Torch RNGs seeded, selected indices captured, immutable `M0`), Cal-only `tau0`/`tau_patch` (`method="higher"`), `OD-01`/`OD-02` `epsilon_corr` (FP64 raw + FP32), fail-closed **`OD-03`** check, precomputed `d2(p, M0)` & `top30` cache. | `S4`, `S6` | Stop category if `OD-03` triggers (`M_cal < 5`, non-finite/`<=0` `tau_patch` or `epsilon_corr`). Zero Eval IDs in Cal. | — |
| **Pre-S9 owner gate** | Lock **`OD-09`** (`G1`–`G3` numeric floors `theta_rel`, `K_min`, `U_min`, G2 cutoffs, block aggregation) and **`OD-17`** (`delta_min`, `delta_AUC`, `delta_FPR`, `delta_TPR`, optional `Delta_alt`, 5 H4 inference choices) using only `S4` counts, `S7` Cal stats, non-Eval sensitivity, and owner practical-utility judgments. | `S4`, `S7` | **Strictly zero pilot or confirmatory Eval outcomes visible.** Block `S9` until locked. | `protocol-v0.98-gates-locked` |
| **S8** *(M6/M7 synth)* | Pure synthetic NumPy verification (parallel once spec closed): `OD-23` queue, `OD-27` Frozen-A replay, `OD-24` append-only `M_dyn`, `OD-25` cross-run `entry_id` (and dup-ID crash), all 16 quarantine edge cases & 18 invariants, `OD-12` proxies, 3-tuple `(origin; s1, s2)` promos, strict-`>` ROC, bounded external-sort Pixel AP vs `sklearn` (`<=1e-12`, ties, `-0.0/+0.0`, all-zero masks, extreme distributions), `OD-28` bootstrap. | `S1` *(parallel with `S2`–`S7`)* | 100% synthetic pass; zero failed invariants; zero orphan temp files. | — |
| **S9** *(M5+M6+M7 bench; legacy "Stage 6")* | Wire full simulator + batched exact Eval + external-sort Pixel AP + crash/resume; execute **label-blind synthetic** shape-equivalent runtime, memory, I/O, and exact Pixel AP benchmark (`30` core adaptive pilot shape & `48` adaptive confirmatory shape). Extrapolate against owner `T_budget` (**`OD-15`**) and lock **`OD-13`** (`Fit-40` scope) & **`OD-14`** (`S=5` vs `10`). | `S7`, `S8`, `v0.98-gates-locked` | Zero real pilot/confirmatory Eval outcomes accessed; temp files `= 0` post-run. | — |
| **S10** | End-to-end synthetic 2-category CLI dry run + Eval firewall audit + deterministic replay check. | `S9` | Zero Eval leakage; zero orphan temp files; identical discrete replay. | `protocol-v1.0-pilot-ready` |
| **S11** *(M8)* | Execute disjoint 2-category pilot (`372` core; `186` Fit-20 gates; optional OFAT `+180`/Fit) and evaluate **already-locked `v0.98` gates**. **Separately gated experiment execution.** | `S10`, `v1.0-pilot-ready` | Never adjust locked gates using pilot outcomes. Failed-gate diagnosis requires controlled amendment (`v1.1`, ...) and leaves pilot categories development-only. | `protocol-v1.0-confirmatory-frozen` (on Go) |
| **S12** *(M9)* | Execute 5-category confirmatory matrix (`125S` core / `245S` overall w/ OFAT per Fit size + locked `OD-13` `Fit-40` scope). Zero persistent FP32 pixel maps. **Separately gated experiment execution.** | `S11` Go + `v1.0-confirmatory-frozen` | Zero category substitution, Eval tuning, or hidden retries. | — |
| **S13** *(M10)* | Compute predeclared estimands (`OD-16`), `OD-28` paired stratified cluster bootstrap, Level-2/3 summaries, `H4` fixed-`tau0` inference per `OD-17`, OFAT analyses, and clean replay of saved artifacts. | `S12` | Independent audit verifies headline numbers from saved artifacts; report negative/inconclusive findings honestly. | — |
| **S14** *(M11)* | Deliver final report, static SVG/PNG plots, reproducible README, secret/data/license scan, optional read-only viewer. | `S13`, `OD-22` | Separate **public-release / visibility-change gates** before publishing. | — |

## Stage operating rules

- Standing authorization covers planned software implementation, corrections, normal commits, and normal pushes across `S0`–`S14` without recurring per-phase permission requests.
- Separate owner gates remain mandatory for: dataset downloads, model-weight downloads, actual pilot/confirmatory execution, public release, repository visibility changes (`OD-22`), global/system-level modifications, and destructive deletion.
- Inspect Git baseline, branch, HEAD, remote, status, and full diff before every mutation. No force-push, history rewrite, or destructive cleanup.
