"""V5 regression hardening: synthetic benchmark, migrations 0001/0002->0003, review edge cases."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from adaptivevision.visual_review.api import create_app
from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import (
    initialize_database,
    open_connection,
    run_migrations,
)
from adaptivevision.visual_review.errors import DatabaseError
from adaptivevision.visual_review.evaluation.benchmark import _evaluate_fixture_set
from adaptivevision.visual_review.evaluation.synthetic_fixtures import (
    LABEL_SEMANTICS_NOTICE,
    generate_synthetic_fixture_set,
)
from adaptivevision.visual_review.indexing import IndexBuilder
from adaptivevision.visual_review.repositories import (
    EVIDENCE_CODES,
    ReviewRepository,
    canonicalize_pair,
)
from adaptivevision.visual_review.retrieval.dinov2_client import (
    WorkerAssetInput,
    WorkerRunOutput,
)
from adaptivevision.visual_review.retrieval.fingerprints import (
    compute_canonical_pixel_sha256,
    compute_dhash_64,
    compute_phash_64,
)
from adaptivevision.visual_review.services import CollectionService, IngestionService
from adaptivevision.visual_review.storage import sha256_file_stream

from conftest import make_image_bytes

_MIGRATIONS_DIR = (
    Path(__file__).resolve().parents[2]
    / "src"
    / "adaptivevision"
    / "visual_review"
    / "migrations"
)


def _fake_extractor(
    collection_id: str,
    generation_id: str,
    assets: list[WorkerAssetInput] | tuple[WorkerAssetInput, ...],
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


def test_synthetic_fixture_determinism_and_label_semantics(tmp_path: Path) -> None:
    d1 = tmp_path / "s1"
    d2 = tmp_path / "s2"
    d3 = tmp_path / "s3"
    items1 = generate_synthetic_fixture_set(d1, seed=20261229)
    items2 = generate_synthetic_fixture_set(d2, seed=20261229)
    items3 = generate_synthetic_fixture_set(d3, seed=999)

    assert len(items1) == 40
    assert "NOT physical-unit identity ground truth" in LABEL_SEMANTICS_NOTICE
    assert [
        (x.asset_id, x.image_id, x.content_sha256, x.transform_type) for x in items1
    ] == [(x.asset_id, x.image_id, x.content_sha256, x.transform_type) for x in items2]
    assert [x.content_sha256 for x in items1] != [x.content_sha256 for x in items3]

    # Exact-byte duplicate matches raw SHA; lossless WebP matches canonical pixel SHA only.
    by_id = {x.image_id: x for x in items1}
    anchor = by_id["src_01_anchor_png"]
    exact_dup = by_id["src_01_exact_byte_dup"]
    lossless_webp = by_id["src_01_lossless_webp"]
    assert exact_dup.content_sha256 == anchor.content_sha256
    assert lossless_webp.content_sha256 != anchor.content_sha256
    px_anchor = compute_canonical_pixel_sha256(d1 / anchor.object_relpath).digest_sha256
    px_webp = compute_canonical_pixel_sha256(d1 / lossless_webp.object_relpath).digest_sha256
    assert px_anchor == px_webp

    # Evaluate scoring logic deterministically with synthetic L2-normalized vectors.
    px_map = {x.asset_id: compute_canonical_pixel_sha256(d1 / x.object_relpath).digest_sha256 for x in items1}
    ph_map = {x.asset_id: compute_phash_64(d1 / x.object_relpath) for x in items1}
    dh_map = {x.asset_id: compute_dhash_64(d1 / x.object_relpath) for x in items1}
    rng = np.random.default_rng(42)
    vecs = rng.standard_normal((len(items1), 384)).astype(np.float32)
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)
    res = _evaluate_fixture_set(
        items=items1,
        canonical_pixel_map=px_map,
        phash_map=ph_map,
        dhash_map=dh_map,
        embeddings=vecs,
        top_k_per_channel=10,
        top_k_final=10,
        block_size=8,
    )
    all_scope = res["label_scope_all_same_source_group"]
    tx_scope = res["label_scope_transformed_only_excluding_exact_and_reencoded"]
    assert all_scope["exact_raw_sha256"]["covered_relevant_pairs"] == 4
    assert all_scope["canonical_pixel_sha256"]["covered_relevant_pairs"] == 8
    assert tx_scope["exact_raw_sha256"]["covered_relevant_pairs"] == 0
    assert tx_scope["canonical_pixel_sha256"]["covered_relevant_pairs"] == 0
    assert "identity_probability" not in json.dumps(res)
    assert "confidence" not in json.dumps(res)


def test_migrations_upgrade_from_0001_and_0002_to_0003_and_rollback_on_failure(
    app_config: VisualReviewAppConfig, tmp_path: Path
) -> None:
    # Step 1: Apply only 0001, seed collection/asset rows.
    mig_0001 = tmp_path / "m1"
    mig_0001.mkdir()
    (mig_0001 / "0001_initial.sql").write_text(
        (_MIGRATIONS_DIR / "0001_initial.sql").read_text(encoding="utf-8"), encoding="utf-8"
    )
    conn = open_connection(app_config)
    try:
        assert run_migrations(conn, migrations_dir=mig_0001) == 1
        conn.execute(
            "INSERT INTO collections (collection_id, name, schema_version, created_at) VALUES (?, ?, ?, ?)",
            ("11111111-1111-4111-8111-111111111111", "Legacy", "visual_review_db_v1", "2026-12-29T00:00:00Z"),
        )
        # Upgrade 0001 -> 0002.
        mig_0002 = tmp_path / "m2"
        mig_0002.mkdir()
        for name in ("0001_initial.sql", "0002_index_generations.sql"):
            (mig_0002 / name).write_text((_MIGRATIONS_DIR / name).read_text(encoding="utf-8"), encoding="utf-8")
        assert run_migrations(conn, migrations_dir=mig_0002) == 2

        # Broken 0003 rolls back atomically leaving user_version = 2.
        mig_bad = tmp_path / "m_bad"
        mig_bad.mkdir()
        for name in ("0001_initial.sql", "0002_index_generations.sql"):
            (mig_bad / name).write_text((_MIGRATIONS_DIR / name).read_text(encoding="utf-8"), encoding="utf-8")
        (mig_bad / "0003_pairwise_reviews.sql").write_text(
            "CREATE TABLE partial_should_rollback (id TEXT PRIMARY KEY) STRICT;\nTHIS IS INVALID SQL;\n",
            encoding="utf-8",
        )
        with pytest.raises(DatabaseError):
            run_migrations(conn, migrations_dir=mig_bad)
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 2
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        assert "partial_should_rollback" not in tables

        # Real upgrade 0002 -> 0003 preserves existing rows.
        assert run_migrations(conn) == 3
        assert conn.execute("SELECT name FROM collections").fetchone()[0] == "Legacy"

        # DB CHECK rejects insufficient_image_quality with non-unknown relation directly.
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO review_events (
                    event_id, collection_id, pair_key, asset_id_a, asset_id_b,
                    presented_query_asset_id, presented_candidate_asset_id,
                    index_generation_id, retrieval_source, retrieval_snapshot_json,
                    physical_unit_relationship, product_model_relationship,
                    visual_relationship, assessment_quality, evidence_codes_json,
                    evidence_note, rationale, reviewer_label, supersedes_event_id,
                    idempotency_key, request_payload_digest, schema_version, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, 'manual', NULL, 'same', 'same', 'similar',
                          'insufficient_image_quality', '[]', NULL, 'r', NULL, NULL, NULL, ?, 'review_event_v1', '2026-12-29T00:00:00Z')
                """,
                (
                    "99999999-9999-4999-8999-999999999999",
                    "11111111-1111-4111-8111-111111111111",
                    "0" * 64,
                    "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
                    "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
                    "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
                    "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
                    "1" * 64,
                ),
            )
    finally:
        conn.close()


