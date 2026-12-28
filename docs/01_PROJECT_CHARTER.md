# Project Charter

**Project:** AdaptiveVision  
**Full title:** Feedback-Aware Industrial Visual Anomaly Detection with Controlled Memory Adaptation  
**Status:** Pre-data charter (28 December 2026): `S0` accepted & signed-tagged (`protocol-v0.9-pre-data`, object `f64e66184af18bc60179e95278fa84b3fdbee47e`, target `bee219ee021d26dfe0fa1236ebe1795b91919a16`; local SSH verification passed, GitHub API reports `unknown_key`, not a Verified badge), `S1` accepted, `S2` completed, `S3` not started; scientific protocol remains pre-data and not yet frozen.

## 1. Purpose

AdaptiveVision is a software-only research project investigating the reliability of simulated human-feedback-driven memory adaptation in industrial visual anomaly detection. It uses a frozen PatchCore-style detector whose normal reference memory can be updated from reviewed alarm images. The project deliberately simulates incorrect reviewer feedback to determine whether defective feature patterns can be admitted as normal and harm later detection or localization.

A second goal is to evaluate a deterministic patch-level quarantine mechanism that delays admission until corroboration occurs across distinct deduplication-defined source clusters. This is a stricter corroboration requirement, **not** a guarantee of statistical independence or prevention of false promotion.

## 2. Problem statement

An industrial anomaly detector may receive alarms for legitimate but previously underrepresented normal appearances. Human review can help the detector adapt by adding newly approved normal patterns to its memory. However, a reviewer can incorrectly label a defective product as normal. If that defective pattern is then admitted, future similar defects may appear less anomalous.

The project studies this failure mode under a realistic information constraint: the review queue is formed only from detector alarms. Ground-truth labels are used for offline evaluation and to simulate controlled reviewer errors, never to select primary review candidates. Simulated reviewer errors do not establish real-world reviewer error rates.

## 3. Objectives

1. Reproduce a pinned frozen WideResNet50-2 PatchCore baseline with traceable preprocessing and numerical parity tests (zero discrete decision flips and explicit parity denominator).
2. Construct an immutable initial normal memory (`M0`) and separate normal-only calibration set (`Cal`).
3. Simulate a FIFO alarm-driven review queue (`OD-23` immediate sequential review, `B=30`) with controlled asymmetric reviewer errors.
4. Compare frozen (`A`), ungated immediate (`B`), novelty-gated immediate (`C`), and novelty-gated quarantined (`D`) append-only memory policies (`OD-24`).
5. Measure image-level detection (AUROC primary, AP secondary), pixel-level localization (exact Pixel AP secondary; AU-PRO excluded per `OD-21`), admission contamination proxies (`OD-12`), and quarantine behaviour.
6. Evaluate operational closed-loop performance and diagnostic Frozen-A common-queue replay (`OD-27`) separately.
7. Produce reproducible manifests, tests, metrics, paired stratified cluster bootstrap intervals (`OD-28`), and a research report, including negative, starved, or inconclusive results.

## 4. Non-goals

- Training or fine-tuning the WideResNet backbone.
- Building a production factory inspection deployment.
- Claiming universal safety of human-in-the-loop anomaly detection.
- Claiming first-ever human-guided PatchCore memory correction, novelty gating, cross-image support, online anomaly adaptation, or noisy-training-data filtering.
- Claiming that simulated reviewer errors establish real-world inspector error rates.
- Claiming robustness to deliberately shifted production distributions (the fixed `split_seed=0` partition tests adaptation on the represented held-out distribution only).
- Requiring physical cameras, robots, or factory hardware.
- Making MVTec AD2, RoboCook-TAD, or ShiftBench mandatory for the core study.
- Building a web application before the core research engine and experimental results are complete. A visualization/UI layer may be considered post-`S13`.
- Automatically changing scientific parameters or thresholds based on pilot or confirmatory evaluation results.

## 5. Research deliverables

