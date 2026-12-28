# Reproducibility, Provenance and Change Control

**Status:** Mandatory operating policy (updated in S0, 28 December 2026).

## 1. Reproducibility principle

A run is reproducible only when its data, code, environment, configuration, random draws, model weights, preprocessing, and staged protocol tag are identified. A seed alone is insufficient.

## 2. Random-number derivation

Use domain-separated deterministic sub-seeds derived from a master seed and stable identifiers. Do not use Python's salted `hash()`.

Canonical serialization: UTF-8 JSON with sorted keys and compact separators `(",", ":")`, `ensure_ascii=True`, containing protocol version, master seed, RNG domain, category, and stable image/cluster ID (where applicable). Hash with SHA-256 and convert a documented prefix into an integer seed. Store every derived seed in the run manifest.

Use `numpy.random.default_rng` with explicit `PCG64` bit generator. Stream order, reviewer `D->N` draws, reviewer `N->D` draws, coreset, and bootstrap (`OD-28`) each use separate RNG domains. Note: the pinned upstream PatchCore `ApproximateGreedyCoresetSampler` calls **legacy global NumPy RNG** (`np.random.choice`) and Torch RNG (`torch.nn.Linear`); isolate/restore and seed both deterministically immediately before sampling, verified against the pinned `S5` commit.

## 3. Source and checkpoint pinning

- Record exact upstream PatchCore 40-character commit SHA, not `main` or abbreviated hashes (`S5`).
- Store SHA-256 of relevant source files (`patchcore.py`, `common.py`, `sampler.py`, `backbones.py`, and any referenced segmentor/helper files).
- Record `torchvision` weight enum and checkpoint SHA-256.
- Record independent `Process B-dup` global descriptor model, checkpoint, and hash (`OD-26`, pinned before `S3`, discarded after `S4`).
- Record all dependency versions, OS/architecture, thread counts (`OMP_NUM_THREADS`, etc.), and lockfile hash (`S1`).
- Store local patches/forks as explicit diffs with rationale and license review.

## 4. Cache provenance

Feature-cache key covers data manifest, split manifest, preprocessing spec, model/weights, source code hash, feature layer/patch configuration, dtype, device, and package versions. Experiment artifacts additionally cover calibration, policy code, `epsilon_corr` (FP64 raw + FP32), `OD-03` validity status, arm, queue mode (`closed_loop` vs `common_queue` Frozen-A per `OD-27`), noise, stream order, and all derived seeds. A cache mismatch is a hard failure, not a warning.

## 5. Evaluation firewall

Eval features may be extracted and stored before runs once `S4`–`S6` are locked, but Eval labels and metric results must **never** be used to select parameters, categories, thresholds, `epsilon_corr`, `OD-03` status, `OD-09`/`OD-17` gate floors, seed count, `Fit-40` scope, or algorithm variants. `OD-09` and `OD-17` lock strictly **after S7 and before S9** with zero pilot or confirmatory Eval outcomes visible. If any researcher inspects Eval metrics and alters the method, those observations become development data; new untouched data would be required for a fresh confirmatory claim.

## 6. Staged protocol tags and freeze progression

Do **not** claim full protocol freeze in `S0`. Use five explicit staged Git tags (signed/annotated with owner approval, date, commit SHA, and verified `SHA256SUMS.txt`):

| Tag | Issued after | What is locked | What remains open |
|---|---|---|---|
| `protocol-v0.9-pre-data` | S0 **after independent S0 acceptance review passes** (not merely upon commit) | All reasoning-resolvable specs (`OD-01`–`OD-07`, `OD-10`, `OD-12`, `OD-16`, `OD-18`, `OD-21`, `OD-23`–`OD-25`, `OD-27`, `OD-28`), literature register, deterministic procedures for `OD-08`/`OD-11`/`OD-19`/`OD-26` | `OD-08`/`OD-11`/`OD-19`/`OD-26` checkpoints (S3–S4); `OD-09`/`OD-17` (pre-S9); `OD-13`/`OD-14`/`OD-15` (S9); `OD-20` (S2); `OD-22` (owner choice) |
| `protocol-v0.95-split-locked` | S4 | Adds `OD-08` pilot names, `OD-11` mask resize, `OD-19` preprocessing exceptions, `OD-26` B-dup checkpoint/bands/adjudication records, signed `cluster_manifest.json` & `split_manifest.json` | Backend lock (S6), `OD-09`/`OD-17` (pre-S9), `OD-13`/`OD-14`/`OD-15` (S9) |
| `protocol-v0.98-gates-locked` | Post-S7, strictly **before S9** | Adds `OD-09` (`G1`–`G3` numeric floors, G2 cutoffs, block aggregation) and `OD-17` (`delta_min`, `delta_AUC`, `delta_FPR`, `delta_TPR`, optional `Delta_alt`, 5 H4 inference choices) — zero Eval visible | `OD-13`/`OD-14`/`OD-15` (S9) |
| `protocol-v1.0-pilot-ready` | S9/S10 | Adds S5 upstream pin, S6 backend lock, S9 label-blind `T_budget`/`S`/`Fit-40` scope (`OD-13`–`OD-15`), `U-Full` vs `U-Block` selection | S11 pilot execution |
| `protocol-v1.0-confirmatory-frozen` | S11 passes predeclared gates (before any confirmatory Eval outcome is inspected) | Complete confirmatory protocol | Zero open scientific parameters; any later change requires a controlled amendment (`v1.1`, ...) |

## 7. Protocol amendments

Every scientific parameter, threshold, margin, or decision-rule change after its relevant stage tag requires:

1. Issue ID and reason.
2. Exact old and new values.
3. Evidence motivating the change.
4. Explicit record of whether pilot or confirmatory Eval outcomes were visible.
5. Affected hypotheses, runs, cached features, and metrics.
6. Owner approval and date.
7. Protocol version increment and Git commit/tag.

If a pilot failure motivates an amendment, pilot categories remain permanently development-only and excluded from confirmatory claims. Never rewrite old results; mark superseded outputs and preserve their provenance.

## 8. Git and review workflow

- Standing owner authorization (28 December 2026) permits normal commits and normal pushes for S0 and planned software implementation phases without recurring per-phase permission requests; separate gates still govern downloads, experiment execution, public release, visibility changes, global/system edits, and destructive deletion.
- `main` branch protected by careful normal commits; **no force push, history rewrite, or destructive cleanup**.
- Before edits: inspect repo path, branch, HEAD, remotes, `origin/main` SHA, status, and full diff. Stop if dirty or mismatched.
- Stage explicit paths only; run `git diff --check` and manifest verification.
- Verify remote commit after push.
- Independent review checks actual repository contents, not only an agent report.
- Datasets, weights, caches, temporary Pixel AP files, private logs, and secrets never enter Git.

## 9. Reproduction package

The final release (`S14`, subject to `OD-22` and release authorization) should include protocol tags, environment lock, source commits, data-manifest hashes, split manifests, run configs, derived seeds, analysis scripts, metric definitions, test results, and a README explaining what is not redistributed.
