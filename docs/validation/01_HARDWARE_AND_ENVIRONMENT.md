# Hardware and Environment Validation Plan

**Target machine:** MacBook Air M2, 8 GB unified memory, 256 GB SSD (model name owner-reported; core hardware/OS/disk/memory telemetry measured in S1 on 28 December 2026).
**Status:** S1 baseline measured and recorded in [`src/adaptivevision/provenance/env_baseline.json`](../../src/adaptivevision/provenance/env_baseline.json). **No PyTorch/MPS parity, feature-extraction throughput, or end-to-end experiment runtime has been measured yet** (deferred to `S6` and `S9`).

## 0. Measured S1 Baseline (28 December 2026 — sanitized)

Measured on the target machine **prior** to creating `.venv` or installing packages (`2026-12-28T22:08:52+05:30` / `2026-12-28T16:38:52Z`; full JSON record in [`src/adaptivevision/provenance/env_baseline.json`](../../src/adaptivevision/provenance/env_baseline.json)):

| Telemetry | Measured value | Notes / distinction |
|---|---|---|
| OS | `macOS 26.6.2` (`25G83`) | Measured (`sw_vers`) |
| CPU architecture | `arm64` | Measured (`uname -m`) |
| Original host CPython (pre-venv snapshot) | `CPython 3.12.4` (`arm64`), `/Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12` | Measured `2026-12-28T22:08:52+05:30`; `pip 24.0`, `OpenSSL 3.0.13`; `uv` unavailable. **Preserved untouched**; superseded for project `.venv` by `CPython 3.12.16` |
| Final project CPython (`.venv`) | `CPython 3.12.16` (`arm64`), `<repo>/.runtime/cpython-3.12.16/bin/python3.12` | Built `2026-12-28T22:27:34+05:30` from official `Python-3.12.16.tar.xz` (SHA-256 `b5796915dc45ff745cfb4e990a7e7c93d6f546328a102ce31448d69ebc37575c` verified); `Apple clang 14.0.3`, `OpenSSL 3.6.5`, `SQLite 3.54.0`; bundled `pip 25.0.1` → `pip 26.3.1` via `requirements-bootstrap.lock`. Previous `.venv` backed up at `.venv.backup-cp3124-20261228` |
| Total physical memory | `8,589,934,592` B (`8.00 GiB` / `8.59 GB`) | Measured (`sysctl -n hw.memsize`) |
| Repository volume (`/dev/disk3s1`, `/System/Volumes/Data`) | Total `245.107 GB` (`228.274 GiB`); used `126.491 GB` (`117.804 GiB`); **available `87.702 GB` (`81.679 GiB`)** | Measured (`df -k .`); **passes `>= 25 GB` decimal hard stop** (planning threshold only; APFS reports `60%` capacity) |
| Swap (point-in-time) | Total `6,144.00 MiB`; used `5,466.88 MiB`; free `677.12 MiB` (encrypted) | Measured (`sysctl vm.swapusage`); reflects concurrent background desktop workload |
| `memory_pressure` / `vm_stat` | Free `38%`; page size `16,384` B; compressor `197,401` pages; free `3,953` pages (`vm_stat`) | Point-in-time snapshot; not an AdaptiveVision workload measurement |
| PyTorch / torchvision / MPS | **Not installed in S1** | Deferred to `S5`/`S6`; MPS parity **not** claimed |
| FAISS | **Prohibited in main environment** | Isolated reference env only if required in `S5` |

These measurements establish **environment/disk readiness for S1 only** — they do **not** establish MPS parity, thermal stability, end-to-end feasibility, or experiment runtime.

## 1. Design goals

- Avoid loading the five-category feature cache simultaneously into RAM.
- Extract features sequentially, beginning with batch size 1.
- Use MPS for the backbone only if a representative forward/feature path passes numerical checks in `S6`.
- Keep patch post-processing and exact search on CPU initially.
- Use disk-backed FP32 cache shards.
- Avoid FAISS in the main adaptivevision environment unless independently validated in isolation.
- Separate Torch-heavy and NumPy/SciPy simulation processes (`01_SYSTEM_ARCHITECTURE.md`).
- Checkpoint long tasks and support restart without mixing artifacts.

## 2. Storage estimates (planning estimates, NOT measured artifact sizes)

Prior planning estimates put five-category FP32 feature caches at approximately 19.17 GiB (about 20.58 decimal GB) and one-category shards at approximately 3.15–4.25 GiB, depending on actual retained images and patch-grid shapes. Recalculate exact bytes from actual feature tensor shapes in `S6` before committing to an execution plan.

Provisional free-space gates:

- `<25 GB` decimal free: hard stop for feature extraction and environment setup.
- `25–54 GB` decimal free: one-category-at-a-time FP32 cache mode.
- `>=55 GB` decimal free: all-five cache coexistence may be considered, only after actual cache-size measurement and reserve-space check.

