"""V5.1 tests: conventional MRR@10, recall/coverage/distance stats, and >200 pair lookup."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from adaptivevision.visual_review.api import create_app
from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import initialize_database
from adaptivevision.visual_review.evaluation.benchmark import (
    _score_ranked_list,
    _summarize_non_missing_values,
)
from adaptivevision.visual_review.services import CollectionService, IngestionService, ReviewService

from conftest import make_image_bytes


def test_mrr_at_10_conventional_vs_conditional_and_hit_rate_bounds() -> None:
    # q1: first relevant at rank 1 (2 relevant targets, both inside top 10)
    # q2: first relevant at rank 3 (2 relevant targets, 1 inside top 10, 1 outside)
    # q3: relevant only at rank 11 (OUTSIDE top 10 -> miss for MRR@10 & hit_rate@10!)
    # q4: no relevant result at all (-> miss!)
    ranked = {
        "q1": ["r1a", "x1", "r1b", "dist_a", "x3", "x4", "x5", "x6", "x7", "x8"],
        "q2": ["x1", "dist_a", "r2a", "x3", "x4", "x5", "x6", "x7", "x8", "x9", "r2b"],
        "q3": [f"x{i}" for i in range(1, 11)] + ["r3a"],
        "q4": [f"x{i}" for i in range(1, 11)],
    }
    relevant = {
        "q1": {"r1a", "r1b"},
        "q2": {"r2a", "r2b"},
        "q3": {"r3a"},
        "q4": {"r4a"},
    }
    res = _score_ranked_list(
        query_ids=["q1", "q2", "q3", "q4"],
        ranked_by_query=ranked,
        relevant_by_query=relevant,
        distractor_ids={"dist_a"},
    )
    assert res["single_relevant_target_per_query"] is False
    # Conventional MRR@10 over ALL 4 queries: (1.0 + 1/3 + 0.0 + 0.0) / 4 = 1/3
    assert res["mrr_at_10"] == pytest.approx(round((1.0 + 1.0 / 3.0) / 4.0, 6))
    # Conditional MRR@10 over 2 hitting queries only: (1.0 + 1/3) / 2 = 2/3
    assert res["conditional_mrr_at_10"] == pytest.approx(round((1.0 + 1.0 / 3.0) / 2.0, 6))
    assert res["query_hit_count_at_10"] == 2
    assert res["query_hit_rate_at_10"] == 0.5
    # Fundamental bound: conventional MRR@10 <= query_hit_rate_at_10
    assert res["mrr_at_10"] <= res["query_hit_rate_at_10"]
    assert res["conditional_mrr_at_10"] > res["mrr_at_10"]
    # Per-query recall@10 averaged: (2/2 + 1/2 + 0/1 + 0/1) / 4 = 0.375
    assert res["recall_at_k"]["recall@10"] == pytest.approx(0.375)
    # Returned-set coverage counts rank 11 hit in q2 & q3: (2 + 2 + 1 + 0) / 6 = 5/6
    assert res["covered_relevant_pairs"] == 5
    assert res["total_relevant_pairs"] == 6
    assert res["pair_recall_coverage_in_returned_set"] == pytest.approx(round(5 / 6, 6))
    # Distractor "dist_a" appears in top-5 of q1 and q2 only -> 2/4 = 0.5
    assert res["distractor_in_top5_query_rate"] == 0.5


def test_single_target_equivalence_and_all_misses() -> None:
    res = _score_ranked_list(
        query_ids=["q1", "q2"],
        ranked_by_query={"q1": ["d1", "t1"], "q2": ["d1", "d2"]},
        relevant_by_query={"q1": {"t1"}, "q2": {"t2"}},
        distractor_ids={"d1"},
    )
    assert res["single_relevant_target_per_query"] is True
    assert res["recall_at_k"]["recall@10"] == res["query_hit_rate_at_10"] == 0.5
    assert res["mrr_at_10"] == 0.25
    assert res["conditional_mrr_at_10"] == 0.5
    assert res["mrr_at_10"] <= res["query_hit_rate_at_10"]

    all_miss = _score_ranked_list(
        query_ids=["q1", "q2"],
        ranked_by_query={"q1": ["d1"], "q2": ["d2"]},
        relevant_by_query={"q1": {"t1"}, "q2": {"t2"}},
        distractor_ids=set(),
    )
    assert all_miss["mrr_at_10"] == 0.0
    assert all_miss["conditional_mrr_at_10"] is None
    assert all_miss["query_hit_rate_at_10"] == 0.0


def test_non_missing_distance_stats_do_not_impute_zeros() -> None:
    stats = _summarize_non_missing_values(
        [4, None, 10, None],
        unit="hamming_distance_bits_0_to_64",
        direction="lower_is_better",
        scope="test",
    )
    assert stats["present_count"] == 2
    assert stats["missing_count"] == 2
    assert stats["mean"] == 7.0
    assert stats["min"] == 4.0
    assert stats["max"] == 10.0

    empty_stats = _summarize_non_missing_values(
        [None, None],
        unit="hamming_distance_bits_0_to_64",
        direction="lower_is_better",
        scope="test",
    )
    assert empty_stats["present_count"] == 0
    assert empty_stats["missing_count"] == 2
    assert empty_stats["mean"] is None
    assert empty_stats["min"] is None
    assert empty_stats["max"] is None


def test_targeted_pair_lookup_beyond_200_reviews(app_config: VisualReviewAppConfig) -> None:
    initialize_database(app_config)
    cs = CollectionService(app_config)
    ing = IngestionService(app_config)
    rs = ReviewService(app_config)
    c1 = cs.create_collection(name="Large Review Set")
    c2 = cs.create_collection(name="Other Collection")

    # 22 assets give C(22, 2) = 231 distinct unordered pairs (> 200).
    asset_ids: list[str] = []
    for i in range(22):
        rec = ing.ingest_stream(
            collection_id=c1.collection_id,
            chunks=iter([make_image_bytes("PNG", size=(16, 16), color=(i * 10, i * 5, 255 - i * 8))]),
            original_filename=f"a_{i:02d}.png",
        )
        asset_ids.append(rec.asset.asset_id)

    pairs: list[tuple[str, str]] = []
    for i in range(len(asset_ids)):
        for j in range(i + 1, len(asset_ids)):
            pairs.append((asset_ids[i], asset_ids[j]))

    # Create 205 reviews; the first created pair (oldest updated_at) falls past offset 200!
    created_events = []
    for idx in range(205):
        a, b = pairs[idx]
        res = rs.submit_review(
            collection_id=c1.collection_id,
            presented_query_asset_id=a,
            presented_candidate_asset_id=b,
            physical_unit_relationship="unknown",
            product_model_relationship="unknown",
            visual_relationship="unknown",
            assessment_quality="sufficient",
            evidence_codes=[],
            rationale=f"review-{idx}",
            retrieval_source="manual",
        )
        created_events.append((a, b, res.event))

    target_a, target_b, target_ev = created_events[0]
    unreviewed_a, unreviewed_b = pairs[210]

    app = create_app(app_config)
    with TestClient(app, base_url="http://127.0.0.1") as client:
        # Confirm target pair is NOT present in the first 200 current reviews!
        first_200 = client.get(f"/api/v1/collections/{c1.collection_id}/reviews?limit=200&offset=0")
        assert first_200.status_code == 200
        assert first_200.json()["total"] == 205
        first_200_keys = {item["pair_key"] for item in first_200.json()["items"]}
        assert target_ev.pair_key not in first_200_keys

        # Targeted lookup finds it directly in BOTH forward and reversed asset order!
        fwd = client.get(
            f"/api/v1/collections/{c1.collection_id}/reviews/lookup",
            params={"asset_id_1": target_a, "asset_id_2": target_b},
        )
        rev = client.get(
            f"/api/v1/collections/{c1.collection_id}/reviews/lookup",
            params={"asset_id_1": target_b, "asset_id_2": target_a},
        )
        assert fwd.status_code == 200
        assert rev.status_code == 200
        assert fwd.json()["pair_key"] == target_ev.pair_key
        assert rev.json()["pair_key"] == target_ev.pair_key
        assert fwd.json()["current_event"]["event_id"] == target_ev.event_id

        # Unreviewed pair -> 404 REVIEW_NOT_FOUND.
        miss = client.get(
            f"/api/v1/collections/{c1.collection_id}/reviews/lookup",
            params={"asset_id_1": unreviewed_a, "asset_id_2": unreviewed_b},
        )
        assert miss.status_code == 404
        assert miss.json()["error"]["code"] == "REVIEW_NOT_FOUND"

        # Wrong collection -> 404 REVIEW_NOT_FOUND.
        wrong_col = client.get(
            f"/api/v1/collections/{c2.collection_id}/reviews/lookup",
            params={"asset_id_1": target_a, "asset_id_2": target_b},
        )
        assert wrong_col.status_code == 404
        assert wrong_col.json()["error"]["code"] == "REVIEW_NOT_FOUND"

        # Self-pair -> 422 INVALID_PAIR.
        self_p = client.get(
            f"/api/v1/collections/{c1.collection_id}/reviews/lookup",
            params={"asset_id_1": target_a, "asset_id_2": target_a},
        )
        assert self_p.status_code == 422
        assert self_p.json()["error"]["code"] == "INVALID_PAIR"

        # Superseding that >200th pair succeeds and preserves history!
        sup = client.post(
            "/api/v1/reviews",
            json={
                "collection_id": c1.collection_id,
                "presented_query_asset_id": target_b,
                "presented_candidate_asset_id": target_a,
                "physical_unit_relationship": "different",
                "product_model_relationship": "same",
                "visual_relationship": "similar",
                "assessment_quality": "sufficient",
                "rationale": "Updated past 200 reviews.",
                "supersedes_event_id": target_ev.event_id,
            },
        )
        assert sup.status_code == 201
        after = client.get(
            f"/api/v1/collections/{c1.collection_id}/reviews/lookup",
            params={"asset_id_1": target_a, "asset_id_2": target_b},
        )
        assert after.status_code == 200
        assert after.json()["current_event"]["event_id"] == sup.json()["event_id"]
        assert len(after.json()["history"]) == 2
