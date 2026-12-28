# System Architecture

**Status:** Logical architecture under the **published `S0` pre-data baseline** (`protocol-v0.9-pre-data`, signed annotated tag object `f64e66184af18bc60179e95278fa84b3fdbee47e`, target `bee219ee021d26dfe0fa1236ebe1795b91919a16`; local SSH verification passed, GitHub API reports `unknown_key`, not a Verified badge). `S0` accepted, `S1` accepted, `S2` completed, `S3` not started; **scientific protocol remains pre-data and is NOT fully frozen.** `S1` host baseline is measured; ML/workload validation remains unmeasured until `S6`/`S9`.

## 1. Architectural principles

- Keep the research algorithm independent of any future user interface.
- Keep the feature extractor frozen and separate from memory adaptation.
- Isolate pre-partition duplicate retrieval (`Process B-dup`, `S3`) from PatchCore feature extraction (`Process B-ext`, `S6`) so there is **no `S3`–`S6` circular dependency**.
- Make `M0` immutable and isolate append-only `M_dyn` (`OD-24`) behind an explicit policy interface.
- Treat stream ordering, Frozen-A common-queue replay (`OD-27`), reviewer noise, candidate extraction, matching, and promotion as deterministic, testable components.
- Enforce the Eval firewall structurally: Eval shards/labels are read only in the post-run evaluation pass and never enter calibration, queues, memory updates, or parameter selection.
- Use explicit schemas and manifests at process boundaries.
- Prefer disk-backed FP32 feature shards (`memmap` reads) and chunked computation over loading all categories into unified memory.
- Never persist per-run FP32 pixel maps; store image-level scores (`eval_scores.npz`) and bounded temporary Pixel AP files outside Git (cleaned in `finally` paths).
- Do not import FAISS into the main runtime unless separately approved after local compatibility testing.
- Every output must be reproducible from configuration, input manifest, code version, staged protocol tag, and seed metadata.

## 2. Acyclic logical pipeline (`S3`–`S13`)

```mermaid
flowchart TD
    subgraph PA["Process A — Metadata & Integrity (No Torch / No FAISS)"]
        A1["S3: Raw VisA inventory & exact byte/RGB SHA-256"] --> A2["pHash/dHash retrieval & mode/mask/EXIF audit"]
    end

    subgraph PBdup["Process B-dup — Pre-Partition Descriptor Pass (Independent Backbone; No FAISS)"]
        B1["S3: Independently pinned global descriptor (not PatchCore; discarded after S4)"]
    end

    A2 --> B1
    B1 --> C1["S3: Label-blind band calibration, residual/manual must-link & cannot-link, OD-18/OD-26 complete-linkage"]
    C1 --> C2["S4: Canonical rep (OD-07), OD-06/OD-08/OD-10/OD-11/OD-19, signed manifests (v0.95)"]

    subgraph PBext["Process B-ext — Full PatchCore Extraction (After S4 + S5; No FAISS)"]
        D1["S6: Pinned WRN50-2 layer2+layer3, 3x3 stride 1, 1024-D"]
        D2["Disk-backed FP32 patch shards + SHA-256"]
        D1 --> D2
    end

    S5["S5: Pinned 40-char patchcore-inspection commit & multi-canvas golden fixture"] --> D1
    C2 --> D1

    subgraph PC["Process C — CPU Coreset (Torch CPU / No FAISS)"]
        E1["S7: ApproximateGreedyCoresetSampler -> immutable M0"]
    end

    D2 --> E1

    subgraph PD["Process D — Calibration, Simulation, Exact Eval & Stats (NumPy/SciPy Only)"]
        E1 --> F1["S7: Cal-only tau0, tau_patch, OD-01/02/03 epsilon_corr, d2_M0 cache"]
        F1 --> PG["Pre-S9 owner gate: lock OD-09 & OD-17 (v0.98)"]
        PG --> G1["S9–S12: Stream & FIFO queue (OD-23 closed-loop / OD-27 Frozen-A common-queue)"]
        G1 --> G2["Deterministic CRN reviewer simulator (hidden truth isolated)"]
        G2 --> G3["Policies A/B/C/D (OD-24 append-only M_dyn; OD-25 entry_id; TTL=15)"]
        G3 --> G1
        G3 --> G4["JSONL event logs & final M_dyn refs"]
        D2 -.->|"Eval firewall: post-run read only"| H1["Exact batched Eval + streaming external-sort Pixel AP (no persistent pixel maps)"]
        G4 --> H1
        H1 --> H2["S13: Estimands, OD-28 paired cluster bootstrap, Level-2/3 reports"]
    end
```

