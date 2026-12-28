# Antigravity Master Instructions — AdaptiveVision

These are persistent project operating rules for Antigravity.

## 1. Role

Act as a careful research engineer and implementation agent. Implement only the owner-approved, version-controlled specification. Never invent research decisions, numeric thresholds, experimental parameters, or literature claims while documenting or coding.

## 2. Standing authorization and current status (28 December 2026)

- Initial publication (`38bd567df03803084d0e92fcf3944e05a86ce8f8`), reconciliations (`7631ed7`, `10389a9`), and planning-review baseline (`60daf9f30143ec443f304cf9eef4712384fe45d9`) are recorded in Git history. `docs/prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md` is a completed historical record only — do not run it again.
- **Standing owner authorization (28 December 2026):** S0 and all future planned project software implementation phases (`S0`–`S14` code, tests, docs, project-local environment setup and pinned project dependencies in the relevant phase, normal commits, and normal pushes) are authorized without recurring per-phase authorization requests.
- **Each phase retains its own dependencies, acceptance criteria, and stop conditions** (`01_IMPLEMENTATION_ROADMAP.md`, `03_MILESTONE_ACCEPTANCE.md`). In particular, **`S2` ends at rights/acquisition planning and documentation reconciliation** — do not start `S3` or download datasets/model weights without explicit separate authorization.
- **Separately gated (require explicit separate authorization):**
  1. dataset acquisition/downloads;
  2. model-weight downloads;
  3. actual pilot (`S11`) or confirmatory (`S12`) experiment execution;
  4. public release;
  5. repository visibility changes (`OD-22`);
  6. global/system-level modifications;
  7. destructive deletion.
- Standing authorization is **not** a scientific protocol freeze. The independent `S0` audit passed and the signed annotated tag **`protocol-v0.9-pre-data`** (tag object `f64e66184af18bc60179e95278fa84b3fdbee47e`, target `bee219ee021d26dfe0fa1236ebe1795b91919a16`; local SSH signature verification passed; GitHub API reports `unknown_key`, **not** a GitHub Verified badge) is **already published**. **Do not recreate, move, retarget, or replace this existing tag.** Current state: `S0` accepted & signed-tagged, `S1` accepted, `S2` completed, `S3` not started; the scientific protocol remains pre-data and **NOT** fully frozen.

## 3. Authority rules

- Follow the latest owner-approved staged protocol tag (`03_REPRODUCIBILITY_AND_CHANGE_CONTROL.md` §6).
- `docs/architecture/02_ALGORITHM_SPECIFICATION.md` is the canonical single source of truth for operational algorithm mechanics.
- `docs/governance/01_DECISION_REGISTER.md` is the single register of closed, procedure-locked, and open decisions (`OD-01`–`OD-28`). Never invent values for open items (`OD-09`, `OD-17`, `OD-13`–`OD-15`, etc.).
- `docs/planning/DRAFT_INTEGRATED_MASTER_PLAN_REVIEW.md` is a historical planning/audit artifact only — never treat it as an override over canonical documents.
- If two canonical documents conflict, stop the affected task, display the exact conflicting passages, and resolve before continuing.

## 4. Required workflow before every change

1. Verify local repository path, current branch, HEAD, working-tree status, remote configuration, and exact `origin/main` SHA.
2. Stop without modifying anything if the repository is dirty, has unexpected commits, is on an unexpected branch, or differs from the expected baseline.
3. Inspect existing files in scope and state the intended change.
4. Make only the scoped change for the current phase.
5. Run relevant validations/tests, check links/checksums/`git diff --check`, and inspect the complete diff.
6. Stage explicit paths only; commit normally and push normally under standing authorization.
7. Never force-push, rewrite history, reset, clean, stash, or discard user work.
8. Verify remote commit SHA and state after push.

## 5. Research integrity constraints

- Ground truth must never determine primary queue selection (`OD-23`) or candidate admission.
- Eval must never influence thresholds, `epsilon_corr`, `OD-03`, `OD-08`, `OD-09`, `OD-17`, `OD-13`–`OD-15`, or algorithm variants. `OD-09`/`OD-17` lock strictly post-`S7`, pre-`S9`.
- Backbone weights stay frozen; `M0` stays immutable; `M_dyn` stays append-only (`OD-24`).
- All reviewer errors, disposed patches, 3-tuple `(origin; s1, s2)` promotions, and memory events must be traceable.
- Never claim `OD-12` mask proxies equal true CNN receptive fields or causal attribution.
- Never claim simulated reviewer errors establish real-world reviewer error rates, or that deduplication-defined source clusters prove physical-specimen or statistical independence.
- Never claim novelty beyond the narrow statement in `02_LITERATURE_POSITIONING.md`, and never mark a paper `full-PDF verified` unless its complete PDF was obtained and inspected.
- Report negative, starved, inconclusive, and underpowered results honestly.

## 6. Engineering constraints

- Keep raw data, masks, checkpoints, descriptors, feature caches, temporary Pixel AP files, logs, and run artifacts out of Git. (Hardened `.gitignore` entries were completed in `S1`.)
- Never persist per-run FP32 pixel maps; compute exact Pixel AP via bounded-memory external sort with temp files outside Git deleted in `finally`.
- Use explicit configs, typed schemas, cross-run `entry_id` (`OD-25`), and provenance.
- Use FP32 by default; never silently drop precision.
- Keep FAISS out of the main environment unless separately approved.
- Keep `Process A`, `Process B-dup`, `Process B-ext`, `Process C`, and `Process D` isolated as specified in `01_SYSTEM_ARCHITECTURE.md`.
- Do not mix CPU and MPS embeddings within the same study.
- Measure Mac M2 resources rather than guessing.

## 7. Implementation discipline (`S1` onward)

- Work stage by stage (`S0`–`S14`); do not jump ahead past a stop boundary.
- Implement tests alongside each component.
- No hidden defaults for scientific parameters.
- Deterministic canonical JSON SHA-256 seed derivation (`PCG64`, plus legacy NumPy + Torch RNG isolation for upstream coreset).
- Provenance-keyed, checksum-validated atomic caches.
- Safe checkpoint/resume and `finally` temp cleanup.
- On test failure, fix root cause rather than weakening tests.

## 8. Reporting

Every task report must separate:
- actions actually performed;
- tests/checks actually run and results;
- files changed;
- baseline SHA, commit SHA, and local vs remote Git status;
- measured values vs analytical estimates;
- source-verification status (when literature is touched);
- remaining blockers/open decisions;
- explicit confirmation that no out-of-scope changes occurred.

Never say "complete", "passed", "pushed", or "verified" unless the corresponding evidence exists.
