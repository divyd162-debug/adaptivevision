"""V3 end-to-end tests for deterministic index generations, activation, corruption, and API."""

from __future__ import annotations

import json
import os
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from adaptivevision.provenance.hashing import canonical_json_bytes
from adaptivevision.visual_review.api import create_app
from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import initialize_database, open_connection
from adaptivevision.visual_review.errors import IndexCorruptError, WorkerError
from adaptivevision.visual_review.indexing import (
    IndexBuilder,
    compute_generation_id,
    compute_source_manifest_digest,
    verify_generation_directory,
)
from adaptivevision.visual_review.retrieval.dinov2_client import (
    PINNED_DINOV2_REVISION,
    PINNED_MODEL_FILES,
    WorkerAssetInput,
    WorkerRunOutput,
)
from adaptivevision.visual_review.services import CollectionService, IngestionService
from adaptivevision.visual_review.storage import sha256_file_stream

from conftest import make_image_bytes


def _fake_extractor(
    collection_id: str,
    generation_id: str,
    assets: Sequence[WorkerAssetInput],
    output_dir: Path,
) -> WorkerRunOutput:
    """Deterministic normalized 384-D FP32 test double keyed by content_sha256."""
    vecs = np.zeros((len(assets), 384), dtype=np.float32)
    row_map: list[dict[str, str]] = []
    for i, a in enumerate(assets):
        seed = int(a.content_sha256[:8], 16)
        rng = np.random.default_rng(seed)
        v = rng.standard_normal(384).astype(np.float32)
        v /= np.linalg.norm(v)
        vecs[i] = v
        row_map.append({"asset_id": a.asset_id, "content_sha256": a.content_sha256})
    emb_path = output_dir / "dinov2_embeddings.npy"
    np.save(emb_path, vecs, allow_pickle=False)
    sha, sz = sha256_file_stream(emb_path)
    return WorkerRunOutput(
        embeddings_path=emb_path,
        embeddings_sha256=sha,
        embeddings_size_bytes=sz,
        row_map=row_map,
        result_metadata={"schema_version": "test_double"},
    )


def _ingest_three_synthetic(app_config: VisualReviewAppConfig) -> tuple[str, list[str]]:
    initialize_database(app_config)
    col = CollectionService(app_config).create_collection(name="IndexTest")
    ing = IngestionService(app_config)
    img1 = make_image_bytes("PNG", size=(32, 32), color=(10, 20, 30))
    img2 = make_image_bytes("PNG", size=(32, 32), color=(200, 50, 10))
    a1 = ing.ingest_stream(collection_id=col.collection_id, chunks=iter([img1]), original_filename="a.png")
    a2 = ing.ingest_stream(collection_id=col.collection_id, chunks=iter([img1]), original_filename="a_dup.png")
    a3 = ing.ingest_stream(collection_id=col.collection_id, chunks=iter([img2]), original_filename="b.png")
    return col.collection_id, [a1.asset.asset_id, a2.asset.asset_id, a3.asset.asset_id]


def test_generation_identity_deterministic_and_immutable_reuse(
    app_config: VisualReviewAppConfig,
) -> None:
    cid, aids = _ingest_three_synthetic(app_config)
    builder = IndexBuilder(app_config, embedding_extractor=_fake_extractor)

    g1 = builder.build_and_activate(cid)
    g2 = builder.build_and_activate(cid)
    assert g1.generation_id == g2.generation_id
    assert g1.manifest_sha256 == g2.manifest_sha256

    # Timestamp exclusion check.
    ordered = sorted([(aid, "a" * 64) for aid in aids])
    sd = compute_source_manifest_digest(ordered)
    id1 = compute_generation_id(
        collection_id=cid,
        ordered_assets=ordered,
        source_manifest_digest=sd,
        model_revision=PINNED_DINOV2_REVISION,
        checkpoint_sha256=PINNED_MODEL_FILES["model.safetensors"],
        processor_digest=PINNED_MODEL_FILES["preprocessor_config.json"],
    )
    id2 = compute_generation_id(
        collection_id=cid,
        ordered_assets=ordered,
        source_manifest_digest=sd,
        model_revision=PINNED_DINOV2_REVISION,
        checkpoint_sha256=PINNED_MODEL_FILES["model.safetensors"],
        processor_digest=PINNED_MODEL_FILES["preprocessor_config.json"],
    )
    assert id1 == id2

    # SQLite immutability triggers on generations and members.
    conn = open_connection(app_config)
    try:
        with pytest.raises(Exception, match="immutable"):
            conn.execute(
                "UPDATE index_generations SET asset_count = 999 WHERE generation_id = ?",
                (g1.generation_id,),
            )
        with pytest.raises(Exception, match="immutable"):
            conn.execute(
                "DELETE FROM index_generation_members WHERE generation_id = ?",
                (g1.generation_id,),
            )
    finally:
        conn.close()


