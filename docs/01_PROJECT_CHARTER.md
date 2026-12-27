# Project Charter

**Project:** AdaptiveVision  
**Full title:** Feedback-Aware Industrial Visual Anomaly Detection with Controlled Memory Adaptation  
**Status:** Draft charter, 28 December 2026

## 1. Purpose

AdaptiveVision is a software-only research project investigating the reliability of human-feedback-driven memory adaptation in industrial visual anomaly detection. It uses a frozen PatchCore-style detector whose normal reference memory can be updated from reviewed alarm images. The project deliberately simulates incorrect reviewer feedback to determine whether defective feature patterns can be admitted as normal and harm later detection or localization.

A second goal is to evaluate a deterministic patch-level quarantine mechanism that delays admission until corroboration occurs across distinct deduplication-defined source clusters. This is a stricter corroboration requirement, **not** a guarantee of statistical independence or prevention of false promotion.

## 2. Problem statement

An industrial anomaly detector may receive alarms for legitimate but previously underrepresented normal appearances. Human review can help the detector adapt by adding newly approved normal patterns to its memory. However, a reviewer can incorrectly label a defective product as normal. If that defective pattern is then admitted, future similar defects may appear less anomalous.

The project studies this failure mode under a realistic information constraint: the review queue is formed only from detector alarms. Ground-truth labels are used for offline evaluation and to simulate controlled reviewer errors, never to select primary review candidates.

## 3. Objectives

1. Reproduce a specified frozen WideResNet50-2 PatchCore baseline with traceable preprocessing and numerical parity tests.
2. Construct an immutable initial normal memory and separate calibration set.
3. Simulate a FIFO alarm-driven review queue with fixed review budget and controlled asymmetric reviewer errors.
4. Compare frozen, ungated immediate, novelty-gated immediate and novelty-gated quarantined memory policies.
5. Measure image-level detection, pixel-level localization, admission contamination and quarantine behaviour.
6. Evaluate operational performance and more controlled common-queue diagnostics separately.
7. Produce reproducible manifests, tests, metrics and a research report, including negative or inconclusive results.

## 4. Non-goals

- Training or fine-tuning the WideResNet backbone.
- Building a production factory inspection deployment.
- Claiming universal safety of human-in-the-loop anomaly detection.
- Claiming first-ever human-guided PatchCore memory correction or novelty gating.
- Requiring physical cameras, robots or factory hardware.
- Making MVTec AD2, RoboCook-TAD or ShiftBench mandatory for the core study.
- Building a web application before the core research engine and experimental results are complete. A visualization/UI layer may be considered later.
- Automatically changing scientific parameters based on evaluation results.

## 5. Research deliverables

- Frozen research protocol with owner decision history.
- Dataset integrity report, cluster manifest and split manifests.
- PatchCore extraction and baseline parity report.
- Deterministic review-stream and reviewer-noise simulator.
- Four adaptation arms and quarantine telemetry.
- Pilot report and confirmatory results.
- Evaluation tables, plots and statistical uncertainty reports.
- Reproduction guide, environment lock and source/checkpoint hashes.
- Portfolio-ready technical report and repository documentation.

## 6. Constraints

- Development target: MacBook Air M2, 8 GB unified memory, 256 GB SSD (user-reported; current free disk and OS version must be measured locally).
- Main framework: Python and PyTorch/torchvision, with CPU-compatible NumPy/SciPy processing.
- Initial execution should not require FAISS in the main runtime due a known import/runtime isolation concern in the upstream reference package.
- Data and feature caches must remain outside Git.
- The main study uses five proposed VisA categories, subject to integrity audit and eligibility rules.
- The study must preserve train/calibration/stream/evaluation separation at verified deduplication-defined cluster level (`OD-07`, `OD-10`, `OD-18`, owner-approved 28 December 2026); deduplication does not guarantee removal of all same-specimen or batch correlation.

## 7. Definition of project success

Project success means a scientifically valid, reproducible study—not necessarily a positive result for Arm D. A successful research outcome requires:

- the mechanism is adequately exposed or its failure to be exposed is explicitly diagnosed;
- the baseline and numerical parity checks pass;
- evaluation is held out and not used for tuning;
- reviewer errors and actual admission events are fully logged;
- the primary analysis and uncertainty are predeclared;
- results distinguish the operational policy effect from controlled mechanistic comparisons;
- limitations and negative findings are reported honestly.

## 8. Current authorization

This charter authorizes preparation, reconciliation, and review of documentation only. Initial documentation publication to GitHub (`https://github.com/divyd162-debug/adaptivevision`, commit `38bd567df03803084d0e92fcf3944e05a86ce8f8`) is complete. It does **not** freeze the protocol and does **not** authorize code implementation, dataset download, environment installation, or experiment execution. A later explicit owner authorization is required after protocol freeze.
