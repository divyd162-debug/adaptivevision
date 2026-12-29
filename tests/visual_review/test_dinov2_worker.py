"""V3 offline DINOv2-small worker smoke & security tests (3 synthetic images only)."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pytest

from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import initialize_database
from adaptivevision.visual_review.errors import WorkerError
from adaptivevision.visual_review.retrieval.dinov2_client import (
    PINNED_DINOV2_REVISION,
    PINNED_MODEL_FILES,
    WorkerAssetInput,
    run_dinov2_worker,
)
from adaptivevision.visual_review.services import CollectionService, IngestionService

from conftest import make_image_bytes

_REPO_ROOT = Path(__file__).resolve().parents[2]
_WORKER_PYTHON = _REPO_ROOT / ".runtime" / "bdup-venv" / "bin" / "python"
_MODEL_DIR = Path.home() / "Datasets" / "AdaptiveVision" / "models" / "facebook_dinov2-small"


def _has_local_worker_and_model() -> bool:
    return _WORKER_PYTHON.is_file() and _MODEL_DIR.is_dir()


def test_dinov2_worker_offline_smoke_and_repeatability(
    app_config: VisualReviewAppConfig,
) -> None:
    if not _has_local_worker_and_model():
        pytest.fail("local isolated worker or verified DINOv2-small model directory missing")

    initialize_database(app_config)
    col = CollectionService(app_config).create_collection(name="Smoke")
    ing = IngestionService(app_config)

    imgs = [
        ("red.png", make_image_bytes("PNG", size=(48, 48), color=(220, 30, 30))),
        ("blue.png", make_image_bytes("PNG", size=(48, 48), color=(30, 30, 220))),
        ("green.jpg", make_image_bytes("JPEG", size=(64, 48), color=(30, 200, 50))),
    ]
    worker_inputs: list[WorkerAssetInput] = []
    for fname, raw in imgs:
        rec = ing.ingest_stream(
            collection_id=col.collection_id,
            chunks=iter([raw]),
            original_filename=fname,
        ).asset
        worker_inputs.append(
            WorkerAssetInput(
                asset_id=rec.asset_id,
                object_relpath=rec.object_relpath,
                content_sha256=rec.content_sha256,
                file_size_bytes=rec.file_size_bytes,
            )
        )

    out1 = run_dinov2_worker(
        worker_python=_WORKER_PYTHON,
        model_dir=_MODEL_DIR,
        object_store_root=app_config.object_store_path,
        collection_id=col.collection_id,
        generation_id="0" * 64,
        assets=worker_inputs,
        output_dir=app_config.temp_root_path / "worker_run_1",
        num_threads=2,
    )
    out2 = run_dinov2_worker(
        worker_python=_WORKER_PYTHON,
        model_dir=_MODEL_DIR,
        object_store_root=app_config.object_store_path,
        collection_id=col.collection_id,
        generation_id="0" * 64,
        assets=worker_inputs,
        output_dir=app_config.temp_root_path / "worker_run_2",
        num_threads=2,
    )

    v1 = np.load(out1.embeddings_path, allow_pickle=False)
    v2 = np.load(out2.embeddings_path, allow_pickle=False)
    assert v1.shape == (3, 384)
    assert v1.dtype == np.float32
    assert np.all(np.isfinite(v1))
    norms = np.linalg.norm(v1, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-5)
    # Repeatability tolerance on CPU.
    max_abs_diff = float(np.max(np.abs(v1 - v2)))
    assert max_abs_diff <= 1e-6

    meta = out1.result_metadata
    assert meta["model_revision"] == PINNED_DINOV2_REVISION
    assert meta["device"] == "cpu"
    assert meta["batch_size"] == 1
    assert isinstance(meta["elapsed_seconds"], (int, float))
    assert isinstance(meta["peak_rss_bytes"], int) and meta["peak_rss_bytes"] > 0

    # Security / fail-closed tests: wrong checkpoint hash, path escape, wrong input SHA.
    bad_model_files = dict(PINNED_MODEL_FILES)
    bad_model_files["model.safetensors"] = "0" * 64
    with pytest.raises(WorkerError, match="MODEL_CHECKSUM_MISMATCH"):
        run_dinov2_worker(
            worker_python=_WORKER_PYTHON,
            model_dir=_MODEL_DIR,
            object_store_root=app_config.object_store_path,
            collection_id=col.collection_id,
            generation_id="0" * 64,
            assets=worker_inputs[:1],
            output_dir=app_config.temp_root_path / "worker_bad_model",
            expected_model_files=bad_model_files,
        )

    escape_input = [
        WorkerAssetInput(
            asset_id=worker_inputs[0].asset_id,
            object_relpath="../escape.png",
            content_sha256=worker_inputs[0].content_sha256,
            file_size_bytes=worker_inputs[0].file_size_bytes,
        )
    ]
    with pytest.raises(WorkerError, match="WORKER_FAILURE|INPUT_"):
        run_dinov2_worker(
            worker_python=_WORKER_PYTHON,
            model_dir=_MODEL_DIR,
            object_store_root=app_config.object_store_path,
            collection_id=col.collection_id,
            generation_id="0" * 64,
            assets=escape_input,
            output_dir=app_config.temp_root_path / "worker_escape",
        )

    wrong_sha_input = [
        WorkerAssetInput(
            asset_id=worker_inputs[0].asset_id,
            object_relpath=worker_inputs[0].object_relpath,
            content_sha256="f" * 64,
            file_size_bytes=worker_inputs[0].file_size_bytes,
        )
    ]
    with pytest.raises(WorkerError, match="INPUT_CHECKSUM_MISMATCH"):
        run_dinov2_worker(
            worker_python=_WORKER_PYTHON,
            model_dir=_MODEL_DIR,
            object_store_root=app_config.object_store_path,
            collection_id=col.collection_id,
            generation_id="0" * 64,
            assets=wrong_sha_input,
            output_dir=app_config.temp_root_path / "worker_bad_sha",
        )

    # Confirm telemetry print captured in pytest -s if desired.
    assert os.path.isfile(out1.embeddings_path)
    print(
        f"\nSMOKE_TELEMETRY elapsed_s={meta['elapsed_seconds']} "
        f"peak_rss_bytes={meta['peak_rss_bytes']} max_abs_diff={max_abs_diff}"
    )