def test_failed_build_preserves_previous_active_generation_and_detects_corruption(
    app_config: VisualReviewAppConfig,
) -> None:
    cid, aids = _ingest_three_synthetic(app_config)
    builder = IndexBuilder(app_config, embedding_extractor=_fake_extractor)
    g1 = builder.build_and_activate(cid)

    # Add a new asset -> index becomes stale; a failing build must NOT overwrite or drop g1.
    img3 = make_image_bytes("JPEG", size=(24, 24), color=(50, 200, 150))
    IngestionService(app_config).ingest_stream(
        collection_id=cid, chunks=iter([img3]), original_filename="c.jpg"
    )

    def _boom(*args: object, **kwargs: object) -> WorkerRunOutput:
        raise WorkerError("simulated extraction crash")

    failing_builder = IndexBuilder(app_config, embedding_extractor=_boom)
    with pytest.raises(WorkerError, match="extraction crash"):
        failing_builder.build_and_activate(cid)

    app = create_app(app_config)
    with TestClient(app, base_url="http://127.0.0.1") as client:
        st_resp = client.get(f"/api/v1/collections/{cid}/index")
        assert st_resp.status_code == 200
        assert st_resp.json()["status"] == "stale"
        assert st_resp.json()["generation_id"] == g1.generation_id
        assert st_resp.json()["current_asset_count"] == 4

        s_resp = client.post(
            f"/api/v1/collections/{cid}/search",
            json={"query_asset_id": aids[0], "top_k_per_channel": 5, "top_k_final": 5},
        )
        assert s_resp.status_code == 409
        assert s_resp.json()["error"]["code"] == "INDEX_STALE"

    # Rebuild succeeds and activates g2.
    g2 = builder.build_and_activate(cid)
    assert g2.generation_id != g1.generation_id
    assert g2.asset_count == 4

    # Corrupt embeddings file -> verification fails closed!
    gen_dir = app_config.object_store_path / g2.generation_relpath
    emb = gen_dir / "dinov2_embeddings.npy"
    raw = bytearray(emb.read_bytes())
    raw[-1] ^= 0xFF
    emb.write_bytes(bytes(raw))
    with pytest.raises(IndexCorruptError):
        verify_generation_directory(gen_dir, expected_generation_id=g2.generation_id)

    with TestClient(app, base_url="http://127.0.0.1") as client:
        corrupt_resp = client.post(
            f"/api/v1/collections/{cid}/search",
            json={"query_asset_id": aids[0]},
        )
        assert corrupt_resp.status_code == 500
        assert corrupt_resp.json()["error"]["code"] == "INDEX_CORRUPT"
        assert str(app_config.data_root_path) not in corrupt_resp.text


def test_retrieval_api_missing_ready_search_and_no_path_leaks(
    app_config: VisualReviewAppConfig,
) -> None:
    cid, aids = _ingest_three_synthetic(app_config)
    app = create_app(app_config)

    with TestClient(app, base_url="http://127.0.0.1") as client:
        # Missing index state.
        miss = client.get(f"/api/v1/collections/{cid}/index")
        assert miss.status_code == 200
        assert miss.json()["status"] == "missing"

        s_miss = client.post(
            f"/api/v1/collections/{cid}/search",
            json={"query_asset_id": aids[0]},
        )
        assert s_miss.status_code == 409
        assert s_miss.json()["error"]["code"] == "INDEX_MISSING"

        # Build & activate index.
        gen = IndexBuilder(app_config, embedding_extractor=_fake_extractor).build_and_activate(cid)

        ready = client.get(f"/api/v1/collections/{cid}/index")
        assert ready.status_code == 200
        assert ready.json()["status"] == "ready"
        assert ready.json()["generation_id"] == gen.generation_id
        assert str(app_config.data_root_path) not in ready.text

        # Valid search (query = aids[0], exact dup = aids[1], distinct = aids[2]).
        s_ok = client.post(
            f"/api/v1/collections/{cid}/search",
            json={
                "query_asset_id": aids[0],
                "top_k_per_channel": 10,
                "top_k_final": 10,
                "block_size": 2,
                "include_fusion": True,
            },
        )
        assert s_ok.status_code == 200
        body = s_ok.json()
        assert body["generation_id"] == gen.generation_id
        assert "NOT calibrated confidence" in body["score_disclosure"]
        cands = body["candidates"]
        assert aids[0] not in [c["asset_id"] for c in cands]
        assert cands[0]["asset_id"] == aids[1]
        assert cands[0]["exact_raw_sha256_match"] is True
        assert cands[0]["canonical_pixel_sha256_match"] is True
        assert "dinov2_cls" in cands[0]["retrieval_reasons"]
        assert "identity_probability" not in json.dumps(body)
        assert "confidence" not in json.dumps(cands[0])
        assert str(app_config.data_root_path) not in s_ok.text

        # Convenience GET endpoint matches.
        g_ok = client.get(f"/api/v1/assets/{aids[0]}/retrieval-candidates")
        assert g_ok.status_code == 200
        assert g_ok.json()["candidates"][0]["asset_id"] == aids[1]

        # Invalid query / limits.
        bad_q = client.post(
            f"/api/v1/collections/{cid}/search",
            json={"query_asset_id": "not-a-uuid"},
        )
        assert bad_q.status_code == 404
        bad_k = client.post(
            f"/api/v1/collections/{cid}/search",
            json={"query_asset_id": aids[0], "top_k_per_channel": 999},
        )
        assert bad_k.status_code == 422

        # Missing member file check.
        gen_dir = app_config.object_store_path / gen.generation_relpath
        (gen_dir / "row_map.json").unlink()
        assert canonical_json_bytes({"ok": True}) == b'{"ok":true}'
        assert not os.path.exists(gen_dir / "row_map.json")
        with pytest.raises(IndexCorruptError):
            verify_generation_directory(gen_dir, expected_generation_id=gen.generation_id)
