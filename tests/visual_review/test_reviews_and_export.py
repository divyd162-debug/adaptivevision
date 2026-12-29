"""V4 backend tests: VR-ADR-018 ontology, reviews, supersession, idempotency, export, SPA."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from adaptivevision.visual_review.api import create_app
from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import initialize_database, open_connection
from adaptivevision.visual_review.errors import (
    InvalidOntologyError,
    InvalidPairError,
    StaleSupersessionError,
)
from adaptivevision.visual_review.indexing import IndexBuilder
from adaptivevision.visual_review.repositories import (
    ReviewRepository,
    canonicalize_pair,
    validate_review_ontology,
)
from adaptivevision.visual_review.retrieval.dinov2_client import (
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
    vecs = np.zeros((len(assets), 384), dtype=np.float32)
    row_map: list[dict[str, str]] = []
    for i, a in enumerate(assets):
        rng = np.random.default_rng(int(a.content_sha256[:8], 16))
        v = rng.standard_normal(384).astype(np.float32)
        v /= np.linalg.norm(v)
        vecs[i] = v
        row_map.append({"asset_id": a.asset_id, "content_sha256": a.content_sha256})
    p = output_dir / "dinov2_embeddings.npy"
    np.save(p, vecs, allow_pickle=False)
    sha, sz = sha256_file_stream(p)
    return WorkerRunOutput(p, sha, sz, row_map, {"schema_version": "test_double"})


def _seed_collections_and_assets(
    cfg: VisualReviewAppConfig,
) -> tuple[str, str, str, str, str, str]:
    initialize_database(cfg)
    cs = CollectionService(cfg)
    ing = IngestionService(cfg)
    c1 = cs.create_collection(name="Main")
    c2 = cs.create_collection(name="Other")
    a1 = ing.ingest_stream(
        collection_id=c1.collection_id,
        chunks=iter([make_image_bytes("PNG", size=(24, 24), color=(10, 20, 30))]),
        original_filename="u1.png",
    ).asset.asset_id
    a2 = ing.ingest_stream(
        collection_id=c1.collection_id,
        chunks=iter([make_image_bytes("PNG", size=(24, 24), color=(200, 40, 10))]),
        original_filename="u2.png",
    ).asset.asset_id
    a3 = ing.ingest_stream(
        collection_id=c2.collection_id,
        chunks=iter([make_image_bytes("JPEG", size=(24, 24), color=(90, 90, 90))]),
        original_filename="other.jpg",
    ).asset.asset_id
    gen = IndexBuilder(cfg, embedding_extractor=_fake_extractor).build_and_activate(c1.collection_id)
    return c1.collection_id, c2.collection_id, a1, a2, a3, gen.generation_id


def test_canonical_pair_key_symmetry_and_self_pair_rejection() -> None:
    u1 = "11111111-1111-4111-8111-111111111111"
    u2 = "22222222-2222-4222-8222-222222222222"
    k1, a1, b1 = canonicalize_pair(u1, u2)
    k2, a2, b2 = canonicalize_pair(u2, u1)
    assert k1 == k2
    assert (a1, b1) == (u1, u2)
    assert (a2, b2) == (u1, u2)
    assert len(k1) == 64

    with pytest.raises(InvalidPairError, match="self-pair"):
        canonicalize_pair(u1, u1)


def test_vr_adr_018_ontology_validation_matrix() -> None:
    # Valid: insufficient quality with all unknowns.
    codes, _, _, _ = validate_review_ontology(
        physical_unit_relationship="unknown",
        product_model_relationship="unknown",
        visual_relationship="unknown",
        assessment_quality="insufficient_image_quality",
        evidence_codes=["insufficient_reference_evidence"],
        evidence_note="blurry frame",
        rationale="too blurry",
        reviewer_label="local-op",
    )
    assert codes == ("insufficient_reference_evidence",)

    # Invalid: insufficient quality with any non-unknown relationship.
    with pytest.raises(InvalidOntologyError, match="insufficient_image_quality"):
        validate_review_ontology(
            physical_unit_relationship="unknown",
            product_model_relationship="unknown",
            visual_relationship="similar",
            assessment_quality="insufficient_image_quality",
            evidence_codes=[],
            evidence_note=None,
            rationale=None,
            reviewer_label=None,
        )

    # Invalid: same physical unit + different product model.
    with pytest.raises(InvalidOntologyError, match="cannot be combined"):
        validate_review_ontology(
            physical_unit_relationship="same",
            product_model_relationship="different",
            visual_relationship="similar",
            assessment_quality="sufficient",
            evidence_codes=["distinct_serial_or_identifier"],
            evidence_note=None,
            rationale="conflict",
            reviewer_label=None,
        )

    # Invalid: same physical unit without rationale or supporting evidence.
    with pytest.raises(InvalidOntologyError, match="rationale"):
        validate_review_ontology(
            physical_unit_relationship="same",
            product_model_relationship="same",
            visual_relationship="similar",
            assessment_quality="sufficient",
            evidence_codes=["distinct_physical_markings"],
            evidence_note=None,
            rationale="   ",
            reviewer_label=None,
        )
    with pytest.raises(InvalidOntologyError, match="evidence"):
        validate_review_ontology(
            physical_unit_relationship="same",
            product_model_relationship="same",
            visual_relationship="similar",
            assessment_quality="sufficient",
            evidence_codes=["insufficient_reference_evidence"],
            evidence_note=None,
            rationale="looks same",
            reviewer_label=None,
        )

    # Valid: same product model, different physical units.
    validate_review_ontology(
        physical_unit_relationship="different",
        product_model_relationship="same",
        visual_relationship="similar",
        assessment_quality="sufficient",
        evidence_codes=["unique_damage_or_wear"],
        evidence_note="scratch only on left",
        rationale="same mold but distinct scratch pattern",
        reviewer_label=None,
    )

    # Invalid: different physical unit without rationale.
    with pytest.raises(InvalidOntologyError, match="rationale"):
        validate_review_ontology(
            physical_unit_relationship="different",
            product_model_relationship="same",
            visual_relationship="similar",
            assessment_quality="sufficient",
            evidence_codes=[],
            evidence_note=None,
            rationale="",
            reviewer_label=None,
        )

    # Invalid: unknown evidence code.
    with pytest.raises(InvalidOntologyError, match="unsupported evidence"):
        validate_review_ontology(
            physical_unit_relationship="unknown",
            product_model_relationship="unknown",
            visual_relationship="unknown",
            assessment_quality="sufficient",
            evidence_codes=["made_up_code"],
            evidence_note=None,
            rationale=None,
            reviewer_label=None,
        )


def test_review_lifecycle_supersession_idempotency_triggers_and_export(
    app_config: VisualReviewAppConfig,
) -> None:
    c1, _, a1, a2, a3, gen_id = _seed_collections_and_assets(app_config)
    app = create_app(app_config)

    with TestClient(app, base_url="http://127.0.0.1") as client:
        # Cross-collection rejected.
        cross = client.post(
            "/api/v1/reviews",
            json={
                "collection_id": c1,
                "presented_query_asset_id": a1,
                "presented_candidate_asset_id": a3,
                "physical_unit_relationship": "unknown",
                "product_model_relationship": "unknown",
                "visual_relationship": "unknown",
                "assessment_quality": "sufficient",
            },
        )
        assert cross.status_code == 422
        assert cross.json()["error"]["code"] == "CROSS_COLLECTION_PAIR"

        # Initial retrieval-backed review.
        snapshot = {
            "generation_id": gen_id,
            "query_asset_id": a1,
            "candidate_asset_id": a2,
            "retrieval_schema_version": "retrieval_v1",
            "retrieval_reasons": ["phash", "dhash", "dinov2_cls"],
            "exact_raw_sha256_match": False,
            "exact_raw_sha256_rank": None,
            "canonical_pixel_sha256_match": False,
            "canonical_pixel_sha256_rank": None,
            "phash_distance": 6,
            "phash_rank": 1,
            "dhash_distance": 8,
            "dhash_rank": 1,
            "dinov2_cosine": 0.42,
            "dinov2_rank": 1,
            "rank_fusion_version": "rrf_k60_v1",
            "rrf_score": 0.04918,
            "fusion_rank": 1,
        }
        payload1 = {
            "collection_id": c1,
            "presented_query_asset_id": a1,
            "presented_candidate_asset_id": a2,
            "physical_unit_relationship": "unknown",
            "product_model_relationship": "unknown",
            "visual_relationship": "similar",
            "assessment_quality": "sufficient",
            "evidence_codes": ["viewpoint_consistency"],
            "rationale": "Initial uncertain assessment.",
            "reviewer_label": "reviewer-a",
            "retrieval_source": "retrieval",
            "retrieval_snapshot": snapshot,
            "idempotency_key": "req-001",
        }
        r1 = client.post("/api/v1/reviews", json=payload1)
        assert r1.status_code == 201
        ev1 = r1.json()
        assert ev1["replayed"] is False
        assert ev1["retrieval_snapshot"]["dinov2_cosine"] == 0.42
        pair_key = ev1["pair_key"]

        # Idempotent retry returns exact existing event (HTTP 200, no duplicate row).
        r1_dup = client.post("/api/v1/reviews", json=payload1)
        assert r1_dup.status_code == 200
        assert r1_dup.json()["event_id"] == ev1["event_id"]
        assert r1_dup.json()["replayed"] is True

        # Idempotency conflict with different payload -> 409.
        bad_retry = dict(payload1, rationale="Different rationale")
        conflict = client.post("/api/v1/reviews", json=bad_retry)
        assert conflict.status_code == 409
        assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

        # Submitting without supersedes_event_id when pair already reviewed -> 409.
        missing_sup = dict(payload1, idempotency_key="req-002")
        ms_resp = client.post("/api/v1/reviews", json=missing_sup)
        assert ms_resp.status_code == 409
        assert ms_resp.json()["error"]["code"] == "REVIEW_SUPERSESSION_CONFLICT"

        # Reversed presentation order produces SAME pair_key and supersedes ev1!
        payload2 = {
            "collection_id": c1,
            "presented_query_asset_id": a2,
            "presented_candidate_asset_id": a1,
            "physical_unit_relationship": "different",
            "product_model_relationship": "same",
            "visual_relationship": "similar",
            "assessment_quality": "sufficient",
            "evidence_codes": ["unique_damage_or_wear"],
            "evidence_note": "scratch on right edge",
            "rationale": "Same model but different unit marks.",
            "reviewer_label": "reviewer-a",
            "retrieval_source": "manual",
            "supersedes_event_id": ev1["event_id"],
            "idempotency_key": "req-003",
        }
        r2 = client.post("/api/v1/reviews", json=payload2)
        assert r2.status_code == 201
        ev2 = r2.json()
        assert ev2["pair_key"] == pair_key
        assert ev2["supersedes_event_id"] == ev1["event_id"]

        # Stale supersession referencing ev1 (now non-current) -> 409.
        stale = dict(payload2, supersedes_event_id=ev1["event_id"], idempotency_key="req-004")
        st_resp = client.post("/api/v1/reviews", json=stale)
        assert st_resp.status_code == 409
        assert st_resp.json()["error"]["code"] == "REVIEW_SUPERSESSION_CONFLICT"

        # Pair history returns current + both immutable events.
        pair_detail = client.get(f"/api/v1/reviews/pairs/{pair_key}")
        assert pair_detail.status_code == 200
        pd = pair_detail.json()
        assert pd["current_event"]["event_id"] == ev2["event_id"]
        assert len(pd["history"]) == 2
        assert {e["event_id"] for e in pd["history"]} == {ev1["event_id"], ev2["event_id"]}

        # Collection current list = 1; immutable event list = 2.
        cur_list = client.get(f"/api/v1/collections/{c1}/reviews")
        assert cur_list.status_code == 200
        assert cur_list.json()["total"] == 1
        ev_list = client.get(f"/api/v1/collections/{c1}/review-events")
        assert ev_list.status_code == 200
        assert ev_list.json()["total"] == 2

        # Sanitized deterministic JSONL audit export + checksum round-trip.
        exp1 = client.get(f"/api/v1/collections/{c1}/reviews/export")
        exp2 = client.get(f"/api/v1/collections/{c1}/reviews/export")
        assert exp1.status_code == 200
        assert exp1.headers["x-export-record-count"] == "2"
        lines = exp1.text.splitlines()
        assert len(lines) == 3
        manifest = json.loads(lines[0])
        assert manifest["record_type"] == "manifest"
        assert manifest["export_schema_version"] == "review_audit_export_v1"
        assert manifest["record_count"] == 2
        assert manifest["current_pair_count"] == 1
        events_blob = ("\n".join(lines[1:]) + "\n").encode("utf-8")
        assert hashlib.sha256(events_blob).hexdigest() == manifest["content_sha256"]
        assert manifest["content_sha256"] == exp2.headers["x-export-content-sha256"]
        # Ensure zero sensitive leakage.
        for forbidden in (str(app_config.data_root_path), "object_relpath", "idempotency_key", "req-001", "req-003"):
            assert forbidden not in exp1.text
        parsed_events = [json.loads(line) for line in lines[1:]]
        assert [e["event_id"] for e in parsed_events] == [ev1["event_id"], ev2["event_id"]]
        assert [e["is_current"] for e in parsed_events] == [False, True]

    # DB triggers block UPDATE and DELETE directly.
    conn = open_connection(app_config)
    try:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            conn.execute("UPDATE review_events SET rationale = 'x' WHERE event_id = ?", (ev1["event_id"],))
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            conn.execute("DELETE FROM review_events WHERE event_id = ?", (ev1["event_id"],))
    finally:
        conn.close()


def test_review_pointer_rollback_on_failure(
    app_config: VisualReviewAppConfig, monkeypatch: pytest.MonkeyPatch
) -> None:
    c1, _, a1, a2, _, _ = _seed_collections_and_assets(app_config)
    app = create_app(app_config)

    def _boom(*args: object, **kwargs: object) -> None:
        raise RuntimeError("simulated pointer failure")

    monkeypatch.setattr(ReviewRepository, "upsert_current", _boom)
    with TestClient(app, base_url="http://127.0.0.1", raise_server_exceptions=False) as client:
        resp = client.post(
            "/api/v1/reviews",
            json={
                "collection_id": c1,
                "presented_query_asset_id": a1,
                "presented_candidate_asset_id": a2,
                "physical_unit_relationship": "unknown",
                "product_model_relationship": "unknown",
                "visual_relationship": "unknown",
                "assessment_quality": "sufficient",
            },
        )
        assert resp.status_code == 500
        assert "simulated pointer failure" not in resp.text
    monkeypatch.undo()

    conn = open_connection(app_config)
    try:
        assert conn.execute("SELECT COUNT(*) FROM review_events").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM review_pair_current").fetchone()[0] == 0
    finally:
        conn.close()


def test_spa_static_serving_does_not_swallow_api_routes(
    app_config: VisualReviewAppConfig, tmp_path: Path
) -> None:
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<html><body>SPA</body></html>", encoding="utf-8")
    app = create_app(app_config, spa_dist_dir=dist)
    with TestClient(app, base_url="http://127.0.0.1") as client:
        assert client.get("/collections").status_code == 200
        assert "SPA" in client.get("/collections").text
        assert client.get("/api/v1/healthz").status_code == 200
        assert client.get("/api/v1/nonexistent").status_code == 404
        assert "SPA" not in client.get("/api/v1/nonexistent").text
        assert "SPA" not in client.get("/api/unknown").text
        assert StaleSupersessionError.http_status == 409
