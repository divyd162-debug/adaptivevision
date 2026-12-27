# Literature Positioning and Novelty Boundaries

**Status:** Provisional synthesis; targeted final search still required.

## 1. What is already established

PatchCore is a memory-based industrial anomaly detection method that compares local feature embeddings against a representative normal memory bank. The official implementation is maintained at [amazon-science/patchcore-inspection](https://github.com/amazon-science/patchcore-inspection). The project must pin an exact commit before reproducing implementation details.

Abbas et al. (2026), *Training-Free Human-in-the-Loop Anomaly Detection via Memory Bank Correction* ([arXiv:2608.17775](https://arxiv.org/abs/2608.17775)), already study training-free human-guided PatchCore memory correction, novelty-gated insertion, cold-start banks and held-out evaluation. Their paper's standard full-bank experiment and cold-start setting use different correction budgets. Their standard HITL experiment runs 30 correction rounds; their cold-start experiments use 10/20 training normals and extend the budget to 90 rounds (the paper reports 78 initial patches for k=10 and 156 for k=20). Their error pool is explicitly formed from ground-truth labels versus model predictions, and the human feedback is simulated; the paper states that live expert mislabelling remains future work. Their baseline uses a frozen WideResNet-50, features from stages 2 and 3, and a mean of nine Euclidean nearest-neighbour distances per patch, with a ball-tree index. This differs from AdaptiveVision's intended WideResNet50-2 / AN-1 / squared-L2 setup. [Paper methodology](https://arxiv.org/html/2608.17775). These distinctions must be checked against the exact paper version during final literature reconciliation.

Therefore, AdaptiveVision must not claim novelty for:

- human-in-the-loop PatchCore memory correction as a general idea;
- training-free memory-bank expansion;
- novelty-gated insertion in isolation;
- small initial memory banks/cold start as a general setting;
- alarm queues or reviewer simulation in isolation without checking adjacent literature.

## 2. Proposed empirical difference

The proposed study focuses on defect-to-normal reviewer errors under a strictly observable alarm-driven FIFO queue, with no ground-truth-based queue selection. It measures whether such errors cause defective patch patterns to enter nominal memory, and evaluates a deterministic patch-level quarantine safeguard requiring corroboration across distinct deduplication-defined source clusters (a stricter corroboration requirement, **not** statistical independence or a guarantee against false promotion) against ungated and novelty-gated immediate admission.

This is a proposed empirical distinction, not a verified first-ever contribution. The claim must be tested against literature on noisy labels, online adaptation, memory poisoning, continual anomaly detection, active learning and human-in-the-loop inspection.

## 3. Required targeted search before final freeze

Search and document directly relevant work in:

- noisy and mistaken human feedback in anomaly detection;
- online/continual industrial anomaly detection with memory-bank update;
- contamination and poisoning of nominal memory/reference sets;
- robust memory admission, sample quarantine and corroboration;
- active-learning/query policies under observable detector outputs;
- PatchCore variants using dynamic or corrected memory banks;
- industrial anomaly detection under distribution shift.

For every close paper, record its setting, feedback source, whether the query pool uses ground truth, reviewer noise model, update rule, benchmark, backbone, memory policy, metrics, code availability and exact published date/version.

## 4. Related work already identified in project research

Earlier review discussions included DMAD, SoftPatch, InReaCh, Online-InReaCh, Online-GLAD, CleanCon, ShiftBench, MeDS, TTT4AS, UCAD, IUF, EfficientAD, AnomalyDINO, Dinomaly, MVTec AD/AD2, VisA and Real-IAD. The relevance and bibliographic details of each must be rechecked against primary papers before inclusion in a formal related-work section. A prior report also raised RoboCook-TAD, but no public dataset archive and usage terms were verified; it remains excluded from mandatory dependencies.

## 5. Safe novelty statement

A defensible current statement is:

> AdaptiveVision empirically studies false-normal reviewer feedback under an observable alarm-driven review queue for a frozen PatchCore memory and evaluates whether patch-level quarantine requiring corroboration across distinct deduplication-defined source clusters changes the trade-off between harmful memory admission and legitimate adaptation. This does not eliminate all same-specimen or batch correlation and does not guarantee prevention of false promotion under recurring defects.

Do not write “first”, “novel method”, “unexplored” or “state of the art” without a targeted evidence-backed review.

## 6. Literature evidence rules

- Prefer primary papers, official repositories and official dataset pages.
- Record arXiv version and publication status; a preprint is not automatically peer-reviewed.
- A paper's statement that data/code are released does not prove a working public download or license.
- Do not transfer the paper's software or dataset license to third-party datasets without checking the actual license.
- Cite all claims about prior methods and distinguish reported claims from independently reproduced findings.
