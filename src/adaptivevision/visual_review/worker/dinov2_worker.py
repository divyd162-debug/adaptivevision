"""Isolated offline DINOv2-small extraction worker (runs inside .runtime/bdup-venv).

Self-contained script: depends only on stdlib + numpy + pillow + torch + transformers + safetensors.
Never touches the network, never loads pickle checkpoints, defaults to CPU / batch_size=1.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import resource
import stat
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

# Force offline behavior before importing Hugging Face / Transformers libraries.
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

_EXPECTED_DIM = 384
_NORM_TOL = 1e-4
_CHUNK_SIZE = 65536


def _emit_error(code: str, message: str, exit_code: int = 2) -> None:
    payload = {"error": {"code": code, "message": message}}
    sys.stderr.write(json.dumps(payload, sort_keys=True) + "\n")
    sys.exit(exit_code)


def _sha256_regular_nofollow(path: Path) -> tuple[str, int]:
    lst = os.lstat(path)
    if stat.S_ISLNK(lst.st_mode) or not stat.S_ISREG(lst.st_mode):
        raise ValueError("path must be a regular non-symlink file")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    digest = hashlib.sha256()
    total = 0
    try:
        while True:
            chunk = os.read(fd, _CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
            total += len(chunk)
    finally:
        os.close(fd)
    return digest.hexdigest(), total


def _atomic_write_bytes(dest: Path, data: bytes) -> None:
    fd, raw_tmp = tempfile.mkstemp(prefix=".worker.", suffix=".tmp", dir=dest.parent)
    tmp_path = Path(raw_tmp)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp_path, 0o600)
        os.replace(tmp_path, dest)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def _check_no_symlink_below(root: Path, relpath: str) -> Path:
    if (
        not isinstance(relpath, str)
        or not relpath
        or "\x00" in relpath
        or "\\" in relpath
        or relpath.startswith("/")
    ):
        raise ValueError("invalid relative path")
    rel = Path(relpath)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError("relative path failed containment check")
    current = root
    if os.path.islink(current):
        raise ValueError("root directory must not be a symlink")
    for part in rel.parts:
        if not part or part in {".", ".."}:
            raise ValueError("unsafe relative path component")
        current = current / part
        if os.path.islink(current):
            raise ValueError("path component must not be a symlink")
    resolved = current.resolve(strict=True)
    resolved_root = root.resolve(strict=True)
    if not resolved.is_relative_to(resolved_root) or resolved == resolved_root:
        raise ValueError("resolved path escaped approved root")
    return resolved


def _parse_strict_json(path: Path) -> dict[str, Any]:
    def _reject_nonfinite(tok: str) -> Any:
        raise ValueError(f"non-finite JSON constant: {tok}")

    raw = path.read_bytes().decode("utf-8")
    obj = json.loads(raw, parse_constant=_reject_nonfinite)
    if not isinstance(obj, dict):
        raise ValueError("JSON root must be an object")
    return obj


def _run(request_path: Path, output_dir: Path) -> None:
    t0 = time.monotonic()
    req = _parse_strict_json(request_path)

    required_keys = {
        "schema_version",
        "collection_id",
        "generation_id",
        "object_store_root",
        "model_dir",
        "model_revision",
        "expected_model_files",
        "preprocessing_version",
        "device",
        "batch_size",
        "num_threads",
        "assets",
    }
    if set(req.keys()) != required_keys or req["schema_version"] != "dinov2_worker_req_v1":
        _emit_error("INVALID_REQUEST", "worker request schema mismatch")

    if req["device"] != "cpu":
        _emit_error("UNSUPPORTED_DEVICE", "V3 worker defaults strictly to CPU inference")
    if req["batch_size"] != 1:
        _emit_error("INVALID_BATCH_SIZE", "V3 worker enforces batch_size == 1")
    num_threads = int(req["num_threads"])
    if num_threads < 1 or num_threads > 4:
        _emit_error("INVALID_THREADS", "num_threads must be between 1 and 4")

    assets = req["assets"]
    if not isinstance(assets, list) or not assets:
        _emit_error("EMPTY_ASSETS", "assets list must be non-empty")

    object_store_root = Path(req["object_store_root"])
    model_dir = Path(req["model_dir"])
    if os.path.islink(object_store_root) or not object_store_root.is_dir():
        _emit_error("INVALID_ROOT", "object_store_root is missing or a symlink")
    if os.path.islink(model_dir) or not model_dir.is_dir():
        _emit_error("INVALID_MODEL_DIR", "model_dir is missing or a symlink")
    if os.path.islink(output_dir):
        _emit_error("INVALID_OUTPUT_DIR", "output_dir must not be a symlink")
    output_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(output_dir, 0o700)

    # Verify all local model files before importing/loading weights.
    expected_files: dict[str, str] = req["expected_model_files"]
    if set(expected_files.keys()) != {"config.json", "model.safetensors", "preprocessor_config.json"}:
        _emit_error("INVALID_MODEL_FILES", "expected_model_files keys mismatch")

    verified_model_files: dict[str, dict[str, Any]] = {}
    for fname, expected_sha in sorted(expected_files.items()):
        fpath = _check_no_symlink_below(model_dir, fname)
        actual_sha, actual_size = _sha256_regular_nofollow(fpath)
        if actual_sha != expected_sha:
            _emit_error("MODEL_CHECKSUM_MISMATCH", f"checksum mismatch for {fname}")
        verified_model_files[fname] = {"sha256": actual_sha, "size_bytes": actual_size}

    # Verify preprocessor_config matches pinned S3 BitImageProcessor contract.
    preproc = _parse_strict_json(model_dir / "preprocessor_config.json")
    if (
        preproc.get("image_processor_type") != "BitImageProcessor"
        or preproc.get("size", {}).get("shortest_edge") != 256
        or preproc.get("crop_size") != {"height": 224, "width": 224}
        or preproc.get("resample") != 3
        or preproc.get("do_convert_rgb") is not True
    ):
        _emit_error("PREPROCESSOR_MISMATCH", "local preprocessor_config.json differs from expected profile")

    # Validate every input image containment and SHA-256 BEFORE loading PyTorch/model.
    resolved_inputs: list[tuple[str, str, int, Path]] = []
    seen_ids: set[str] = set()
    for item in assets:
        if set(item.keys()) != {"asset_id", "object_relpath", "content_sha256", "file_size_bytes"}:
            _emit_error("INVALID_ASSET_ENTRY", "asset entry schema mismatch")
        aid = item["asset_id"]
        if aid in seen_ids:
            _emit_error("DUPLICATE_ASSET_ID", "duplicate asset_id in worker request")
        seen_ids.add(aid)
        fpath = _check_no_symlink_below(object_store_root, item["object_relpath"])
        actual_sha, actual_size = _sha256_regular_nofollow(fpath)
        if actual_sha != item["content_sha256"] or actual_size != int(item["file_size_bytes"]):
            _emit_error("INPUT_CHECKSUM_MISMATCH", "input asset checksum verification failed")
        resolved_inputs.append((aid, actual_sha, actual_size, fpath))

    # Deferred heavy imports keep validation failures fast & memory-light.
    import numpy as np
    import safetensors
    import torch
    import transformers
    from PIL import Image, ImageFile, ImageOps
    from transformers import BitImageProcessor, Dinov2Model

    ImageFile.LOAD_TRUNCATED_IMAGES = False
    torch.set_num_threads(num_threads)

    processor = BitImageProcessor.from_pretrained(str(model_dir), local_files_only=True)
    model = Dinov2Model.from_pretrained(
        str(model_dir),
        local_files_only=True,
        trust_remote_code=False,
        use_safetensors=True,
        dtype=torch.float32,
    )
    model.to("cpu")
    model.eval()

    embeddings = np.empty((len(resolved_inputs), _EXPECTED_DIM), dtype=np.float32)
    row_map: list[dict[str, str]] = []

    with torch.inference_mode():
        for row_idx, (aid, content_sha, _, fpath) in enumerate(resolved_inputs):
            with Image.open(fpath) as raw:
                raw.load()
                oriented = ImageOps.exif_transpose(raw)
                has_alpha = oriented.mode in {"RGBA", "LA"} or (
                    oriented.mode == "P" and "transparency" in oriented.info
                )
                if has_alpha:
                    rgba = oriented.convert("RGBA")
                    bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                    rgb = Image.alpha_composite(bg, rgba).convert("RGB")
                elif oriented.mode == "RGB":
                    rgb = oriented.copy()
                else:
                    rgb = oriented.convert("RGB")

            inputs = processor(images=rgb, return_tensors="pt")
            outputs = model(**inputs)
            cls_vec = outputs.last_hidden_state[:, 0, :].squeeze(0).cpu().numpy().astype(np.float32)
            if cls_vec.shape != (_EXPECTED_DIM,):
                _emit_error("BAD_OUTPUT_SHAPE", "model CLS output shape mismatch")
            if not np.all(np.isfinite(cls_vec)):
                _emit_error("NON_FINITE_OUTPUT", "model produced non-finite descriptor")
            raw_norm = float(np.linalg.norm(cls_vec))
            if raw_norm <= 1e-12:
                _emit_error("ZERO_NORM_OUTPUT", "model produced zero-norm descriptor")
            norm_vec = (cls_vec / np.float32(raw_norm)).astype(np.float32)
            final_norm = float(np.linalg.norm(norm_vec))
            if not np.all(np.isfinite(norm_vec)) or abs(final_norm - 1.0) > _NORM_TOL:
                _emit_error("NORMALIZATION_FAILED", "descriptor L2 normalization check failed")
            embeddings[row_idx] = norm_vec
            row_map.append({"asset_id": aid, "content_sha256": content_sha})

    # Write outputs atomically (no pickle).
    emb_path = output_dir / "dinov2_embeddings.npy"
    fd, raw_tmp = tempfile.mkstemp(prefix=".emb.", suffix=".tmp", dir=output_dir)
    tmp_emb = Path(raw_tmp)
    try:
        with os.fdopen(fd, "wb") as handle:
            np.save(handle, embeddings, allow_pickle=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp_emb, 0o600)
        os.replace(tmp_emb, emb_path)
    except BaseException:
        tmp_emb.unlink(missing_ok=True)
        raise

    row_map_bytes = json.dumps(
        {"rows": row_map}, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    row_map_path = output_dir / "dinov2_row_map.json"
    _atomic_write_bytes(row_map_path, row_map_bytes)

    emb_sha, emb_size = _sha256_regular_nofollow(emb_path)
    row_map_sha, row_map_size = _sha256_regular_nofollow(row_map_path)
    peak_rss_raw = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS ru_maxrss is in bytes; Linux is in KiB.
    peak_rss_bytes = int(peak_rss_raw if sys.platform == "darwin" else peak_rss_raw * 1024)

    result = {
        "schema_version": "dinov2_worker_res_v1",
        "collection_id": req["collection_id"],
        "generation_id": req["generation_id"],
        "model_revision": req["model_revision"],
        "model_files": verified_model_files,
        "preprocessing_version": req["preprocessing_version"],
        "device": "cpu",
        "batch_size": 1,
        "num_threads": num_threads,
        "vector_dim": _EXPECTED_DIM,
        "vector_dtype": "float32",
        "l2_normalized": True,
        "row_count": len(row_map),
        "embeddings_file": "dinov2_embeddings.npy",
        "embeddings_sha256": emb_sha,
        "embeddings_size_bytes": emb_size,
        "row_map_file": "dinov2_row_map.json",
        "row_map_sha256": row_map_sha,
        "row_map_size_bytes": row_map_size,
        "elapsed_seconds": round(time.monotonic() - t0, 4),
        "peak_rss_bytes": peak_rss_bytes,
        "runtime_versions": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "torch": torch.__version__,
            "transformers": transformers.__version__,
            "safetensors": safetensors.__version__,
        },
    }
    _atomic_write_bytes(
        output_dir / "worker_result.json",
        json.dumps(result, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8"),
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Offline DINOv2-small extraction worker")
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        _run(args.request, args.output_dir)
    except SystemExit:
        raise
    except Exception as exc:
        _emit_error("WORKER_FAILURE", f"worker failed ({type(exc).__name__})")


if __name__ == "__main__":
    main()
