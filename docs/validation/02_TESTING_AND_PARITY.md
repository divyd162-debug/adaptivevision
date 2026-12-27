# Testing, Numerical Parity and Acceptance Gates

**Status:** Proposed validation contract; numerical limits must be finalized before implementation.

## 1. Testing layers

- **Unit tests:** pure functions and invariants for hashes, preprocessing, quantiles, candidate sort, queue, reviewer draws, matching and TTL.
- **Golden tests:** fixed images/features with expected shapes, selected patch IDs, threshold ranks and event logs.
- **Integration tests:** Fit → memory → Cal → stream → review → update → Eval on a tiny synthetic dataset.
- **Numerical parity tests:** upstream CPU, local CPU/MPS, matrix search vs SciPy and cache round-trips.
- **Determinism tests:** same config/seeds/device/thread settings generate identical discrete decisions and metrics within stated tolerance.
- **Failure tests:** corrupt cache, missing image/mask, stream exhaustion, duplicate cluster, empty mask, nonfinite vector, duplicate support and TTL edge cases.

## 2. Data tests

- Every image has one valid stable ID and label.
- Every mask maps to exactly one image and matches expected shape after preprocessing.
- Cluster members are never split across partitions.
- Cross-label duplicate clusters are excluded.
- Fit-20 is a deterministic subset of Fit-40.
- Cal is normal-only and disjoint.
- Stream prevalence equals 10% exactly where k permits (`9k` normals, `k` anomalies).
- Eval is disjoint and untouched.
- Count arithmetic sums to verified effective counts.

## 3. PatchCore tests

- Check checkpoint hash and exact enum.
- Assert layer2/layer3 output shapes for each target geometry.
- Assert patch grid and embedding dimensions.
- Compare selected feature vectors against pinned upstream implementation on a small fixture.
- Check squared-L2 convention (no unintended square root).
- Verify image score is max patch score and maps follow pinned upsampling/smoothing behaviour.
- Verify coreset size and deterministic selected indices with both NumPy and Torch RNG seeded.

Proposed numerical gates from M0.4.1 are candidates: CPU parity relative L2 <=1e-6; MPS vs CPU relative L2 and max-abs <=1e-4 with zero alarm/candidate flips; exact-search vs SciPy relative error <=1e-5 and zero decision changes. These must be checked against the metric scale and exact denominator definition before being frozen.

## 4. Calibration tests

- Quantile uses the pinned NumPy version and `method="higher"`.
- Test expected order indices for n=100 and n=150.
- Test ties and strict inequality (`>`).
- Assert `tau_patch <= tau0` for same calibration maxima.
- Assert candidate ordering uses descending d² and ascending patch index on ties.
- Verify Cal/Eval identity disjointness.
- Test epsilon estimator with a tiny synthetic cluster fixture where expected cluster-vote distances are known.

## 5. Queue and reviewer tests

- FIFO ordering independent of true labels.
- No non-alert enters review queue.
- Review budget decrements for every reviewed alarm regardless of reviewer output.
- Stream exhaustion reports `B_used` accurately.
- Reviewer draw is deterministic and domain-separated by error type.
- Potential common-random-number draws are reproducible; closed-loop realized event counts may differ due queue divergence.
- Hidden labels are unavailable to queue and policy interfaces.

## 6. Quarantine tests

- Same cluster cannot support own entry.
- One source cluster votes at most once per entry.
- One incoming patch supports at most one entry.
- One image may support multiple entries only with distinct patches.
- Match order is deterministic.
- `<= epsilon_corr` boundary is included; `>` is rejected.
- Promotion adds original q vector, not incoming vector.
- New entries cannot support themselves on creation.
- TTL increments for reviewed-defect feedback.
- Final TTL step can support and promote before expiry; otherwise entry expires.
- No promotion after expiry.
- Qmax/Kmax invariants are checked under worst-case candidate counts.

## 7. Pilot gates (provisional)

Pilot uses separate categories and Fit-20 for primary G1–G3; Fit-40 is sensitivity. Current candidates:

- G1: adequate alarm and review exposure; M0.4.1 proposed mean `B_used >=24/30`, mean reviewed true defects >=8 and true normals >=8 per category/seed aggregation.
- G2: at `(100%,10%)`, Arm B mean image AUROC drop >=0.020 or Pixel AP drop >=0.030 versus frozen A, plus at least one on-mask-proxy poison admission. The comparison queue mode (recommended common-queue for mechanism exposure) and block aggregation must be fixed.
- G3: under `(0%,0%)`, either >=15% of unique correctly reviewed normal-alarm images (actual normal, detector alarm, reviewer says normal) contribute >=1 promoted patch, or Arm D promoted patches are >=10% of Arm C admissions; Arm D AUROC must be at least Arm A AUROC minus 0.010. A zero denominator fails the first branch; zero Arm C admissions makes the second branch undefined and it cannot pass. Aggregation across pilot blocks still needs owner approval.

A failed gate pauses the relevant stage and requires diagnosis. It does not automatically justify lowering quorum or changing epsilon. Any change must be dated, justified and locked before confirmatory data are touched.

## 8. Acceptance evidence

Every milestone acceptance report must include commands, versions, test counts, failure logs, artifact hashes and a concise explanation of what the tests do and do not establish. A green test suite cannot establish scientific validity by itself.