## 3. Component boundaries

### Data integrity and `Process B-dup` (`S3`–`S4`)
Responsibilities: archive verification, raw/decoded-RGB hashing, pHash/dHash retrieval, independent pretrained global-descriptor pass (`OD-26`, discarded after `S4`), label-blind similarity-band calibration, aligned residual/manual `must-link`/`cannot-link` review, deterministic complete-linkage clustering (`OD-18`/`OD-26`), cross-label exclusion, canonical representative selection (`OD-07`), count-based pilot selection (`OD-08` Option P-1), and signed split manifest creation (`split_seed=0`, `OD-10`). Zero dependence on `S5` or `S6`.

### Feature extraction (`Process B-ext`, `S6`)
Responsibilities: load the pinned pretrained WideResNet50-2 (`IMAGENET1K_V1`), extract `layer2`/`layer3` tensors in evaluation/inference mode strictly for `S4`-locked manifests, produce PatchCore-compatible `[P, 1024]` FP32 patch embeddings, use per-`(H, W)` canvas `RescaleSegmentor` geometry (never a mismatched fixed `target_size`), and store atomic SHA-256-verified shards.

### Coreset and memory construction (`Process C`, `S7`)
Responsibilities: run pinned upstream `ApproximateGreedyCoresetSampler` (10% coreset, wrapped in `torch.no_grad()`, legacy NumPy global RNG + Torch RNG deterministically seeded, capturing selected indices), construct read-only immutable `M0`, and manage append-only `M_dyn` (`OD-24`, no deduplication, no eviction).

### Calibration (`Process D`, `S7`)
Responsibilities: calculate `tau0`, `tau_patch`, and `epsilon_corr` (`OD-01`/`OD-02`) from disjoint normal-only `Cal` clusters; enforce fail-closed `OD-03` invalidity rules (`M_cal < 5`, non-finite/`<=0` `tau_patch` or raw/final `epsilon_corr`, estimator failure); precompute `d2(p, M0)` caches and `top30`. Never inspect Eval.

### Stream and review simulator (`Process D`)
Responsibilities: deterministic stream order, `d2(p, M_t) = min(d2_M0, d2_Mdyn)` scoring, alarm decision (`> tau0`), immediate sequential FIFO queue (`OD-23`) or Frozen-A common-queue replay (`OD-27`), review budget (`B=30`), independent domain-separated CRN reviewer draws, and complete event logging. Ground truth is encapsulated inside the reviewer/audit layer and never selects queue entries.

### Adaptation policies (`Process D`)
`A`: frozen (`M_dyn = ∅`). `B`: ungated immediate append of `top30`. `C`: novelty-gated immediate append of `gated_top30`. `D`: novelty-gated quarantine (`m=2` primary, `m=1` sensitivity, `TTL=15`, `OD-25` `entry_id`, immediate support-patch disposal). All policies keep `M0` immutable and `M_dyn` append-only (`OD-24`).

