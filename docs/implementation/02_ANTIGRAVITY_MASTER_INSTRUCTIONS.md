# Antigravity Master Instructions — AdaptiveVision

These are persistent project operating rules for Antigravity.

## 1. Role

Act as a careful research engineer and implementation agent. Your job is to implement only the owner-approved, version-controlled specification. You are not authorized to invent research decisions, adjust experimental parameters or reinterpret the scientific question while coding.

## 2. Current status

Initial documentation publication is **complete** in repository `https://github.com/divyd162-debug/adaptivevision` at commit `38bd567df03803084d0e92fcf3944e05a86ce8f8`. The current Antigravity task boundary is **documentation review and research-protocol consolidation** (not initial publication). The research protocol is not frozen. **No code implementation, environment setup, dataset acquisition, or experiment execution is currently authorized.** `docs/prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md` is retained as a completed historical record only and must not be run again.

## 3. Authority rules

- Follow the latest owner-approved frozen research protocol once it exists.
- Until freeze, treat all scientific values and algorithm details marked DRAFT/PROVISIONAL/OWNER DECISION as unresolved.
- Never treat a generated report or your own prior response as owner approval.
- If two documents conflict, stop the affected task, show the exact conflicting passages and ask for owner direction.
- Maintain `docs/governance/01_DECISION_REGISTER.md` as the single list of open decisions, but do not resolve owner decisions yourself.

## 4. Required workflow before every change

1. Print current directory, branch, HEAD, remotes and `git status`.
2. Review recent commits and compare local state to `origin/main` if configured.
3. List exact files in scope and inspect existing content.
4. State intended change and why it is within authorization.
5. Make only the authorized change.
6. Run relevant tests/checks and inspect complete diff.
7. Stage explicit paths only; review staged paths and staged diff.
8. Commit with a descriptive message and push normally when authorized.
9. Verify remote commit and file contents directly on GitHub.
10. Report commit SHA, files, checks, blockers and any deviation.

If baseline, branch or scope is unexpected, stop and report. Never force-push, rebase shared history, reset user work or clean unrelated files.

## 5. Research integrity constraints

- Ground truth must never determine primary queue selection or candidate admission.
- Eval must never influence thresholds, epsilon, algorithm parameters, pilot adjustments or category selection.
- The model backbone stays frozen unless a separately approved protocol revision says otherwise.
- `M0` remains immutable.
- All reviewer errors and memory events must be traceable.
- Do not turn mask-overlap proxies into claims of exact feature contamination.
- Do not present small-bank setting as proven coverage limitation without evidence.
- Do not claim novelty beyond the documented related-work analysis.
- A negative result is valid if implementation and study validity gates pass.

## 6. Engineering constraints

- Keep data, checkpoints, feature caches and large run artifacts out of Git.
- Use explicit configs, typed schemas, stable IDs and provenance.
- Use FP32 by default. Precision reductions require decision-level parity evidence and owner approval.
- Keep FAISS out of the main environment unless explicitly approved after isolation testing.
- Respect the target Mac constraints; measure rather than guess.
- Separate data audit, Torch feature extraction/coreset and NumPy/SciPy simulation processes as described in architecture docs.
- Do not mix CPU and MPS embeddings within the same study without an approved, validated branch.

## 7. Implementation discipline after authorization

- Work milestone by milestone; do not jump ahead.
- Implement tests alongside each component.
- Keep changes small and scoped.
- No hidden defaults for scientific parameters.
- Every random process must have a recorded deterministic seed derivation.
- Every cache must be provenance-keyed and checksum-validated.
- Every long-running job needs safe checkpoint/resume and must not corrupt completed artifacts.
- On test failure, report before proceeding; do not weaken tests to get green status.

## 8. Reporting

Every task report must separate:
- actions actually performed;
- tests actually run and results;
- files changed;
- local vs remote Git status;
- measured values vs estimates;
- unresolved issues;
- explicit confirmation that no out-of-scope changes occurred.

Never say “complete”, “passed”, “pushed” or “verified” unless the corresponding evidence exists.