Record decimal GB versus GiB consistently. Never delete user data to make room without explicit approval.

## 3. Environment pinning

Record:

- macOS version and build;
- Apple Silicon architecture;
- Python exact version;
- PyTorch/torchvision exact versions (starting in `S5`/`S6`);
- NumPy, SciPy, Pillow, scikit-learn, threadpoolctl, and Pydantic exact versions (hash-pinned across four lockfiles in S1);
- BLAS/OpenMP runtime information and thread counts;
- package lockfile and environment hash;
- checkpoint enum and SHA-256 (`S5`);
- upstream PatchCore full 40-char commit SHA and source file hashes (`S5`).

### Reproducible S1 installation sequence (fresh `CPython 3.12.16` venv, no global packages)

All lockfiles carry SHA-256 release digests from the official PyPI JSON API and install with `--require-hashes --no-deps`. Order matters because `pip-tools==7.7.0` requires `pip>=26.2.2` and `pyproject.toml` pins the exact build backend (`setuptools==84.2.1`, `wheel==0.48.0`):

```bash
<repo>/.runtime/cpython-3.12.16/bin/python3.12 -m venv .venv
.venv/bin/python -m pip install --require-hashes --no-deps -r requirements-bootstrap.lock
.venv/bin/python -m pip install --require-hashes --no-deps -r requirements-build.lock
.venv/bin/python -m pip install --require-hashes --no-deps -r requirements.lock
.venv/bin/python -m pip install --no-deps --no-build-isolation -e .   # or `.` for non-editable build
.venv/bin/python -m pip install --require-hashes --no-deps -r requirements-dev.lock
.venv/bin/python -m pip check
.venv/bin/python -m pytest -v
```

- `requirements-bootstrap.lock`: `pip==26.3.1` (replaces unrecorded manual pip upgrade).
- `requirements-build.lock`: `packaging==26.4`, `setuptools==84.2.1`, `wheel==0.48.0`.
- `requirements.lock`: 13 pinned runtime dependencies.
- `requirements-dev.lock`: 23 pinned runtime + dev dependencies (`pytest`, `pip-tools`, etc.).

PyTorch 2.16.0 was officially announced on 17 December 2026, including Apple Silicon/MPS-related changes. This is a candidate to evaluate in `S5`/`S6`, not an automatic recommendation or proof that the full pipeline works on this machine. See the [official PyTorch 2.16 release announcement](https://pytorch.org/blog/pytorch-2-16-release-blog/).

## 4. MPS validation (`S6`)

1. Verify MPS availability and basic tensor operations.
2. Run a minimal WideResNet50-2 `IMAGENET1K_V1` forward.
3. Run actual layer2/layer3 extraction at representative target dimensions.
4. Verify pooling/interpolation/patch embedding operators.
5. Compare CPU and MPS outputs on the same images (denominator `max(||ref||_2, 1e-12)` plus zero discrete decision flips).
6. Check max absolute and relative L2 differences, alarm flips, top-30 candidate flips, and threshold-boundary decisions.
7. Monitor unified memory, process RSS, swap growth, and thermal/performance behaviour.

If MPS path fails parity or stability, use one approved CPU extraction path for all main-study features. Do not mix MPS and CPU feature extraction within a study without a new validated protocol branch.

## 5. Distance search

Main environment uses chunked FP32 squared-L2 computation. Compare against SciPy `cdist(..., metric="sqeuclidean")` computed in float64 on fixed fixtures. Check raw numeric tolerance and discrete decision equivalence for alarms, top-30 candidates, quarantine matches, promotions, and final metrics. A small tolerance alone is not sufficient if it changes a decision.

If upstream FAISS parity is required (`S5`), run it in an isolated reference virtual environment or separate machine. The upstream `common.py` imports FAISS at module import, so keep FAISS out of the main environment.

## 6. Runtime and seed decision — `S9` (legacy Stage 6)

**`S9` (legacy Stage 6)** performs the **label-blind, shape-equivalent synthetic runtime, memory, I/O, and exact Pixel AP benchmark** (covering pilot `30`-run and confirmatory `48`-run shapes) — **not** `S6`, which remains the PatchCore feature extraction and backend parity stage. Use measured `S9` timings, not arbitrary runtime guesses. The `OD-14` (`S=5` vs `S=10`) and `OD-13` (`Fit-40` scope) decisions must use `S9` measurements together with the owner's declared wall-clock budget `T_budget` (`OD-15`) and the exact workload formula. If neither fits, stop for owner decision rather than silently reducing study scope.

## 7. Resource telemetry

For each stage record:

- free disk before/after (decimal GB and GiB);
- cache bytes and shard count;
- peak process RSS and system memory pressure;
- swap before/after;
- MPS/device utilization where available (`S6` onward);
- wall-clock time and CPU thread count;
- failures and restart/resume result.

No target-Mac workload feasibility or runtime claim is valid until `S6` and `S9` measurements exist.
