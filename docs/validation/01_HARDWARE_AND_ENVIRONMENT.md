# Hardware and Environment Validation Plan

**Target machine:** MacBook Air M2, 8 GB unified memory, 256 GB SSD (user-reported).  
**Status:** No measurements have been performed on the target Mac.

## 1. Design goals

- Avoid loading the five-category feature cache simultaneously into RAM.
- Extract features sequentially, beginning with batch size 1.
- Use MPS for the backbone only if a representative forward/feature path passes numerical checks.
- Keep patch post-processing and exact search on CPU initially.
- Use disk-backed FP32 cache shards.
- Avoid FAISS in the main adaptivevision environment until imports and operations are independently validated.
- Separate Torch-heavy and NumPy/SciPy simulation processes.
- Checkpoint long tasks and support restart without mixing artifacts.

## 2. Storage estimates

Prior planning estimates put five-category FP32 feature caches at approximately 19.17 GiB (about 20.58 decimal GB) and one-category shards at approximately 3.15–4.25 GiB, depending on actual retained images and patch-grid shapes. These are planning estimates, not measured artifact sizes. Recalculate exact bytes from actual feature tensor shapes before committing to an execution plan.

Provisional free-space gates:

- `<25 GB` free: hard stop for feature extraction.
- `25–54 GB`: one-category-at-a-time FP32 cache mode.
- `>=55 GB`: all-five cache coexistence may be considered, but only after actual cache-size measurement and reserve-space check.

Record decimal GB versus GiB consistently. Never delete user data to make room without explicit approval.

## 3. Environment pinning

Record:

- macOS version and build;
- Apple Silicon architecture;
- Python exact version;
- PyTorch/torchvision exact versions;
- NumPy, SciPy, Pillow, scikit-learn and threadpoolctl versions;
- BLAS/OpenMP runtime information and thread counts;
- package lockfile and environment hash;
- checkpoint enum and SHA-256;
- upstream PatchCore full commit SHA and source file hashes.

PyTorch 2.16.0 was officially announced on 17 December 2026, including Apple Silicon/MPS-related changes. This is a candidate to evaluate, not an automatic recommendation or proof that the full pipeline works on this machine. See the [official PyTorch 2.16 release announcement](https://pytorch.org/blog/pytorch-2-16-release-blog/).

## 4. MPS validation

1. Verify MPS availability and basic tensor operations.
2. Run a minimal WideResNet50-2 `IMAGENET1K_V1` forward.
3. Run actual layer2/layer3 extraction at representative target dimensions.
4. Verify pooling/interpolation/patch embedding operators.
5. Compare CPU and MPS outputs on the same images.
6. Check max absolute and relative L2 differences, alarm flips, top-30 candidate flips and threshold-boundary decisions.
7. Monitor unified memory, process RSS, swap growth and thermal/performance behaviour.

If MPS path fails parity or stability, use one approved CPU extraction path for all main-study features. Do not mix MPS and CPU feature extraction within a study without a new validated protocol branch.

## 5. Distance search

Main environment uses chunked FP32 squared-L2 computation. Compare against SciPy `cdist(..., metric="sqeuclidean")` computed in float64 on fixed fixtures. Check raw numeric tolerance and discrete decision equivalence for alarms, top-30 candidates, quarantine matches, promotions and final metrics. A small tolerance alone is not sufficient if it changes a decision.

If upstream FAISS parity is required, run it in an isolated reference virtual environment or separate machine. The upstream `common.py` currently imports FAISS at module import, so avoid bringing this dependency into the main process unless the integration is explicitly tested.

## 6. Runtime and seed decision

Stage 6 must time a complete representative end-to-end category run, including feature loading, stream simulation, quarantine operations, Eval scoring, pixel metrics and report generation. Use measured times, not arbitrary runtime guesses. The five-versus-ten seed decision must use the owner's declared wall-clock budget and exact workload formula. If neither fits, stop for owner decision rather than silently reducing study scope.

## 7. Resource telemetry

For each stage record:

- free disk before/after;
- cache bytes and shard count;
- peak process RSS and system memory pressure;
- swap before/after;
- MPS/device utilization where available;
- wall-clock time and CPU thread count;
- failures and restart/resume result.

No target-Mac feasibility claim is valid until these measurements exist.