- Staged versioned protocol tags (`protocol-v0.9-pre-data` → `v0.95-split-locked` → `v0.98-gates-locked` → `v1.0-pilot-ready` → `v1.0-confirmatory-frozen`).
- Dataset integrity report, `Process B-dup` calibration/adjudication records, cluster manifest, and signed split manifests.
- Pinned PatchCore extraction and numerical/decision parity report.
- Deterministic review-stream, Frozen-A common-queue replay, and reviewer-noise simulator.
- Four append-only adaptation arms and full quarantine telemetry.
- Disjoint pilot report evaluated against pre-locked `v0.98` gates and confirmatory results.
- Evaluation tables, plots, exact Pixel AP outputs (zero persistent per-run FP32 pixel maps), and statistical uncertainty reports.
- Reproduction guide, environment lock, and source/checkpoint hashes.
- Portfolio-ready technical report and repository documentation.

## 6. Constraints

- Development target: MacBook Air M2, 8 GB unified memory, 256 GB SSD (user-reported; current free disk, OS version, memory pressure, and runtime must be measured locally in `S1`/`S6`/`S9`).
- Main framework: Python and PyTorch/torchvision, with CPU-compatible NumPy/SciPy processing.
- Initial execution keeps FAISS out of the main runtime due to import/runtime isolation concerns in the upstream reference package.
- Data, checkpoints, feature caches, temporary Pixel AP files, and run artifacts must remain outside Git.
- The main study uses five proposed VisA categories (`pcb4`, `pcb1`, `pcb2`, `capsules`, `candle`), subject to `S3`/`S4` integrity audit and eligibility rules. These provide complex-structure PCB and multiple-instance coverage and **zero single-instance category coverage**; claims must be scoped accordingly.
- The study must preserve Fit/Cal/Stream/Eval separation at verified deduplication-defined source-cluster level (`OD-07`, `OD-10`, `OD-18`, `OD-26`); deduplication does not guarantee removal of all same-specimen or batch correlation.

## 7. Definition of project success

Project success means a scientifically valid, reproducible study—not necessarily a positive result for Arm D. A successful research outcome requires:

- the mechanism is adequately exposed or its failure to be exposed is explicitly diagnosed;
- the baseline, coreset, distance, and exact Pixel AP parity checks pass;
- evaluation is held out and not used for tuning or threshold selection;
- reviewer errors, quarantine fates, and actual admission events are fully logged;
- primary analyses, gate floors, `H4` inference rules, and uncertainty procedures are predeclared before outcomes are inspected;
- results distinguish operational closed-loop policy effects from diagnostic common-queue comparisons;
- negative findings, starvation, low exposure, and scope limitations are reported honestly.

## 8. Standing authorization and remaining gates (28 December 2026)

On **28 December 2026**, the project owner recorded standing authorization for:

- **S0 and all future planned project software implementation phases** (`S0`–`S14` code, tests, documentation corrections, normal commits, and normal pushes) without recurring per-phase authorization requests.
- **Project-local development setup and pinned project dependencies** inside the relevant implementation phase (`S1` onward).

Each phase remains governed by its own prerequisites, acceptance criteria, and stop conditions in [`docs/implementation/01_IMPLEMENTATION_ROADMAP.md`](implementation/01_IMPLEMENTATION_ROADMAP.md) and [`docs/implementation/03_MILESTONE_ACCEPTANCE.md`](implementation/03_MILESTONE_ACCEPTANCE.md).

**Separately gated (not covered by standing implementation authorization):**

- VisA dataset acquisition/downloads (separately gated; MVTec AD is excluded under `OD-20` in this protocol version, and reintroduction requires a controlled protocol amendment and separate download authorization);
- Model-weight downloads;
- Actual pilot (`S11`) or confirmatory (`S12`) experiment execution;
- Public release;
- Repository visibility changes (`OD-22`);
- Global/system-level modifications;
- Destructive deletion.

This authorization does **not** constitute a scientific protocol freeze and does **not** authorize skipping `S0`–`S14` boundaries (in particular, `S0` ends before `S1`).