### Evaluation and statistics (`Process D`)
Responsibilities: final-memory scoring on held-out Eval (batching/union-bank optional without approximation), image AUROC/AP, exact bounded-memory external-sort Pixel AP with deterministic k-way merge and tie grouping (temp files outside Git, deleted in `finally`), strict-`>` retrospective operating points, fixed-`tau0` `H4` rates, `OD-16` category aggregation, `OD-28` paired stratified cluster bootstrap, and Level-2/3 reporting. Zero persistent per-run FP32 pixel maps.

## 4. Runtime process separation

- **Process A — metadata and coarse integrity (`S3`):** Python, Pillow, hashlib, NumPy; no Torch and no FAISS.
- **Process B-dup — pre-partition duplicate descriptor pass (`S3`):** isolated Torch/torchvision using an independently pinned global descriptor model (not PatchCore `layer2+layer3`); output discarded after `S4`. No FAISS.
- **Process B-ext — PatchCore feature extraction (`S6`):** pinned Torch/torchvision WideResNet50-2; MPS backbone only after parity passes (one backend for the entire study); CPU patch operations initially. No FAISS.
- **Process C — coreset construction (`S7`):** Torch CPU for upstream-compatible sampler behaviour; no FAISS.
- **Process D — calibration, simulation, exact Eval, and metrics (`S7`–`S13`):** NumPy/SciPy/scikit-learn (reference parity); no Torch/FAISS imports.
- **Reference-only environment (`S5`):** isolated venv (or free Linux CPU runner) solely for upstream `patchcore-inspection` + FAISS fixture parity. Never imported into production runs.

## 5. Planned source layout (`S1` onward)

```text
src/adaptivevision/
  config/          # validated configs and schema
  data/            # inventory, Process B-dup, OD-26 linkage, masks, splits
  features/        # backbone, patch maker, per-canvas segmentor, cache
  memory/          # coreset, bank state (append-only OD-24), distance backend
  calibration/     # tau0, tau_patch, OD-01/02/03 epsilon estimator
  stream/          # order, OD-23 queue, OD-27 Frozen-A replay, reviewer CRN
  adaptation/      # arms A-D, rank-then-gate, quarantine (OD-25 entry_id)
  evaluation/      # exact Pixel AP, strict-> ROC, OD-28 bootstrap, stats
  experiments/     # runner, seeds, checkpoint/resume, disk gates
  provenance/      # manifests, hashes, source metadata
```

Tests mirror module boundaries. Datasets, weights, caches, temporary Pixel AP files, logs, and results remain outside Git.

## 6. Data and state flow

Each image has a stable `image_id` and `cluster_id`. Each extracted shard carries preprocessing/checkpoint provenance and SHA-256. Each run records `run_id`, config hash, category, seed, split-manifest hash, noise regime, and queue mode (`closed_loop` vs `common_queue`). Quarantine entries use cross-run `entry_id` (`OD-25`) persisted under composite key `(run_id, entry_id)`. Each review event isolates offline-only ground-truth labels and `OD-12` mask proxies from runtime `PolicyInput`.

## 7. Failure containment

- Corrupted cache shard or hash mismatch fails closed; never silently recompute and mix incompatible features.
- Missing masks, unsupported modes, or non-opaque alpha stop the affected category (`OD-19`).
- `must-link`/diameter conflicts or mixed-label clusters halt `S4` manifest signing for adjudication (`OD-18`/`OD-26`).
- `OD-03` invalidity (`M_cal < 5`, non-finite/`<=0` `tau_patch` or raw/final `epsilon_corr`, estimator failure) flags the category ineligible; never substitute an arbitrary fallback.
- MPS parity failure falls back to an approved CPU extraction path for the entire study.
- Numerical or discrete-decision mismatch stops dependent stages.
- Temporary Pixel AP files clean up in `finally` paths (plus startup orphan purge).
- Unresolved owner decisions or failed pre-locked pilot gates stop the affected stage; never adjust locked thresholds after viewing Eval.

## 8. Deferred interface

A React/FastAPI dashboard or static viewer is outside the core research engine (`S14` optional, read-only over saved artifacts, never duplicating scientific logic).
