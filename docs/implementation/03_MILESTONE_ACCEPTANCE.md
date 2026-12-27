# Milestone Deliverables and Acceptance Criteria

**Status:** Proposed acceptance matrix.

| Milestone | Required deliverables | Minimum acceptance evidence | Stop conditions |
|---|---|---|---|
| M0 Protocol freeze | Approved research protocol, architecture, decisions, source register | Owner sign-off, frozen commit/tag, no critical open decisions | Any unresolved scientific decision or source conflict |
| M1 Repo/environment | Source tree, lockfiles, config schema, logging/provenance | Reproducible environment, clean tests, no secrets/data in Git | Package conflict, unexplained environment drift |
| M2 Dataset | Inventory, duplicate clusters, mask audit, split manifests | Hashes, manual review record, arithmetic, no cross-partition cluster | Cross-label ambiguity, insufficient Eval/Stream, leakage |
| M3 Features | Pinned backbone, embedding extractor, FP32 cache | CPU parity; MPS parity if used; cache hashes; dimensions | Any unexplained shape/score mismatch, corrupt shard |
| M4 Baseline | Coreset M0, thresholds, AN-1 scores/maps | Upstream numerical and discrete-decision parity; no Cal/Eval leakage | Wrong distance convention, nondeterministic sampler |
| M5 Simulator | Stream order, alarm queue, review/noise logs | FIFO, fixed B, deterministic draws, no GT queue access | Queue uses truth or draws untraceable |
| M6 A/B/C | Frozen and immediate update arms | Unit/integration tests, exact candidates, complete admission logs | M0 modified, incorrect reviewer action |
| M7 D | Quarantine, matching, support, promotion, TTL | All invariants and boundary tests; support provenance | duplicate votes, wrong vector promoted, TTL ambiguity |
| M8 Pilot | Separate pilot categories, G1–G3 report | Approved gate calculation, full telemetry and amendments | Confirmatory Eval inspected/tuned |
| M9 Main | Confirmatory run matrix and checkpoints | All runs traceable, no category/parameter substitution | failed gate, incomplete manifests, hidden retries |
| M10 Analysis | Metrics, uncertainty, plots, report | Reproducible analysis from saved artifacts | Eval leakage, misleading aggregation |
| M11 Presentation | Optional report viewer / UI | Read-only artifacts, no scientific logic duplication | UI changes experiment results or adds unapproved scope |

## General acceptance rules

- Evidence must be reproducible from commands, environment versions and commit SHA.
- A passing test does not prove scientific validity; methodology review remains separate.
- Any deviation requires a written record with reason, impact, owner approval and affected artifacts.
- A milestone is not accepted until the independent review compares actual files and GitHub commit to the report.