def test_review_ontology_snapshots_supersession_pagination_and_empty_export(
    app_config: VisualReviewAppConfig,
) -> None:
    initialize_database(app_config)
    cs = CollectionService(app_config)
    ing = IngestionService(app_config)
    c1 = cs.create_collection(name="C1")
    c2 = cs.create_collection(name="C2")
    a1 = ing.ingest_stream(
        collection_id=c1.collection_id,
        chunks=iter([make_image_bytes("PNG", size=(24, 24), color=(10, 20, 30))]),
        original_filename="a1.png",
    ).asset.asset_id
    a2 = ing.ingest_stream(
        collection_id=c1.collection_id,
        chunks=iter([make_image_bytes("PNG", size=(24, 24), color=(40, 50, 60))]),
        original_filename="a2.png",
    ).asset.asset_id
    a3 = ing.ingest_stream(
        collection_id=c1.collection_id,
        chunks=iter([make_image_bytes("PNG", size=(24, 24), color=(70, 80, 90))]),
        original_filename="a3.png",
    ).asset.asset_id
    b1 = ing.ingest_stream(
        collection_id=c2.collection_id,
        chunks=iter([make_image_bytes("PNG", size=(24, 24), color=(100, 110, 120))]),
        original_filename="b1.png",
    ).asset.asset_id
    b2 = ing.ingest_stream(
        collection_id=c2.collection_id,
        chunks=iter([make_image_bytes("PNG", size=(24, 24), color=(130, 140, 150))]),
        original_filename="b2.png",
    ).asset.asset_id

    gen_c1 = IndexBuilder(app_config, embedding_extractor=_fake_extractor).build_and_activate(c1.collection_id)
    gen_c2 = IndexBuilder(app_config, embedding_extractor=_fake_extractor).build_and_activate(c2.collection_id)

    app = create_app(app_config)
    with TestClient(app, base_url="http://127.0.0.1") as client:
        # 0-event export determinism & checksum.
        empty_exp = client.get(f"/api/v1/collections/{c1.collection_id}/reviews/export")
        assert empty_exp.status_code == 200
        assert empty_exp.headers["x-export-record-count"] == "0"
        empty_manifest = json.loads(empty_exp.text.splitlines()[0])
        assert empty_manifest["record_count"] == 0
        assert empty_manifest["current_pair_count"] == 0
        assert empty_manifest["content_sha256"] == hashlib.sha256(b"").hexdigest()

        # Self-pair & invalid pagination.
        sp = client.post(
            "/api/v1/reviews",
            json={
                "collection_id": c1.collection_id,
                "presented_query_asset_id": a1,
                "presented_candidate_asset_id": a1,
                "physical_unit_relationship": "unknown",
                "product_model_relationship": "unknown",
                "visual_relationship": "unknown",
                "assessment_quality": "sufficient",
            },
        )
        assert sp.status_code == 422
        assert sp.json()["error"]["code"] == "INVALID_PAIR"
        assert client.get(f"/api/v1/collections/{c1.collection_id}/reviews?limit=0").status_code == 422
        assert client.get(f"/api/v1/collections/{c1.collection_id}/reviews?limit=201").status_code == 422
        assert client.get(f"/api/v1/collections/{c1.collection_id}/review-events?offset=-1").status_code == 422

        # All ontology forbidden / required combinations via API.
        for bad_dims in [
            {"assessment_quality": "insufficient_image_quality", "physical_unit_relationship": "same", "product_model_relationship": "same", "visual_relationship": "similar", "rationale": "x", "evidence_codes": ["distinct_serial_or_identifier"]},
            {"assessment_quality": "insufficient_image_quality", "physical_unit_relationship": "unknown", "product_model_relationship": "different", "visual_relationship": "unknown", "rationale": "x"},
            {"assessment_quality": "sufficient", "physical_unit_relationship": "same", "product_model_relationship": "different", "visual_relationship": "similar", "rationale": "x", "evidence_codes": ["distinct_physical_markings"]},
            {"assessment_quality": "sufficient", "physical_unit_relationship": "same", "product_model_relationship": "same", "visual_relationship": "similar", "rationale": "missing evidence"},
            {"assessment_quality": "sufficient", "physical_unit_relationship": "unknown", "product_model_relationship": "same", "visual_relationship": "unknown"},
            {"assessment_quality": "sufficient", "physical_unit_relationship": "unknown", "product_model_relationship": "different", "visual_relationship": "unknown"},
        ]:
            resp = client.post(
                "/api/v1/reviews",
                json={
                    "collection_id": c1.collection_id,
                    "presented_query_asset_id": a1,
                    "presented_candidate_asset_id": a2,
                    **bad_dims,
                },
            )
            assert resp.status_code == 422, f"expected 422 for {bad_dims}"
            assert resp.json()["error"]["code"] == "INVALID_ONTOLOGY"

        # Valid snapshot base.
        good_snap = {
            "generation_id": gen_c1.generation_id,
            "query_asset_id": a1,
            "candidate_asset_id": a2,
            "retrieval_schema_version": "retrieval_v1",
            "retrieval_reasons": ["phash", "dinov2_cls"],
            "exact_raw_sha256_match": False,
            "canonical_pixel_sha256_match": False,
            "phash_distance": 12,
            "phash_rank": 1,
            "dinov2_cosine": 0.77,
            "dinov2_rank": 1,
            "rank_fusion_version": "rrf_k60_v1",
            "rrf_score": 0.0327,
            "fusion_rank": 1,
        }
        # Manual review WITH snapshot -> 422.
        assert client.post(
            "/api/v1/reviews",
            json={
                "collection_id": c1.collection_id,
                "presented_query_asset_id": a1,
                "presented_candidate_asset_id": a2,
                "physical_unit_relationship": "unknown",
                "product_model_relationship": "unknown",
                "visual_relationship": "unknown",
                "assessment_quality": "sufficient",
                "retrieval_source": "manual",
                "retrieval_snapshot": good_snap,
            },
        ).status_code == 422

        # Retrieval review WITHOUT snapshot -> 422.
        assert client.post(
            "/api/v1/reviews",
            json={
                "collection_id": c1.collection_id,
                "presented_query_asset_id": a1,
                "presented_candidate_asset_id": a2,
                "physical_unit_relationship": "unknown",
                "product_model_relationship": "unknown",
                "visual_relationship": "unknown",
                "assessment_quality": "sufficient",
                "retrieval_source": "retrieval",
            },
        ).status_code == 422

        # Prohibited fields in retrieval_snapshot rejected (422).
        for bad_key in ("confidence", "identity_probability", "probability", "auto_merge"):
            bad_snap = {**good_snap, bad_key: 0.99}
            r_bad = client.post(
                "/api/v1/reviews",
                json={
                    "collection_id": c1.collection_id,
                    "presented_query_asset_id": a1,
                    "presented_candidate_asset_id": a2,
                    "physical_unit_relationship": "unknown",
                    "product_model_relationship": "unknown",
                    "visual_relationship": "unknown",
                    "assessment_quality": "sufficient",
                    "retrieval_source": "retrieval",
                    "retrieval_snapshot": bad_snap,
                },
            )
            assert r_bad.status_code == 422

        # Cross-collection index generation in snapshot rejected.
        wrong_gen_snap = {**good_snap, "generation_id": gen_c2.generation_id}
        assert client.post(
            "/api/v1/reviews",
            json={
                "collection_id": c1.collection_id,
                "presented_query_asset_id": a1,
                "presented_candidate_asset_id": a2,
                "physical_unit_relationship": "unknown",
                "product_model_relationship": "unknown",
                "visual_relationship": "unknown",
                "assessment_quality": "sufficient",
                "retrieval_source": "retrieval",
                "retrieval_snapshot": wrong_gen_snap,
            },
        ).status_code == 422

        # Supersede before any active review -> 409.
        r_no_cur = client.post(
            "/api/v1/reviews",
            json={
                "collection_id": c1.collection_id,
                "presented_query_asset_id": a1,
                "presented_candidate_asset_id": a2,
                "physical_unit_relationship": "unknown",
                "product_model_relationship": "unknown",
                "visual_relationship": "unknown",
                "assessment_quality": "sufficient",
                "supersedes_event_id": "99999999-9999-4999-8999-999999999999",
            },
        )
        assert r_no_cur.status_code == 409
        assert r_no_cur.json()["error"]["code"] == "REVIEW_SUPERSESSION_CONFLICT"

        # Create valid same-physical-unit event with ALL controlled evidence codes.
        ev_same = client.post(
            "/api/v1/reviews",
            json={
                "collection_id": c1.collection_id,
                "presented_query_asset_id": a1,
                "presented_candidate_asset_id": a2,
                "physical_unit_relationship": "same",
                "product_model_relationship": "same",
                "visual_relationship": "similar",
                "assessment_quality": "sufficient",
                "evidence_codes": sorted(EVIDENCE_CODES),
                "evidence_note": "Observed serial label and wear mark.",
                "rationale": "Consistent unique markings across both views.",
                "retrieval_source": "retrieval",
                "retrieval_snapshot": good_snap,
            },
        )
        assert ev_same.status_code == 201
        ev1_id = ev_same.json()["event_id"]

        # Create review on a second pair (a1, a3) and on c2 (b1, b2).
        ev_p2 = client.post(
            "/api/v1/reviews",
            json={
                "collection_id": c1.collection_id,
                "presented_query_asset_id": a1,
                "presented_candidate_asset_id": a3,
                "physical_unit_relationship": "unknown",
                "product_model_relationship": "unknown",
                "visual_relationship": "not_similar",
                "assessment_quality": "sufficient",
            },
        )
        assert ev_p2.status_code == 201
        ev_c2 = client.post(
            "/api/v1/reviews",
            json={
                "collection_id": c2.collection_id,
                "presented_query_asset_id": b1,
                "presented_candidate_asset_id": b2,
                "physical_unit_relationship": "unknown",
                "product_model_relationship": "unknown",
                "visual_relationship": "unknown",
                "assessment_quality": "insufficient_image_quality",
            },
        )
        assert ev_c2.status_code == 201

        # Cross-pair supersession & cross-collection supersession rejected (409).
        for bad_sup in (ev_p2.json()["event_id"], ev_c2.json()["event_id"]):
            r_cross_sup = client.post(
                "/api/v1/reviews",
                json={
                    "collection_id": c1.collection_id,
                    "presented_query_asset_id": a1,
                    "presented_candidate_asset_id": a2,
                    "physical_unit_relationship": "unknown",
                    "product_model_relationship": "unknown",
                    "visual_relationship": "unknown",
                    "assessment_quality": "sufficient",
                    "supersedes_event_id": bad_sup,
                },
            )
            assert r_cross_sup.status_code == 409
            assert r_cross_sup.json()["error"]["code"] == "REVIEW_SUPERSESSION_CONFLICT"

        # Supersede pair (a1, a2) once and verify multi-pair export ordering & sanitization.
        ev_sup = client.post(
            "/api/v1/reviews",
            json={
                "collection_id": c1.collection_id,
                "presented_query_asset_id": a2,
                "presented_candidate_asset_id": a1,
                "physical_unit_relationship": "different",
                "product_model_relationship": "same",
                "visual_relationship": "similar",
                "assessment_quality": "sufficient",
                "rationale": "Corrected after closer inspection.",
                "supersedes_event_id": ev1_id,
            },
        )
        assert ev_sup.status_code == 201

        exp = client.get(f"/api/v1/collections/{c1.collection_id}/reviews/export")
        assert exp.status_code == 200
        lines = exp.text.splitlines()
        manifest = json.loads(lines[0])
        assert manifest["record_count"] == 3
        assert manifest["current_pair_count"] == 2
        events = [json.loads(line) for line in lines[1:]]
        keys = [(e["pair_key"], e["created_at"], e["event_id"]) for e in events]
        assert keys == sorted(keys)
        # Ensure original ev1 preserved unchanged and marked is_current=False.
        ev1_exp = next(e for e in events if e["event_id"] == ev1_id)
        assert ev1_exp["physical_unit_relationship"] == "same"
        assert ev1_exp["is_current"] is False
        assert "request_payload_digest" not in exp.text
        assert "object_relpath" not in exp.text
        assert str(app_config.data_root_path) not in exp.text
        k_ab, _, _ = canonicalize_pair(a1, a2)
        assert k_ab == canonicalize_pair(a2, a1)[0]

        # Ensure DB still rejects direct mutation on ReviewRepository rows.
        conn = open_connection(app_config)
        try:
            with pytest.raises(sqlite3.IntegrityError, match="append-only"):
                conn.execute("UPDATE review_events SET rationale = 'mutated'")
            assert ReviewRepository(conn).get_event(ev1_id) is not None
        finally:
            conn.close()
