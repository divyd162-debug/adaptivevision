# Dataset Acquisition, Integrity, Deduplication and Split Protocol

**Status:** Pre-data protocol (`protocol-v0.9-pre-data` published signed tag; **not yet frozen**). `S2` rights, official source metadata, external `DATA_ROOT` plan, and `OD-20` exclusion are completed (**28 December 2026**; zero datasets or model weights downloaded). `S3` local inventory/audit and `S4` partition locking have not yet run. Owner-approved decisions (`OD-06`, `OD-07`, `OD-10`, `OD-18`, `OD-20`) are incorporated; `OD-08`, `OD-11`, `OD-19`, and `OD-26` checkpoints/thresholds are **procedure-locked** awaiting `S3` evidence and finalization at `S4` (`protocol-v0.95-split-locked`).

## 1. Dataset source, intended scope, and category-coverage disclosure

Primary dataset: [Visual Anomaly (VisA)](https://registry.opendata.aws/visa/). AWS Open Data lists 10,821 images (9,621 normal, 1,200 anomalous) in 12 categories, with image- and pixel-level annotations and listed CC BY 4.0. These are public archive totals — **never** substitute them for verified post-dedup `N_eff`/`A_eff` counts.

Official Spot-Diff taxonomy groups VisA into 4 complex-structure PCB (`pcb1`–`pcb4`), 4 multiple-instance (`capsules`, `candle`, `macaroni1`, `macaroni2`), and 4 single-instance (`cashew`, `chewinggum`, `fryum`, `pipe_fryum`) categories.

- **Five proposed confirmatory categories:** `pcb4`, `pcb1`, `pcb2`, `capsules`, `candle` (unchanged for this protocol version; `pcb3` provisionally excluded pending reproducible `S3` duplicate audit).
- **Mandatory coverage disclosure:** these five categories cover **3 complex-structure PCB** and **2 multiple-instance** products and provide **zero single-instance category coverage**. All generalization claims must be scoped accordingly. Never silently replace a confirmatory category.
- **Pilot candidate pool (disjoint from confirmatory):** 4 single-instance (`cashew`, `chewinggum`, `fryum`, `pipe_fryum`) and 2 multiple-instance (`macaroni1`, `macaroni2`). **No pilot category names are selected in S0**; selection occurs at `S4` under the counts-only Option P-1 procedure (§6.4).

**MVTec AD is excluded from this protocol version (`OD-20`, owner-approved/closed 28 December 2026).** It is optional rather than part of the primary VisA study, its [official dataset page](https://www.mvtec.com/research-teaching/datasets/mvtec-ad) states **CC BY-NC-SA 4.0** and explicitly prohibits commercial use, and its download flow is form-gated. Reintroducing MVTec AD requires a controlled protocol amendment. MVTec AD2, ShiftBench, and RoboCook-TAD remain excluded from mandatory dependencies.

## 2. Acquisition plan, rights, and external `DATA_ROOT` contract (`S2` — download separately gated)

**No dataset or model-weight download is authorized in `S2`.** This section documents the verified public source metadata, licence obligations, evidence limitations, storage layout, and acquisition preflight required before any later separately authorized download.

### 2.1 Official VisA sources and metadata verification (28 December 2026)

| Field | Verified public metadata | Verification surface / notes |
|---|---|---|
| AWS Open Data registry | <https://registry.opendata.aws/visa/> | `HTTP/2 200` checked 28 Dec 2026 |
| S3 bucket / object key | `amazon-visual-anomaly` / `VisA_20220922.tar` | Registry page & Spot-Diff README |
| Region / ARN | `us-west-2` / `arn:aws:s3:::amazon-visual-anomaly/VisA_20220922.tar` | Registry states AWS CLI access without an AWS account (`--no-sign-request`) |
| Update frequency | `"Not updated"` | Registry page text |
| Archive totals | 10,821 images (9,621 normal, 1,200 anomalous), 12 classes in 3 domains, image- & pixel-level annotations | **Public archive totals only — never substitute for post-dedup `N_eff`/`A_eff` counts** |
| Official Spot-Diff repository | <https://github.com/amazon-research/spot-diff> → <https://github.com/amazon-science/spot-diff> | `HTTP/2 301` redirect to `amazon-science/spot-diff` (`HTTP/2 200`) verified 28 Dec 2026 |
| Direct archive URL | `https://amazon-visual-anomaly.s3.us-west-2.amazonaws.com/VisA_20220922.tar` | Documented in Spot-Diff README (**not** fetched in `S2`) |
| Documented archive layout | `<category>/Data/Images/{Normal,Anomaly}`, `<category>/Data/Masks/Anomaly`, `<category>/image_anno.csv` | Spot-Diff README states normal-image masks are not stored to save space (note: README tree shows `image_anno.csv` while prose says `image_annot.csv`; verify exact filename in `S3`) |
| Canonical citation | Zou, Yang, Jongheon Jeong, Latha Pemula, Dongqing Zhang, and Onkar Dabeer. *"SPot-the-Difference Self-Supervised Pre-training for Anomaly Detection and Segmentation."* `arXiv:2207.14315` (2022). | Spot-Diff README BibTeX (`ECCV 2022`) |
| S3 metadata-only `HEAD` | `aws s3api head-object --bucket amazon-visual-anomaly --key VisA_20220922.tar --region us-west-2 --no-sign-request` | **Not executed: AWS CLI is unavailable locally**; no tool was installed, no `GET` request was issued, and no alternate download or mirror was attempted |

### 2.2 CC BY 4.0 licence, attribution obligations, and evidence limitations

- **Licence URLs verified (`HTTP/2 200`, 28 Dec 2026):** [CC BY 4.0 deed](https://creativecommons.org/licenses/by/4.0/) and [CC BY 4.0 legal code](https://creativecommons.org/licenses/by/4.0/legalcode). Both the AWS Open Data registry (linking to `https://creativecommons.org/licenses/by/4.0/`) and the Spot-Diff README (`"The data is released under the CC BY 4.0 license."`) state **CC BY 4.0**.
- **Obligations:** CC BY 4.0 permits sharing and adaptation, including commercial use, provided the user gives appropriate credit/attribution, includes a link to the licence, and indicates if changes were made, in a reasonable manner that does **not** suggest licensor endorsement.
- **Licence scope boundary:** VisA's CC BY 4.0 licence applies only to the VisA dataset. Do **not** infer that it covers Spot-Diff repository code (whose GitHub top-level `LICENSE` metadata reports **`Apache-2.0`**), PatchCore code, pretrained model weights, or any unrelated dataset.
- **Evidence limitations (honest pre-retrieval disclosure):**
  - Because the archive has **not** been downloaded, its internal `LICENSE`, README, and any additional notices inside `VisA_20220922.tar` have **not** been inspected.
  - Neither the cited registry page nor the Spot-Diff README publishes a verified archive **SHA-256** checksum or a reliable archive **byte-size** figure. **Neither value is invented here; both remain pending metadata/retrieval verification.**
  - An S3 `ETag` (if returned by a future metadata-only `HEAD`) is **opaque metadata** and must **never** be treated as a SHA-256 checksum.

### 2.3 External `DATA_ROOT` storage contract and planned layout

`DATA_ROOT` is an environment-supplied **absolute directory strictly outside the Git worktree**, configured only at the later authorized acquisition step:

- **Fail-closed resolution:** no default path may point inside the repository. Future acquisition tools must fail closed if `DATA_ROOT` is unset, empty, relative, unreadable, or resolves (after symlink/canonical resolution) inside the Git worktree.
- **Privacy & host-hygiene rules:** never hard-code the user's home directory or personal absolute paths in tracked files. Do not create `$DATA_ROOT`, edit shell profiles, export persistent environment variables, or alter filesystem permissions during `S2`. Do not inspect or delete unrelated user files.
- **Storage location status:** `$DATA_ROOT` may reside on the internal APFS volume or a separately mounted storage device; **the actual location is not selected in `S2`** and remains unresolved for the later acquisition gate.

Planned layout (archive retained separately from extracted files):

```text
$DATA_ROOT/
└── visa/
    ├── source/
    │   └── VisA_20220922.tar      # Immutable original downloaded archive (never modified)
    ├── extracted/
    │   └── VisA/                  # Extracted archive tree (read-only input to S3)
    ├── manifests/
    │   └── source_manifest.json   # Provenance, checksums, S3 metadata, notice inspection
    ├── audit/                     # S3/S4 inventory, dedup, adjudication, and split records
    └── scratch/                   # Disposable temporary extraction/sort/audit work files
```

- `source/`: retains the unmodified official archive for reproducibility and re-hashing.
- `extracted/`: contains the extracted `VisA/` directory tree, kept separate from `source/` so extraction issues never overwrite the original tarball.
- `manifests/`: stores `source_manifest.json` and future signed provenance records.
- `audit/`: holds local `S3`–`S4` inventory, duplicate-audit, and adjudication outputs kept outside Git.
- `scratch/`: isolates disposable temporary files (never mixed with `source/`, `extracted/`, or Git).

### 2.4 Future `source_manifest.json` required fields

Once an authorized download runs, `$DATA_ROOT/visa/manifests/source_manifest.json` must record:

- Dataset identifier and canonical citation (`Zou et al., arXiv:2207.14315 (2022)`).
- Registry URL, documentation URL (noting `amazon-research` → `amazon-science` redirect), and canonical archive URL.
- S3 bucket (`amazon-visual-anomaly`), object key (`VisA_20220922.tar`), region (`us-west-2`), and ARN.
- Metadata retrieval timestamp in UTC.
- S3 `ContentLength`, `LastModified`, opaque `ETag`, and server-provided checksum fields if actually returned (null/absent otherwise — never fabricated).
- Locally computed archive **SHA-256** after authorized download.
- Licence identifier (`CC BY 4.0`), licence URI (`https://creativecommons.org/licenses/by/4.0/`), evidence URLs, and the recorded result of inspecting internal licence/README/notice files inside the archive.
- Extraction file count and integrity-audit status after authorized retrieval.

### 2.5 Read-only free-space snapshot and acquisition preflight

Read-only measurement on the repository volume at `2026-12-28T17:26:45Z` (`df -k .`; `/dev/disk3s1`, mounted on `/System/Volumes/Data`):

- **Total capacity:** `245,107,195,904` B (`245.107` decimal GB / `228.274` GiB).
- **Used:** `128,768,253,952` B (`128.768` decimal GB / `119.925` GiB).
- **Available:** `85,424,611,328` B (`85.425` decimal GB / `79.558` GiB; APFS `61%` capacity).
- **Comparison to historical S1 snapshot:** S1 measured `87.702` decimal GB (`81.679` GiB) available at `2026-12-28T16:38:52Z` (prior to creating `.venv` / building `CPython 3.12.16`). The current reading is **`-2.277` decimal GB** lower and reflects a separate point-in-time snapshot, **not** an archive-size estimate.

**Limitations and unchanged gates:**

- This measurement does **not** prove that the future archive + extraction + audit/scratch + feature-cache workload will fit, because VisA archive bytes, extracted size, and real FP32 cache bytes are unmeasured, and the actual `DATA_ROOT` volume is **not yet selected**.
- Existing S1/S6 free-space gates remain **unchanged** (`<25 GB` decimal hard stop; `25–54 GB` decimal one-category-at-a-time mode; `>=55 GB` decimal coexistence considered only after actual cache measurement and reserve check — see [`01_HARDWARE_AND_ENVIRONMENT.md`](../validation/01_HARDWARE_AND_ENVIRONMENT.md)). No new numerical thresholds are invented here.
- The future **download gate** must re-measure free space on the actual selected `DATA_ROOT` volume and account jointly for archive bytes, extraction space, audit/scratch space, and the later one-category feature-cache requirement.

### 2.6 Legal and repository hygiene gates

- Download only from the official documented source (`SRC-01`/`SRC-08`) after **explicit separate download authorization**.
- Preserve dataset attribution, citation, licence link, and modification notices in outputs.
- Never commit the dataset, derived images, masks, descriptors, embeddings, feature caches, model weights, or temporary Pixel AP files to GitHub.
- Confirm internal archive licence/notice files before any redistribution or derived artifact sharing.

## 3. Raw inventory (`S3`, Process A)

Create a machine-readable inventory with one row per image/mask pair:

- category, relative POSIX image path, and relative POSIX mask path;
- ground-truth class and subtype label (explicitly flagging multi-label defect rows if present in the CSV);
- file size and raw byte SHA-256;
- decoded RGB SHA-256 (deterministic decode/orientation);
- image width, height, channel/mode information;
- image/mask pairing status;
- EXIF orientation and color-profile metadata;
- mask positive-pixel count and dimensions;
- decode errors, alpha flags, unsupported modes, and anomalies.

Do not assume directory names, filename patterns, or label schemas without inspecting the retrieved archive.

## 4. Duplicate detection and clustering procedure (`OD-07`, `OD-18`, `OD-26`)

Exact byte/RGB deduplication is deterministic; near-duplicate grouping follows the **procedure-locked `OD-26` specification** (companion to owner-approved `OD-18`). **No unvalidated numeric similarity threshold is invented in S0.** Exact descriptor model/checkpoint/hash, calibrated similarity bands, and manual adjudication evidence must be recorded in `S3` before `S4` partition assignment.

1. **Exact file duplicate (Process A):** SHA-256 of original bytes.
2. **Decoded-pixel duplicate (Process A):** deterministic decode/orientation policy and SHA-256 of canonical decoded pixel array.
3. **Perceptual retrieval (Process A):** pHash/dHash candidate retrieval with logged scores.
4. **Independent global-descriptor pass (`Process B-dup`, `S3`):** must be **independent of the PatchCore detector feature/memory pipeline** (no dependence on `S4` splits, `S5` upstream commit, or `S6` `layer2+layer3` extraction). Pin an exact pretrained global descriptor model/checkpoint and SHA-256 before `S3` runs. Discard disposable descriptor arrays after `S4` manifests are signed.
5. **Label-blind similarity-band calibration (`S3`):** calibrate candidate similarity bands (auto-merge, manual-adjudication, auto-reject) using a label-blind duplicate-adjudication sample stratified across similarity deciles — **never** detector scores or Eval performance.
6. **Residual verification & manual adjudication:** inspect aligned difference/residual images, visual evidence (contact sheets), and local structure to separate **same-specimen views** (shifted pose/lighting/crop of one physical item) from **different physical products sharing a template** (e.g., distinct PCBs of the same layout — must not be over-merged). Record raw similarity, aligned residuals, visual evidence, reviewer ID, manual decision, and rationale.
7. **Explicit `must-link` / `cannot-link` decisions:** every adjudicated pair records an explicit verdict:
   - **`cannot-link`:** hard constraint; **cannot be merged** under any circumstance.
   - **`must-link`:** verified same-specimen/duplicate pair. If a `must-link` pair conflicts with the complete-linkage diameter constraint or produces contradictory/transitive evidence with a `cannot-link` pair, **escalate and record** a manual adjudication conflict record for owner resolution before `S4` signing — **never** automatically override or silently expand the diameter threshold.
8. **Deterministic complete-linkage clustering (`OD-18`, `OD-26`):** initialize singleton clusters sorted ascending by `image_id`. Merge cluster pair `(A, B)` **only** when every cross-cluster pair `(a in A, b in B)` satisfies the complete-linkage diameter constraint and zero `cannot-link` constraints are violated. Select the eligible merge with the **smallest complete-linkage distance first**, breaking exact ties deterministically by the minimum canonical image IDs `(min_image_id(A), min_image_id(B))` with `min_image_id(A) < min_image_id(B)`.
9. **Cross-label exclusion:** if a verified duplicate cluster contains both normal and anomaly labels, **exclude the entire cluster from all modelling partitions** (Fit, Cal, Stream, Eval, Reserve) and report all member paths and labels. Never silently relabel. Cross-subtype duplicate anomalies must be manually adjudicated rather than silently picking one subtype.
10. **Canonical representative (`OD-07`, owner-approved 28 Dec 2026):** retain one canonical representative per verified duplicate cluster in modelling partitions, chosen as the **lexicographically smallest POSIX relative path**. Retain all excluded members permanently in the audit manifest.

Deduplication produces **deduplication-defined source clusters** — it does **not** prove physical-specimen independence or statistical independence (pose/lighting-shifted repeats or correlated batch variation may remain separate clusters).

### 4.1 `S3` newly pinned parameters (`pHash`/`dHash`, `Process B-dup`) and open alignment/residual gap

*(Recorded in `S3` without modifying the published `protocol-v0.9-pre-data` tag. Exact similarity bands, manual `must-link`/`cannot-link` adjudication, and `OD-18`/`OD-26` complete-linkage clustering remain **pending human adjudication**.)*

- **Perceptual retrieval (`Process A`, S1 `.venv`: `numpy==2.5.5`, `pillow==12.3.0`, `scipy==1.18.1`):**
  - `dHash` (64-bit): `exif_transpose -> L -> resize((9, 8), LANCZOS) -> arr[:, 1:] > arr[:, :-1] -> packbits(big)`.
  - `pHash` (64-bit): `exif_transpose -> L -> resize((32, 32), LANCZOS) -> float64 scipy.fft.dctn(type=2, norm="ortho")[:8, :8] -> > median(63 AC coeffs excl DC) -> packbits(big)`.
  - Metric: Hamming distance (`0..64`); exploratory retrieval band `min(dHash, pHash) <= 10` (diagnostic only — **not** an auto-merge threshold; shared-template collapse confirmed on `candle` with `499,759 / 604,450` pairs at Hamming `0`).
- **Independent global descriptor pass (`Process B-dup`, `OD-26`, isolated `.runtime/bdup-venv` locked in [`requirements-bdup.lock`](../../requirements-bdup.lock)):**
  - Model & licence: `facebook/dinov2-small` (`SRC-28`), immutable HF revision `ed25f3a31f01632728cabb09d1542f84ab7b0056`, **`Apache-2.0`** (verified on HF model card/README and `facebookresearch/dinov2` SPDX). Selected over `timm/vit_small_patch14_dinov2.lvd142m`, whose `config.json` still listed `cc-by-nc-4.0`.
  - Weights (stored outside Git): `model.safetensors`, `88,249,960` B, SHA-256 `ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1` (matches HF LFS blob SHA-256); `config.json` (`547` B, `1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d`); `preprocessor_config.json` (`436` B, `14e780d86fa1861f8751f868d7f45425b5feb55c38ca26f152ca5097ab30f828`).
  - Runtime: `CPython 3.12.16`, `torch==2.16.0`, `transformers==5.27.1`, `safetensors==0.8.0`, `numpy==2.5.5`, `pillow==12.3.0` (`41` non-`pip` packages hash-pinned in `requirements-bdup.lock`; S1 `.venv` untouched; zero FAISS).
  - Extraction spec: offline `local_files_only=True`, `exif_transpose`, official `BitImageProcessor` (`shortest_edge=256`, `BICUBIC` resample=3, center crop `224×224`, rescale `1/255`, ImageNet mean/std), `last_hidden_state[:, 0, :]` (`CLS` token, `384-D` FP32), L2 unit normalization `v / max(||v||_2, 1e-12)`, cosine similarity (distance = `1 - cosine`).
  - Device & parity: `mps` (`batch_size=16`, `torch.inference_mode()`), 12-image CPU-vs-MPS parity `rel_frobenius = 3.56e-06`, `max_per_row_rel_l2 = 4.95e-06`, `max_abs = 9.82e-07`, `max_cosine_gap = 1.19e-07`, `mps_repeat_max_abs = 0.0`; throughput `41.1 img/s` (`263.4s` extraction). Descriptor array `(10821, 384)` `float32` (`16,621,184` B, disposable after `S4`).
- **Alignment/residual specification (resolved post-`S0` by `OD-29`, 29 Dec 2026 — see §4.2):** §4 step 6's *"aligned difference/residual images"* requirement is operationalized conservatively as an **identity-grid residual (no geometric registration)**. Raw blind `v2` sheets (`adjudication_v2_blind/`) remain preserved untouched (`aligned_residual_checked: false`); blind `v3` (`adjudication_v3_identity_residual/`) adds lossless native-resolution identity-grid residual PNGs computed from canonical original RGB source images.

### 4.2 `OD-29`: Identity-grid residual specification (no geometric registration)

*(Procedure decision recorded 29 Dec 2026 under the owner's standing delegated protocol authority. The published `protocol-v0.9-pre-data` tag is unchanged; this detail was not present in the original `S0` protocol. `OD-26` remains open for similarity-band calibration, human adjudication, conflict handling, and complete-linkage clustering.)*

**Rationale:** The adjudication task distinguishes same-specimen views from different physical products sharing a common industrial template. Geometric registration can suppress or distort the differences needed to detect that distinction; a conservative identity-grid residual avoids that risk.

**Exact method:**

1. Decode each **original source image** using the canonical Process A orientation/RGB convention (`PIL.ImageOps.exif_transpose`, native RGB — never compressed reviewer JPEGs).
2. Retain native source dimensions and native pixel coordinate systems.
3. Require identical width and height (`W_A == W_B` and `H_A == H_B`).
4. Use only the identity transform `T(x, y) = (x, y)`.
5. Do **not** apply translation, rotation, scale, affine or perspective transforms, optical flow, feature-based registration, resizing, cropping, padding, or image warping.
6. Compute each grayscale residual pixel from the original RGB channels (using signed integer arithmetic before `abs` to prevent `uint8` wraparound):
   - `sumdiff = abs(A_R - B_R) + abs(A_G - B_G) + abs(A_B - B_B)` (range `[0, 765]`)
   - `R(x, y) = (sumdiff + 1) // 3` (nearest-integer mean absolute RGB channel difference, range `[0, 255]`)
7. Save the residual as a lossless 8-bit grayscale PNG (`mode="L"`) at native `(W, H)` with zero EXIF/ICC/comment metadata.
8. Render using fixed linear black-to-white mapping over `[0, 255]`. No per-image contrast stretching, histogram equalization, percentile scaling, or colormap.
9. Retain raw A/B images as primary evidence. The residual is a **supplementary diagnostic only** — not a similarity score, specimen-identity verdict, or automatic merge signal.
10. If geometry differs (`(W_A, H_A) != (W_B, H_B)`), do **not** resize or fabricate a residual; mark it unavailable and report the `pair_id`. The reviewer may still inspect the raw pair and choose `uncertain`.

**Reviewer semantics (`aligned_residual_checked`):**

- Key retained for schema compatibility: `false` means the reviewer has **not** inspected the residual panel; `true` means the reviewer personally inspected the **identity-grid** residual panel. It does **not** claim geometric/content registration was performed.
- Reviewer instructions must state that identity-grid residuals can look **large for shifted same-specimen views** and **small for distinct products sharing a template**. Neither condition decides the verdict alone.

## 5. Stable cluster identity and deterministic ordering (`OD-10`)

For each cluster:

- Sort all member POSIX relative paths (UTF-8, forward slashes).
- Canonically serialize `{category, members}` using UTF-8 JSON, sorted keys, compact separators `(",", ":")`, `ensure_ascii=True`.
- `cluster_id = SHA256(canonical_payload).hexdigest()`.
- `order_key = SHA256("order_v1|" + str(split_seed) + "|" + cluster_id).hexdigest()`.

Neither hash contains the eventual partition label. Sort clusters by `order_key`. Under **owner-approved `OD-10` (28 December 2026)**, `split_seed = 0` is fixed for all experimental runs so Fit/Cal/Stream/Eval cluster memberships remain fixed and paired Eval cluster resampling (`OD-28`) is preserved. `Fit-20` is the exact first-20 nested prefix of `Fit-40`. Other experimental seeds govern stream order, reviewer draws, and coreset randomness.

For anomalies, stratify by verified defect subtype when metadata is reliable using largest-remainder allocation with deterministic tie-break by canonical subtype string. If `S3` reveals multi-label defect rows, lock the canonical single-key assignment rule (preserving the full multi-label set in metadata) before `S4` manifest signing.

## 6. Allocation rules, continuous anomaly cap (`OD-06`), and pilot Option P-1 (`OD-08`)

All allocation formulas operate strictly on verified post-dedup **deduplication-defined source cluster counts** `N_eff` and `A_eff` — **never** raw archive counts.

### 6.1 Confirmatory Tier A (`pcb1`, `pcb2`, `pcb4`, `candle`)
- Guard: `N_eff >= 140`.
- `Fit = 40` (`Fit-20` prefix); `Cal = min(150, max(100, N_eff - 640))`.
- `G = N_eff - 40 - Cal`.
- `k = min(40, floor(G / 15), anomaly_cap)`.
- `Stream_N = 9k`; `Stream_A = k`; `Eval_N = min(240, G - 9k)`; `Eval_A = A_eff - k`; `Reserve = G - 9k - Eval_N`.

### 6.2 Confirmatory Capsules (`capsules`)
- **Guard (added in S0):** **`N_eff >= 140`** (prevents negative `G`).
- `Fit = 40` (`Fit-20` prefix); `Cal = 100`.
- `G = N_eff - 140`.
- `k = min(30, floor(G / 14), anomaly_cap)`.
- `Stream_N = 9k`; `Stream_A = k`; `Eval_N = min(150, G - 9k)`; `Eval_A = A_eff - k`; `Reserve = G - 9k - Eval_N`.

### 6.3 Continuous anomaly allocation cap (`OD-06`, owner-approved 28 Dec 2026)
Rejecting the old discontinuous `50/51` branch (`17 -> 1`), the continuous rule is:

`anomaly_cap = max(0, A_eff - 50)` for every `A_eff`,

with `k = min(k_max, floor(G / d), anomaly_cap)` (`d = 15` Tier A; `d = 14` Capsules), preserving 50 anomaly clusters for Eval wherever feasible. If `A_eff <= 50`, `k = 0` and the category is flagged insufficient/ineligible rather than silently substituted or shrinking Eval post-hoc.

### 6.4 Pilot allocation and Option P-1 counts-only selection (`OD-08`, procedure-locked 28 Dec 2026)

Select **two** disjoint pilot categories from the six non-confirmatory VisA candidates **at `S4` using `S3` counts only** (`N_eff`, `A_eff`, subtype/multi-label counts, cross-label exclusions, and mask-survival counts). Never substitute raw archive counts for effective counts and never inspect model scores.

- **Single-instance candidates** (`cashew`, `chewinggum`, `fryum`, `pipe_fryum`):
  `Fit = 40` (`Fit-20` prefix); `Cal = 100`; `G = N_eff - 140`; `k = min(30, floor(G / 14), max(0, A_eff - 50))`; `Stream_N = 9k`; `Stream_A = k`; `Eval_N = min(150, G - 9k)`; `Eval_A = A_eff - k`; `Reserve = G - 9k - Eval_N`.
- **Multiple-instance candidates** (`macaroni1`, `macaroni2`):
  Tier A formula: `Fit = 40` (`Fit-20` prefix); `Cal = min(150, max(100, N_eff - 640))`; `G = N_eff - 40 - Cal`; `k = min(40, floor(G / 15), max(0, A_eff - 50))`; `Stream_N = 9k`; `Stream_A = k`; `Eval_N = min(240, G - 9k)`; `Eval_A = A_eff - k`; `Reserve = G - 9k - Eval_N`.
- **Hard eligibility floors (all required):** `N_eff >= 140`, `A_eff > 50`, `k >= 17`, `Eval_N >= 120`, `Eval_A >= 50`, and `Reserve >= 0`.
- **Option P-1 diversity selection rule:** select **1 eligible single-instance** candidate and **1 eligible multiple-instance** candidate. Within each stratum, choose the eligible category maximizing `k`, then `A_eff`, then `N_eff`, breaking ties by **ascending lexical category name**.
- **Fallback / block rule:** if one stratum has zero eligible candidates, choose the top two eligible candidates from the other stratum **only** if both satisfy every hard floor, and explicitly record the lost diversity before `S9`. If fewer than two candidates satisfy all floors, **block the pilot**. Never lower floors or substitute categories after viewing detector results.

### 6.5 Eligibility and lower-precision flags (confirmatory)
Flag deterministically if `N_eff < 140`, `Eval_N < 120`, `Eval_A < 50`, `k <= 16`, `k == 0`, `Reserve < 0`, or any required partition cannot be filled. Record the reason; never substitute categories after observing model results.

## 7. Image and mask preprocessing audit (`OD-11`, `OD-19`, procedure-locked)

**Procedure-locked awaiting `S3` inspection (finalized at `S4`, `protocol-v0.95-split-locked`):**

- **Fail-closed image policy (`OD-19`):** no silent mode conversions, non-opaque alpha compositing, or unsupported-mode coercion. Inspect real VisA image modes, EXIF tags, alpha channels, and dimensions in `S3` before finalizing exceptions and the exact preprocessing manifest at `S4`.
- **Proposed VisA geometry (custom no-padding, distinct from canonical PatchCore/MVTec `256→224` center-crop geometry; MVTec AD itself is excluded under `OD-20`):** apply `PIL.ImageOps.exif_transpose` consistently to image and mask; replicate grayscale `L` to RGB; reject/adjudicate non-opaque alpha and unsupported modes; short side `224`; long side `16 * floor((224 * long_side / short_side) / 16 + 0.5)`; Pillow bilinear resize; FP32 `[0, 1]`; ImageNet normalization.
- **Mask resize policy (`OD-11`):** convert mask to grayscale, threshold `> 0`, then resize using **one dataset/category-wide rule** (never switch per image based on model results). Recommend **any-positive area pooling** as primary small-defect-preserving rule, paired with a mandatory `S3` comparison against nearest-neighbour resize reporting empty-mask rates and positive-area dilation. Finalize at `S4` from `S3` mask statistics only.

## 8. Patch-to-mask spatial telemetry (`OD-12`, owner-approved 28 December 2026)

Always report all three measures together:

1. **Binary nominal `8×8` stride-cell mask overlap** (any positive mask pixel inside the nominal `8×8` cell).
2. **Positive-pixel fraction** within that `8×8` cell.
3. **Separately labelled `3×3` neighbourhood overlap sensitivity proxy.**

Explicitly state in all logs, tables, and reports that **none of these three measures is the CNN's true receptive field or exact causal attribution of a patch embedding**. “Off-mask” does not imply defect-free feature content, and “on-mask” does not mean pure defect signal.

## 9. Data partition leakage prevention

- Zero deduplication-defined source clusters span partitions.
- No Eval image, mask, label, or metric enters memory, thresholds, `epsilon_corr`, `OD-03`, `OD-08`, `OD-09`, `OD-11`, `OD-17`, `OD-19`, or `OD-26`.
- `Cal` is normal-only and disjoint from `Fit`, `Stream`, `Eval`, and `Reserve`.
- Pilot categories are strictly disjoint from the five confirmatory categories.
- Split manifests are hashed/signed at `S4` and never casually regenerated.

## 10. `S3`–`S4` data-audit report

Report raw archive counts, unique exact-byte files, decoded-RGB duplicates, pHash/dHash and `Process B-dup` candidates (with pinned descriptor checkpoint/hash and calibrated similarity bands), manual `must-link`/`cannot-link` adjudication records and conflict escalations, cross-label exclusions, retained canonical representatives, `N_eff`/`A_eff` (deduplication-defined source clusters), subtype and multi-label counts, `OD-11` mask comparison (empty rates & dilation), `OD-19` image modes/EXIF/alpha, `OD-08` Option P-1 selection arithmetic, partition counts, eligibility flags, and manifest SHA-256 hashes (without distributing source data).
