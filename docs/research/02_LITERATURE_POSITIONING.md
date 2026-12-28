# Literature Positioning and Novelty Boundaries

**Status:** S0 updated synthesis (28 December 2026). Full bibliographic versions, DOIs, and honest verification-status notes live in [`docs/governance/04_SOURCE_REGISTER.md`](../governance/04_SOURCE_REGISTER.md). Targeted searches were run without Elicit (quota exhausted). Do **not** describe any source as `full-PDF verified` unless its complete PDF was obtained and inspected.

## 1. What is already established in prior work

Human-guided PatchCore correction, novelty-gated insertion, cross-image patch support, online anomaly adaptation, and noisy-training-data filtering are **all already represented in prior work**:

- **PatchCore baseline:** Roth et al. (2021/2022, `arXiv:2106.08265v2`, CVPR 2022; [`amazon-science/patchcore-inspection`](https://github.com/amazon-science/patchcore-inspection)).
- **Human-in-the-loop PatchCore memory correction & novelty gating:** Abbas, Abbas & Adhikari (2026), *Training-Free Human-in-the-Loop Anomaly Detection via Memory Bank Correction* (`arXiv:2608.17775v1`, 18 Aug 2026; **arXiv HTML accessible and checked; PDF not accessible in independent review — not full-PDF verified**). Studies 30-round standard HITL and 10/20-sample cold-start (90-round budget, 78/156 patches), WRN50 stages 2+3 (`1,536-D`), 1% coreset, `N_max=12,000`, mean-of-9 Euclidean ball-tree distance, ground-truth error pool, and perfect simulated feedback (explicitly leaving live expert mislabelling to future work).
- **Cross-image support gating & near-defect normal patches (two separate papers — never merge!):**
  - **CLEANCON** — Chae, Wang & Qin (2026), *What Memory Composition Does Not Tell Us About Anomaly Detection* (`arXiv:2608.23295v1`, 24 Aug 2026; **primary PDF opened; relevant method/result sections checked**). Out-of-bag cross-image support gating under offline sparse training contamination on MVTec AD and VisA; finds lowest memory contamination does not maximize Pixel AP.
  - **BoundarySupport** — Chae, Wang & Qin (2026), *What Remains Normal? Clean Images Miss Useful Near-Defect Normal Patches for Anomaly Detection* (`arXiv:2608.23299v2`, v1 24 Aug 2026, v2 18 Sep 2026; **primary PDF opened; relevant method/result sections checked**). Shows clean images omit useful near-defect normal context patches — directly relevant caveat for AdaptiveVision's `OD-12` off-mask spatial proxies.
- **Cross-image patch channels & online TTL adaptation:**
  - **InReaCh** — McIntosh & Branzan Albu (ICCV 2023, pp. 6262–6272, `DOI: 10.1109/iccv51070.2023.00578`; Crossref metadata verified, CVF page returned HTTP 403, not full-PDF verified). Offline cross-realization nominal channels under uncurated contamination.
  - **Online-InReaCh** — McIntosh & Branzan Albu (ECCV 2024, Springer LNCS, pp. 428–445, `DOI: 10.1007/978-3-031-73030-6_24`; Crossref metadata verified, not full-PDF verified). Unsupervised online streaming nominal patch adaptation with cross-realization association and TTL purging.
- **Noisy-training-data filtering & memory-robust AD:**
  - **SoftPatch** — NeurIPS 2022 (`DOI: 10.52202/068431-1123`, 8 authors; note `Qiang Nie` vs PDF title-page `Qian Nie` discrepancy recorded for visual check) and separate arXiv record `arXiv:2403.14233v1` (9 authors, 21 Mar 2024 — do not merge!). Crossref & arXiv API metadata verified; not full-PDF verified.
  - **SoftPatch+** — Wang et al., *Pattern Recognition* Vol. 161, Article 111295, May 2025 (`DOI: 10.1016/j.patcog.2024.111295`; `arXiv:2412.20870v2`). Crossref & arXiv API metadata verified; not full-PDF verified.
  - **MeDS** — Safarov et al. (2026), *Memory-Distilled Selection for Noise-Robust Anomaly Detection*, ICML 2026, *PMLR* Vol. 306, pp. 106818–106844 (`arXiv:2605.26676v1`; **arXiv HTML and PMLR publisher metadata verified; PDF not successfully opened in independent review — not full-PDF verified**). Training-based subsampled memory distillation for offline unknown noise ratios.
  - **FUN-AD** — Im, Son & Hong, WACV 2025, pp. 9447–9456 (`DOI: 10.1109/WACV61041.2025.00915`; `arXiv:2411.16110v1`). Crossref & arXiv API metadata verified; not full-PDF verified.
- **Online adaptation & dual-memory AD (adjacent, distinct mechanisms):**
  - **Artola et al. (2025)** — *Adaptive Unsupervised Anomaly Detection in Variable Environment by Online Expectation Maximization*, *SIAM J. Imaging Sci.* 18(3), pp. 1601–1631 (`DOI: 10.1137/24M168492X`; **publisher/Crossref metadata and abstract verified; full text access-restricted — not full-PDF verified**). Distinct from diffusion **GLAD** (`arXiv:2406.07487v3`, ECCV 2024).
  - **FOADS** — Wei et al., *Knowledge-Based Systems* Vol. 300, Art. 112168, Sep 2024 (`DOI: 10.1016/j.knosys.2024.112168`; `arXiv:2403.18201v2`, v2 updated 29 Jul 2025). Crossref & arXiv API metadata verified; not full-PDF verified.
  - **LeMO** — Gao et al., `arXiv:2305.15652v1` (25 May 2023). arXiv API metadata verified; not full-PDF verified.
  - **DMAD** — Hu et al., `arXiv:2403.12362v1` (19 Mar 2024). Semi-supervised dual normal/abnormal memory bank; arXiv API metadata verified; not full-PDF verified.

Therefore, AdaptiveVision must **never** claim novelty or "first-ever" status for:
- human-in-the-loop PatchCore memory correction or training-free memory-bank expansion;
- novelty-gated insertion or small initial/cold-start memory banks;
- cross-image patch corroboration/support filtering;
- online anomaly adaptation or TTL memory management;
- noisy-training-data filtering or showing that contamination fraction alone does not order localization metrics.

## 2. Narrow novelty statement

> AdaptiveVision empirically studies defect-to-normal reviewer mislabelling under an observable alarm-driven FIFO review process for a frozen PatchCore memory and evaluates whether patch-level quarantine with corroboration across distinct deduplication-defined source clusters changes the trade-off between harmful memory admission and legitimate adaptation.

This study **simulates** asymmetric reviewer errors and does **not** establish real-world reviewer error rates, does **not** guarantee prevention of false promotion under recurring defects, and does **not** prove physical-specimen or statistical independence of deduplication-defined clusters.

## 3. Targeted S0 search notes (completed 28 December 2026, without Elicit)

Targeted web/arXiv searches covered:
1. **Observable alarm-driven noisy human feedback in anomaly detection:** surfaced general HITL/active-learning framing (e.g., time-series **HILAD**, `arXiv:2405.03234v4`, non-image domain — added as `SRC-25` background screening candidate) and reinforced that Abbas et al. (2026, `arXiv:2608.17775v1`) remains the closest PatchCore HITL comparator (using a GT error pool and perfect simulated feedback rather than an observable alarm-driven noisy FIFO queue).
2. **PatchCore / memory-bank poisoning & label noise:** surfaced **Sequential PatchCore** (Mao et al., 2025, `arXiv:2501.09579v1` — added as `SRC-24` screening candidate; not full-PDF verified) alongside SoftPatch/SoftPatch+/CLEANCON/MeDS/FUN-AD. No peer-reviewed empirical benchmark specifically matching AdaptiveVision's exact observable-alarm FIFO asymmetric D→N + patch-level quarantine protocol was found in this targeted pass, though absence in a targeted search is **not** proof of non-existence.
3. **Industrial inspection deferral / two-hit review:** surfaced operational multi-zone deferral (auto-pass / auto-reject / human-review borderline) and multi-frame/multi-model corroboration workflows as conceptual engineering parallels, without establishing a direct algorithmic match to AdaptiveVision's PatchCore quarantine protocol.

Remaining pre-`S14` check: obtain full texts where accessible (especially Abbas, MeDS, Online-InReaCh, InReaCh, SoftPatch/+, FOADS, LeMO, FUN-AD, Sequential PatchCore, and any newer versions of arXiv preprints) before citing exact quantitative tables in the final manuscript.

## 4. Literature evidence rules

- Prefer primary papers, official repositories, and Crossref/PMLR/arXiv API metadata.
- Record arXiv version and publication status; a preprint is not peer-reviewed.
- Never claim `full-PDF verified` without inspecting the complete PDF.
- Never infer dataset, weight, or repository licensing from the existence of a paper or repository.
- Distinguish prior authors' reported claims from AdaptiveVision's independently reproduced measurements.
- Other background items (`TTT4AS`, `UCAD`, `IUF`, `ShiftBench`, `AnomalyDINO`, `Dinomaly`, `EfficientAD`, `MVTec AD`/`AD2`, `Real-IAD`) remain outside mandatory dependencies; `RoboCook-TAD` remains excluded due to unverified public archive/terms.
