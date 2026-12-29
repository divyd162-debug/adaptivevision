"""V6 tests: startup diagnostics, authoritative history status (>200 reviews), isolation."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from adaptivevision.visual_review.api import create_app
from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import initialize_database
from adaptivevision.visual_review.services import CollectionService, IngestionService, ReviewService

from conftest import make_image_bytes

_REPO_ROOT = Path(__file__).resolve().parents[2]
_LOCAL_MODEL_DIR = Path.home() / "Datasets" / "AdaptiveVision" / "models" / "facebook_dinov2-small"
_WORKER_PY = _REPO_ROOT / ".runtime" / "bdup-venv" / "bin" / "python"


def test_diagnostics_endpoint_states_and_zero_path_leakage(
    app_config: VisualReviewAppConfig, tmp_path: Path
) -> None:
    initialize_database(app_config)

    # 1. Worker not configured.
    app_unconf = create_app(app_config)
    with TestClient(app_unconf, base_url="http://127.0.0.1") as client:
        r = client.get("/api/v1/diagnostics")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ready"
        assert body["app_version"] == "0.6.0"
        assert body["loopback_only"] is True
        assert body["database"]["ready"] is True
        assert body["database"]["user_version"] == 3
        assert body["storage"]["data_root_valid"] is True
        assert body["storage"]["data_root_outside_repo"] is True
        assert body["worker"]["status"] == "not_configured"
        assert body["worker"]["offline_only"] is True
        assert str(app_config.data_root_path) not in r.text

    # 2. Invalid/missing model dir reports unavailable without leaking path.
    bad_model = tmp_path / "missing_model_secret_path"
    app_bad = create_app(app_config, worker_python=_WORKER_PY, model_dir=bad_model)
    with TestClient(app_bad, base_url="http://127.0.0.1") as client:
        r = client.get("/api/v1/diagnostics")
        assert r.status_code == 200
        body = r.json()
        assert body["worker"]["status"] == "unavailable"
        assert body["worker"]["checkpoint_verified"] is False
        assert str(bad_model) not in r.text
        assert str(_WORKER_PY) not in r.text

    # 3. Existing local verified model checkpoint reports ready (zero weights loaded).
    if _WORKER_PY.is_file() and _LOCAL_MODEL_DIR.is_dir():
        app_ok = create_app(app_config, worker_python=_WORKER_PY, model_dir=_LOCAL_MODEL_DIR)
        with TestClient(app_ok, base_url="http://127.0.0.1") as client:
            r = client.get("/api/v1/diagnostics")
            assert r.status_code == 200
            body = r.json()
            assert body["worker"]["status"] == "ready"
            assert body["worker"]["interpreter_ready"] is True
            assert body["worker"]["model_dir_ready"] is True
            assert body["worker"]["checkpoint_verified"] is True
            assert str(_LOCAL_MODEL_DIR) not in r.text
            assert str(_WORKER_PY) not in r.text


def test_authoritative_history_is_current_across_pagination_beyond_200_reviews(
    app_config: VisualReviewAppConfig,
) -> None:
    initialize_database(app_config)
    cs = CollectionService(app_config)
    ing = IngestionService(app_config)
    rs = ReviewService(app_config)
    c1 = cs.create_collection(name="History Pagination Set")

    # 22 assets -> C(22,2) = 231 distinct unordered pairs (>200).
    asset_ids: list[str] = []
    for i in range(22):
        rec = ing.ingest_stream(
            collection_id=c1.collection_id,
            chunks=iter([make_image_bytes("PNG", size=(16, 16), color=(i * 11, 255 - i * 9, i * 7))]),
            original_filename=f"h_{i:02d}.png",
        )
        asset_ids.append(rec.asset.asset_id)

    pairs: list[tuple[str, str]] = [
        (asset_ids[i], asset_ids[j])
        for i in range(len(asset_ids))
        for j in range(i + 1, len(asset_ids))
    ]

    # Create 205 reviews; supersede the first (oldest, past offset 200) and the last.
    events = []
    for idx in range(205):
        a, b = pairs[idx]
        events.append(
            rs.submit_review(
                collection_id=c1.collection_id,
                presented_query_asset_id=a,
                presented_candidate_asset_id=b,
                physical_unit_relationship="unknown",
                product_model_relationship="unknown",
                visual_relationship="unknown",
                assessment_quality="sufficient",
                evidence_codes=[],
                rationale=f"init-{idx}",
                retrieval_source="manual",
            ).event
        )

    old_a, old_b = pairs[0]
    sup_old = rs.submit_review(
        collection_id=c1.collection_id,
        presented_query_asset_id=old_b,
        presented_candidate_asset_id=old_a,
        physical_unit_relationship="different",
        product_model_relationship="same",
        visual_relationship="similar",
        assessment_quality="sufficient",
        evidence_codes=[],
        rationale="superseded-oldest",
        retrieval_source="manual",
        supersedes_event_id=events[0].event_id,
    ).event

    last_a, last_b = pairs[204]
    sup_last = rs.submit_review(
        collection_id=c1.collection_id,
        presented_query_asset_id=last_a,
        presented_candidate_asset_id=last_b,
        physical_unit_relationship="unknown",
        product_model_relationship="unknown",
        visual_relationship="not_similar",
        assessment_quality="sufficient",
        evidence_codes=[],
        rationale="superseded-latest",
        retrieval_source="manual",
        supersedes_event_id=events[204].event_id,
    ).event

    app = create_app(app_config)
    with TestClient(app, base_url="http://127.0.0.1") as client:
        # Total current pairs = 205; total immutable events = 207.
        p_cur_tail = client.get(f"/api/v1/collections/{c1.collection_id}/reviews?limit=50&offset=200")
        assert p_cur_tail.status_code == 200
        assert p_cur_tail.json()["total"] == 205
        assert len(p_cur_tail.json()["items"]) == 5
        assert all(item["is_current"] is True for item in p_cur_tail.json()["items"])

        # Walk ALL pages of review-events (limit=50 -> 5 pages).
        seen: dict[str, bool] = {}
        for offset in (0, 50, 100, 150, 200):
            resp = client.get(
                f"/api/v1/collections/{c1.collection_id}/review-events?limit=50&offset={offset}"
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body["total"] == 207
            for item in body["items"]:
                assert isinstance(item["is_current"], bool)
                seen[item["event_id"]] = item["is_current"]

        assert len(seen) == 207
        assert sum(1 for v in seen.values() if v) == 205
        assert sum(1 for v in seen.values() if not v) == 2
        assert seen[events[0].event_id] is False
        assert seen[events[204].event_id] is False
        assert seen[sup_old.event_id] is True
        assert seen[sup_last.event_id] is True

        # Pair detail history ordering (newest first) + authoritative is_current.
        pd = client.get(f"/api/v1/reviews/pairs/{events[0].pair_key}")
        assert pd.status_code == 200
        hist = pd.json()["history"]
        assert [h["event_id"] for h in hist] == [sup_old.event_id, events[0].event_id]
        assert [h["is_current"] for h in hist] == [True, False]
