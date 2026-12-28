# Stage Deliverables and Acceptance Criteria (`S0`–`S14`)

**Status:** Active acceptance matrix (`protocol-v0.9-pre-data` candidate, 28 December 2026). Replaces legacy `M0`–`M11` table.

| Stage | Required deliverables | Minimum acceptance evidence | Stop conditions |
|---|---|---|---|
| **S0** Pre-data spec closure | Reconciled authoritative docs, `04_SOURCE_REGISTER.md`, `02_LITERATURE_POSITIONING.md`, expanded `GLOSSARY.md`, decision matrix, historical banner on planning draft, updated `SHA256SUMS.txt` | Link/anchor, Mermaid/math, ID-consistency, `git diff --check`, full checksum verification; **independent S0 audit** before `protocol-v0.9-pre-data` tag | Any conflicting spec, invented threshold/source claim, S1/code/download drift, or unauthorized tagging |
| **S1** Env foundation | Project-local venv (no FAISS), lockfile, local Mac baseline (`env_baseline.json`), hardened `.gitignore`, `config/`/`provenance/` skeletons, atomic cache, sync `01_HARDWARE_AND_ENVIRONMENT.md` | Clean install, config rejection, atomic/corrupt-load fail-closed, 0 data in Git | `<25 GB` free disk, dependency conflict, unapproved global/system edits |
| **S2** Rights & acq plan | Official VisA URLs, CC BY 4.0 check, external `DATA_ROOT` plan, `OD-20` decision | Verified source metadata & free-space check | Missing separate download authorization or ambiguous rights |
| **S3** Inventory & `B-dup` | Download-gated archive SHA-256, raw inventory, `Process B-dup` pinned descriptor/bands/residual/manual `must-link`/`cannot-link`, `OD-18`/`OD-26` complete-linkage | 100% pairing, deterministic tie-break replay, conflict/cross-label audit report | Unreviewed mixed-label cluster, `must-link`/`cannot-link` collision, unexpected modes/alpha |
| **S4** Partitions & manifests | Finalized `OD-08` (Option P-1 names), `OD-11`, `OD-19`, `OD-26` records, signed `cluster_manifest.json` & `split_manifest.json` (`v0.95-split-locked`) | Zero cross-partition clusters, exact count sums, `Fit-20 ⊂ Fit-40`, `pilot ∩ confirm == ∅`, Capsules `N_eff >= 140` | Any leakage, raw-as-effective substitution, or `<2` eligible pilot categories |
| **S5** Upstream pin | 40-char `patchcore-inspection` commit SHA, file hashes, multi-canvas golden fixture (`>=2` distinct `(H, W)`) | Reproducible fixture in isolated reference env; 0 FAISS in main venv | Unexplained upstream divergence or missing multi-canvas capture |
| **S6** Extraction & parity | `layer2+layer3` `1024-D` FP32 shards strictly for `S4` manifests; single locked backend | CPU/MPS parity (`max(\|\|ref\|\|_2, 1e-12)` + 0 flips), multi-canvas `RescaleSegmentor` parity, shard hashes, bytes/img log | Parity breach, corrupt shard, mixed backend, `<25 GB` free disk |
| **S7** `M0` coreset & Cal | CPU 10% coreset (`torch.no_grad()`, legacy NumPy + Torch RNGs, indices), Cal-only `tau0`/`tau_patch`, `OD-01`/`OD-02` `epsilon_corr`, `OD-03` status, `d2_M0` cache | Same-machine index determinism, SciPy `cdist` parity + 0 flips, `n=100/150` ranks, 0 Eval IDs | `OD-03` invalidity triggered, nondeterministic coreset, Eval ID in Cal |
| **Pre-S9 Gate** | Locked `OD-09` & `OD-17` (`protocol-v0.98-gates-locked`) | Signed numeric floors/margins/5 H4 choices + assertion that 0 Eval outcomes exist | Any pilot or confirmatory Eval visibility, invented rationale |
| **S8** Synthetic algo tests | Pure NumPy verification of `OD-23`–`OD-25`, `OD-27`, `OD-28`, quarantine, strict-`>` ROC, external-sort Pixel AP | 16 edge cases, 18 invariants, dup-ID crash, exact ties, Pixel AP `<=1e-12` vs `sklearn`, 0 orphan temps | Any invariant failure or parity diff |
| **S9** Label-blind bench | Wired simulator + batched Eval + streaming Pixel AP + crash/resume; synthetic `30`-run pilot & `48`-run confirmatory shape benchmarks | Measured RSS/swap/I/O/Pixel AP time, crash-resume replay, `OD-13`–`OD-15` locked vs `T_budget` | Any real Eval access, orphan temp files, unmeasured runtime guess |
| **S10** E2E dry run | Tiny synthetic 2-cat CLI round-trip + firewall audit (`protocol-v1.0-pilot-ready`) | Double-run discrete replay identical; negative leakage tests pass | Any Eval leakage or wiring failure |
| **S11** Disjoint pilot | Run 2-category pilot (`372` core; `186` Fit-20 gates) & evaluate **pre-locked `v0.98` gates** | Complete telemetry, exact gate arithmetic, zero-denom checks, Go/No-Go record (`v1.0-confirmatory-frozen` on Go) | Missing separate execution auth; post-hoc threshold tuning; failed gate stops progression |
| **S12** Confirmatory runs | Run 5-category locked grid (`125S` core / `245S` overall w/ OFAT per Fit size + `OD-13`) | 0 missing cells, checksums, 0 persistent FP32 pixel maps, 0 orphan temps | Failed gate, incomplete manifests, category/parameter substitution |
| **S13** Stats & replay | Predeclared estimands (`OD-16`), `OD-28` bootstrap, Level-2/3 summaries, `H4` `OD-17` inference, clean replay | Replay diff = 0 on discrete events; independent audit reproduces headline metrics | Eval leakage, misleading aggregation, hidden negative results |
| **S14** Packaging | Final report, static figures, reproducible README, secret/data/license scan | Every claim traces to script + artifact hash; clean repo scan | Missing release/visibility auth (`OD-22`), leaked data/weights/secrets |

## General acceptance rules

- Evidence must be reproducible from commands, pinned versions, staged tag, and commit SHA.
- Passing software tests proves implementation faithfulness, never scientific validity or empirical power.
- Any deviation after a stage tag requires a controlled amendment with reason, visibility status, owner approval, and version bump.
- Independent review inspects actual repository contents and GitHub commit, not only an agent report.
