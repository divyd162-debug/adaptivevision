"""Subprocess client invoking the isolated offline DINOv2-small worker safely."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from adaptivevision.provenance.hashing import canonical_json_bytes, parse_strict_json_bytes
from adaptivevision.visual_review.errors import WorkerError
from adaptivevision.visual_review.retrieval.exact_search import (
    EXPECTED_EMBEDDING_DIM,
    validate_embedding_matrix,
)
from adaptivevision.visual_review.storage import sha256_file_stream

PINNED_DINOV2_REVISION = "ed25f3a31f01632728cabb09d1542f84ab7b0056"
PINNED_MODEL_FILES: dict[str, str] = {
    "config.json": "1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d",
    "model.safetensors": "ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1",
    "preprocessor_config.json": "14e780d86fa1861f8751f868d7f45425b5feb55c38ca26f152ca5097ab30f828",
}
DINOV2_PREPROCESSING_VERSION = "dinov2_bit_256_224_bicubic_rgba_white_v1"
_WORKER_SCRIPT = Path(__file__).resolve().parent.parent / "worker" / "dinov2_worker.py"


@dataclass(frozen=True)
class WorkerAssetInput:
    asset_id: str
    object_relpath: str
    content_sha256: str
    file_size_bytes: int


@dataclass(frozen=True)
class WorkerRunOutput:
    embeddings_path: Path
    embeddings_sha256: str
    embeddings_size_bytes: int
    row_map: list[dict[str, str]]
    result_metadata: dict[str, object]


def run_dinov2_worker(
    *,
    worker_python: Path,
    model_dir: Path,
    object_store_root: Path,
    collection_id: str,
    generation_id: str,
    assets: Sequence[WorkerAssetInput],
    output_dir: Path,
    num_threads: int = 2,
    timeout_seconds: int = 300,
    model_revision: str = PINNED_DINOV2_REVISION,
    expected_model_files: dict[str, str] | None = None,
) -> WorkerRunOutput:
    """Execute the isolated CPU offline DINOv2-small worker via explicit argv list."""
    if not worker_python.is_file() or not os.access(worker_python, os.X_OK):
        raise WorkerError("isolated DINOv2 worker interpreter is unavailable")
    if os.path.islink(model_dir) or not model_dir.is_dir():
        raise WorkerError("local DINOv2 model directory is missing or invalid")
    if not assets:
        raise WorkerError("cannot run DINOv2 worker on an empty asset list")
    if os.path.islink(output_dir):
        raise WorkerError("worker output directory must not be a symlink")
    output_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(output_dir, 0o700)

    pinned_files = dict(expected_model_files or PINNED_MODEL_FILES)
    req_payload = {
        "schema_version": "dinov2_worker_req_v1",
        "collection_id": collection_id,
        "generation_id": generation_id,
        "object_store_root": str(object_store_root.resolve(strict=True)),
        "model_dir": str(model_dir.resolve(strict=True)),
        "model_revision": model_revision,
        "expected_model_files": pinned_files,
        "preprocessing_version": DINOV2_PREPROCESSING_VERSION,
        "device": "cpu",
        "batch_size": 1,
        "num_threads": num_threads,
        "assets": [
            {
                "asset_id": a.asset_id,
                "object_relpath": a.object_relpath,
                "content_sha256": a.content_sha256,
                "file_size_bytes": a.file_size_bytes,
            }
            for a in assets
        ],
    }

    req_fd, req_raw = tempfile.mkstemp(prefix=".req.", suffix=".json", dir=output_dir)
    req_path = Path(req_raw)
    try:
        with os.fdopen(req_fd, "wb") as handle:
            handle.write(canonical_json_bytes(req_payload))
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(req_path, 0o600)

        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(output_dir),
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "TOKENIZERS_PARALLELISM": "false",
            "OMP_NUM_THREADS": str(num_threads),
            "MKL_NUM_THREADS": str(num_threads),
            "OPENBLAS_NUM_THREADS": str(num_threads),
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        cmd = [
            str(worker_python),
            str(_WORKER_SCRIPT),
            "--request",
            str(req_path),
            "--output-dir",
            str(output_dir),
        ]
        try:
            proc = subprocess.run(
                cmd,
                shell=False,
                check=False,
                capture_output=True,
                text=True,
                env=env,
                timeout=timeout_seconds,
            )
        except subprocess.TimeoutExpired as exc:
            raise WorkerError("DINOv2 worker timed out") from exc
        except OSError as exc:
            raise WorkerError("failed to launch DINOv2 worker") from exc

        if proc.returncode != 0:
            code = "WORKER_FAILURE"
            try:
                err_obj = json.loads((proc.stderr or "").strip().splitlines()[-1])
                if isinstance(err_obj, dict) and isinstance(err_obj.get("error"), dict):
                    raw_code = str(err_obj["error"].get("code", ""))
                    if raw_code.isalnum() or "_" in raw_code:
                        code = raw_code[:64]
            except Exception:
                pass
            raise WorkerError(f"DINOv2 worker failed with code {code}")
    finally:
        req_path.unlink(missing_ok=True)

    res_path = output_dir / "worker_result.json"
    if not res_path.is_file() or os.path.islink(res_path):
        raise WorkerError("worker_result.json missing after worker completion")
    try:
        result = parse_strict_json_bytes(res_path.read_bytes())
    except ValueError as exc:
        raise WorkerError("worker_result.json is invalid") from exc
    if (
        not isinstance(result, dict)
        or result.get("schema_version") != "dinov2_worker_res_v1"
        or result.get("model_revision") != model_revision
        or result.get("device") != "cpu"
        or result.get("batch_size") != 1
        or result.get("vector_dim") != EXPECTED_EMBEDDING_DIM
        or result.get("vector_dtype") != "float32"
        or result.get("l2_normalized") is not True
    ):
        raise WorkerError("worker_result.json schema or profile mismatch")

    emb_path = output_dir / "dinov2_embeddings.npy"
    row_map_path = output_dir / "dinov2_row_map.json"
    emb_sha, emb_size = sha256_file_stream(emb_path, error_cls=WorkerError)
    if emb_sha != result.get("embeddings_sha256") or emb_size != result.get("embeddings_size_bytes"):
        raise WorkerError("embeddings checksum mismatch against worker result")
    rm_sha, rm_size = sha256_file_stream(row_map_path, error_cls=WorkerError)
    if rm_sha != result.get("row_map_sha256") or rm_size != result.get("row_map_size_bytes"):
        raise WorkerError("row map checksum mismatch against worker result")

    row_map_obj = parse_strict_json_bytes(row_map_path.read_bytes())
    rows = row_map_obj.get("rows") if isinstance(row_map_obj, dict) else None
    expected_rows = [{"asset_id": a.asset_id, "content_sha256": a.content_sha256} for a in assets]
    if rows != expected_rows:
        raise WorkerError("worker output row mapping does not match request order")

    try:
        vectors = np.load(emb_path, mmap_mode="r", allow_pickle=False)
        validate_embedding_matrix(np.asarray(vectors), expected_dim=EXPECTED_EMBEDDING_DIM)
        if vectors.shape != (len(assets), EXPECTED_EMBEDDING_DIM):
            raise ValueError("embedding row count mismatch")
    except Exception as exc:
        raise WorkerError("worker embeddings failed shape/norm/finiteness validation") from exc

    return WorkerRunOutput(
        embeddings_path=emb_path,
        embeddings_sha256=emb_sha,
        embeddings_size_bytes=emb_size,
        row_map=rows,
        result_metadata=result,
    )
