# Reproducibility, Provenance and Change Control

## 1. Reproducibility principle

A run is reproducible only when its data, code, environment, configuration, random draws, model weights and preprocessing are identified. A seed alone is insufficient.

## 2. Random-number derivation

Use domain-separated deterministic sub-seeds derived from a master seed and stable identifiers. Do not use Python's salted `hash()`.

The final protocol must specify a canonical serialization, such as UTF-8 JSON with sorted keys and compact separators, containing protocol version, master seed, RNG domain, category and stable image/cluster ID. Hash with SHA-256 and convert a documented prefix into an integer seed. Store every derived seed in the run manifest.

Use `numpy.random.default_rng` with explicit bit generator (proposed PCG64). The upstream coreset sampler uses both NumPy and Torch random operations; seed both with separately derived, logged seeds immediately before sampling. Verify the pinned sampler implementation before coding.

Common-random-number draws must be generated independently for D→N and N→D error types. Stream order, coreset, bootstrap and any stochastic component use separate domains.

## 3. Source and checkpoint pinning

- Record exact upstream PatchCore 40-character commit SHA, not `main` or abbreviated hashes.
- Store SHA-256 of relevant source files (`patchcore.py`, `common.py`, `sampler.py` and any referenced backbone/segmentor files).
- Record torchvision weight enum and checkpoint SHA-256.
- Record all dependency versions and lockfile hash.
- Store local patches/forks as explicit diffs with rationale and license review.

## 4. Cache provenance

Feature-cache key covers data manifest, split manifest, preprocessing spec, model/weights, source code hash, feature layer/patch configuration, dtype, device and package versions. Experiment artifacts additionally cover calibration, policy code, epsilon, arm, queue mode, noise, stream order and all seeds. A cache mismatch is a hard failure, not a warning.

## 5. Evaluation firewall

Eval features may be extracted and stored before runs if the pipeline is frozen, but Eval labels and metric results must not be used to select parameters, categories, thresholds, epsilon, seed count or algorithm variants. If any researcher inspects Eval metrics and changes the method, those observations become development data; new untouched data would be required for a fresh confirmatory claim.

## 6. Protocol amendments

Every scientific parameter change requires:

1. Issue ID and reason.
2. Exact old and new values.
3. Evidence motivating change.
4. Whether pilot or Eval outcomes were visible.
5. Affected hypotheses, runs, cached features and metrics.
6. Owner approval and date.
7. Protocol version bump and Git commit.

Never rewrite old results. Mark superseded outputs and preserve their provenance.

## 7. Git and review workflow

- Main branch protected by careful normal commits; no force push or history rewrite.
- Before edits: inspect branch, HEAD, remotes, status and full diff.
- Stage explicit paths only.
- Commit and push only within owner-authorized scope.
- After push, verify remote commit and file contents.
- Independent review checks actual repository content, not only Antigravity's task report.
- Datasets, weights, caches, private logs and secrets never enter Git.

## 8. Reproduction package

The final release should include protocol version, environment lock, source commits, data-manifest hashes, split manifests, run configs, seeds, analysis scripts, metric definitions, test results and a README explaining what is not redistributed.
