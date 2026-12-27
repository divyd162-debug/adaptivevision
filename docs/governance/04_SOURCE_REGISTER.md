# Source Register

**Access date for web sources:** 28 December 2026. Verify links and versions again at protocol freeze.

| ID | Source | Supports | Limitations / notes |
|---|---|---|---|
| SRC-01 | [VisA — AWS Registry of Open Data](https://registry.opendata.aws/visa/) | Public dataset totals (10,821 images, 12 classes, normal/anomaly counts), image/pixel annotations, listed CC BY 4.0, official Spot-Diff documentation | Does not establish deduplicated cluster counts for this project; inspect actual archive and license notice |
| SRC-02 | [Official PatchCore repository](https://github.com/amazon-science/patchcore-inspection) | Upstream reference implementation | Pin full commit SHA and source hashes locally; `main` is mutable |
| SRC-03 | [PatchCore `common.py`](https://github.com/amazon-science/patchcore-inspection/blob/main/src/patchcore/common.py) | Nearest-neighbour interface, FAISS import and distance path | Current branch view; pin commit for reproducibility |
| SRC-04 | [PatchCore `patchcore.py`](https://github.com/amazon-science/patchcore-inspection/blob/main/src/patchcore/patchcore.py) | Patch maker, feature processing and model assembly | Verify exact code at pinned commit |
| SRC-05 | [Abbas et al. (2026), arXiv:2608.17775](https://arxiv.org/abs/2608.17775) | Related human-in-the-loop PatchCore memory correction and novelty-gated insertion | arXiv preprint/version; compare exact methods and claims in paper before final novelty statement |
| SRC-06 | [PyTorch 2.16 release blog](https://pytorch.org/blog/pytorch-2-16-release-blog/) | Official 17 Dec 2026 release and high-level features | Does not prove suitability of this project on user's M2/OS |
| SRC-07 | [PyTorch release list](https://github.com/pytorch/pytorch/releases) | Release tag/version provenance | Pin exact versions used in environment |
| SRC-08 | [VisA Spot-Diff documentation/repository](https://github.com/amazon-research/spot-diff) | Official project documentation associated with VisA | Verify archive layout, splits, labels and terms from retrieved artifacts |
| SRC-09 | [PatchCore paper](https://arxiv.org/abs/2106.08265) | Original PatchCore method | Distinguish paper from code behaviour and project-specific changes |

| SRC-10 | [Abbas et al. full HTML methodology](https://arxiv.org/html/2608.17775) | Exact 30-round standard setting, 10/20-image cold start with 90-round budget, 78/156 initial patches, ground-truth error pool, simulated perfect feedback, WideResNet-50, 9-NN and ball-tree | Read exact sections and record version; preprint not independent replication |

## Important source discipline

- A website snippet or search result is not sufficient for exact method claims; inspect the paper/source file.
- The official PatchCore GitHub `main` branch may change. Use immutable commit links in final protocol.
- The VisA registry license is for VisA; it does not imply licensing for MVTec, ShiftBench, RoboCook-TAD or any other data.
- The Abbas comparison must include the exact cold-start and standard review budgets as reported in the full paper and be cross-checked against the cited version.
- No local Mac benchmarks or dataset deduplication results are currently available.
