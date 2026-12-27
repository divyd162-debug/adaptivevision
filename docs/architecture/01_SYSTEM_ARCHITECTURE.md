# System Architecture

**Status:** Draft logical architecture; implementation choices must pass hardware validation.

## 1. Architectural principles

- Keep the research algorithm independent of any future user interface.
- Keep the feature extractor frozen and separate from memory adaptation.
- Make `M0` immutable and isolate `M_dyn` updates behind an explicit policy interface.
- Treat stream ordering, reviewer noise, candidate extraction, matching and promotion as deterministic, testable components.
- Use explicit schemas and manifests at process boundaries.
- Prefer disk-backed FP32 feature arrays and chunked computation over loading all categories into unified memory.
- Do not import FAISS into the main runtime unless separately approved after local compatibility testing.
- Every output must be reproducible from configuration, input manifest, code version and seed metadata.

## 2. Logical pipeline

```mermaid
flowchart TD
    A[Raw VisA inventory] --> B[Integrity and duplicate audit]
    B --> C[Cluster manifest and fixed splits]
    C --> D[Frozen WRN50-2 feature extraction]
    D --> E[Patch embedding cache]
    E --> F[Fit memory and coreset]
    E --> G[Calibration scores and thresholds]
    F --> H[Stream simulator]
    G --> H
    H --> I[FIFO alarm review queue]
    I --> J[Deterministic reviewer simulator]
    J --> K[Arm A/B/C/D policy]
    K --> L[Updated memory state]
    L --> H
    L --> M[End-of-stream Eval]
    E --> M
    M --> N[Metrics, uncertainty and reports]
```

## 3. Component boundaries

### Data integrity

Responsibilities: inventory, hashes, metadata, candidate duplicate retrieval, grouping review, label conflict reporting, split manifest creation. Must not use Eval results to tune thresholds or model choices.

### Feature extraction

Responsibilities: load the pinned pretrained WideResNet50-2, extract layer2/layer3 tensors in evaluation/inference mode, produce PatchCore-compatible patch embeddings, store FP32 shards and provenance. It does not perform memory updates or feedback simulation.

### Coreset and memory construction

Responsibilities: select the prescribed 10% representative memory from Fit features, record sampler configuration and RNGs, construct immutable `M0`, maintain `M_dyn` as appended promoted/admitted vectors. No silent normalization or eviction.

### Calibration

Responsibilities: calculate image and patch thresholds from Cal only; calculate epsilon-related candidate similarity statistic from Cal only; record sample counts, ties, uncertainty and fallback status. It must not inspect Eval metrics.

### Stream and review simulator

Responsibilities: deterministic stream order, image scoring, alarm decision, FIFO queue, review budget, reviewer error draws and review event log. Ground truth is available only to the evaluator/noise simulator and must not select queue entries.

### Adaptation policies

A: no-op memory policy. B: ungated immediate append. C: novelty-gated immediate append. D: novelty-gated quarantine and delayed promotion.

### Evaluation

Responsibilities: final-memory scoring on held-out Eval, image and pixel metrics, cluster-aware paired comparisons, uncertainty reporting and diagnostic plots. Metrics code must be separated from parameter-selection code.

## 4. Runtime process separation

The initial Apple Silicon architecture uses separate processes/environments to reduce dependency conflicts:

- **Process A — metadata and coarse integrity:** Python, Pillow, hashlib, NumPy, image hashes; no Torch and no FAISS.
- **Process B — deep-feature duplicate audit and feature extraction:** Torch/torchvision; MPS backbone only after parity passes; CPU patch operations initially. No FAISS.
- **Process C — coreset construction:** Torch CPU for upstream-compatible sampler behaviour; no FAISS in the main environment.
- **Process D — simulation and metrics:** NumPy/SciPy and selected statistics libraries; no Torch/FAISS imports.
- **Reference-only environment:** isolated venv for upstream FAISS comparisons, if required. Never import this environment into the production experiment process.

Process A cannot compute deep visual embeddings without Torch. Therefore deep-feature candidate retrieval belongs to the separate Process B pass and must happen before final partition assignment. The split manifest is created only after candidate grouping and review are locked.

## 5. Suggested source layout after implementation authorization

```text
src/adaptivevision/
  config/          # validated configs and schema
  data/            # inventory, duplicates, masks, partitions
  features/        # backbone, patch maker, embeddings, cache
  memory/          # coreset, bank state, distance backend
  calibration/     # tau0, tau_patch, epsilon estimator
  stream/          # order, alarm queue, reviewer simulation
  adaptation/      # arms, candidate policy, quarantine
  evaluation/      # image/pixel metrics, bootstrap, reports
  experiments/     # runner, seeds, checkpoint/resume
  provenance/      # manifests, hashes, source metadata
```

Tests mirror module boundaries. Datasets, caches, weights and results remain outside source control.

## 6. Data and state flow

Each image has a stable `image_id` and `cluster_id`. Each extracted image has a feature-cache record with preprocessing/checkpoint provenance. Each experiment run has a configuration hash, category, seed, split-manifest hash, noise regime and queue mode. Each review event records true class for offline auditing, detector alarm score, queue index, reviewer response, noise draw identifier, selected candidates and memory action. The runtime policy must not read hidden truth for queue selection or candidate admission.

## 7. Failure containment

- A corrupted cache shard fails closed; do not silently recompute and mix incompatible features.
- Missing masks or ambiguous label metadata stop the affected category.
- MPS parity failure falls back to an approved CPU extraction path for the entire study, not a mixture of backends within a category/seed.
- A numerical mismatch in nearest-neighbour decisions stops dependent experiments.
- An undefined owner decision stops the affected milestone.
- A failed pilot gate causes diagnosis and a dated protocol amendment; never patch thresholds after viewing confirmatory Eval.

## 8. Deferred interface

A React/FastAPI dashboard is not part of the core research engine. A future UI may visualize image queues, heatmaps, memory admission history and reports, but it must consume recorded artifacts and must not become the source of scientific truth.
