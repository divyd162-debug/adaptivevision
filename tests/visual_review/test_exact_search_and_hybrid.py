"""V3 tests for exact blocked NumPy Top-K cosine search and hybrid RRF union."""

from __future__ import annotations

import numpy as np
import pytest

from adaptivevision.visual_review.retrieval import (
    NON_CONFIDENCE_DISCLOSURE,
    RANK_FUSION_VERSION,
    RRF_K,
    HashCandidate,
    exact_blocked_cosine_topk,
    merge_hybrid_candidates,
    validate_embedding_matrix,
)


def _norm_rows(mat: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    return (mat / norms).astype(np.float32)


def test_blocked_topk_matches_reference_and_is_block_size_invariant() -> None:
    rng = np.random.default_rng(42)
    n = 37
    dim = 384
    gallery = _norm_rows(rng.standard_normal((n, dim)).astype(np.float32))
    ids = [f"asset-{i:03d}" for i in range(n)]
    q_idx = 5
    q_id = ids[q_idx]
    q_vec = gallery[q_idx].copy()

    # Independent all-pairs reference (FP64 to avoid BLAS sdot/sgemv 1-ULP drift).
    sims_ref = gallery.astype(np.float64) @ q_vec.astype(np.float64)
    ref = sorted(
        [(float(sims_ref[i]), ids[i]) for i in range(n) if ids[i] != q_id],
        key=lambda x: (-x[0], x[1]),
    )

    for k in (5, 100):  # both smaller and larger than gallery
        baseline = None
        for block_size in (1, 2, 7, 16, 1024):
            res = exact_blocked_cosine_topk(
                query_vector=q_vec,
                gallery_vectors=gallery,
                gallery_asset_ids=ids,
                query_asset_id=q_id,
                top_k=k,
                block_size=block_size,
            )
            # Bit-identical results across every block size.
            if baseline is None:
                baseline = res
            else:
                assert res == baseline
            # Exact ID/rank parity and <= 1e-12 numeric parity against independent all-pairs ref.
            assert [r.asset_id for r in res] == [aid for _, aid in ref[:k]]
            assert [r.rank for r in res] == list(range(1, min(k, n - 1) + 1))
            for r, (ref_score, _) in zip(res, ref[:k]):
                assert abs(r.cosine_similarity - ref_score) <= 1e-12
            assert q_id not in [r.asset_id for r in res]


def test_ties_duplicates_and_validation_errors() -> None:
    dim = 384
    base = np.zeros(dim, dtype=np.float32)
    base[0] = 1.0
    ortho = np.zeros(dim, dtype=np.float32)
    ortho[1] = 1.0

    gallery = np.stack([base, base, ortho, base], axis=0)
    ids = ["id-c", "id-a", "id-d", "id-q"]
    res = exact_blocked_cosine_topk(
        query_vector=base,
        gallery_vectors=gallery,
        gallery_asset_ids=ids,
        query_asset_id="id-q",
        top_k=3,
        block_size=2,
    )
    assert [(r.asset_id, r.rank) for r in res] == [
        ("id-a", 1),
        ("id-c", 2),
        ("id-d", 3),
    ]

    with pytest.raises(ValueError, match="dim"):
        validate_embedding_matrix(np.zeros((2, 16), dtype=np.float32))
    with pytest.raises(ValueError, match="float32"):
        validate_embedding_matrix(np.zeros((2, dim), dtype=np.float64))
    bad_nan = gallery.copy()
    bad_nan[0, 0] = np.nan
    with pytest.raises(ValueError, match="non-finite"):
        validate_embedding_matrix(bad_nan)
    bad_zero = np.zeros((1, dim), dtype=np.float32)
    with pytest.raises(ValueError, match="zero-norm"):
        validate_embedding_matrix(bad_zero)
    bad_unnorm = gallery.copy()
    bad_unnorm[0, 0] = 2.0
    with pytest.raises(ValueError, match="L2-normalized"):
        validate_embedding_matrix(bad_unnorm)


def test_hybrid_union_preserves_provenance_and_computes_rrf() -> None:
    merged = merge_hybrid_candidates(
        query_asset_id="q",
        exact_raw_matches=[("q", 1), ("a", 1)],
        canonical_pixel_matches=[("a", 1), ("b", 1)],
        phash_candidates=[HashCandidate("b", 1, 2, "0" * 16), HashCandidate("c", 2, 4, "1" * 16)],
        dhash_candidates=[HashCandidate("a", 1, 0, "0" * 16)],
        dinov2_candidates=[],
        top_k_final=10,
        include_fusion=True,
    )
    assert RANK_FUSION_VERSION == "rrf_k60_v1"
    assert RRF_K == 60
    assert "NOT calibrated confidence" in NON_CONFIDENCE_DISCLOSURE
    assert "q" not in [c.asset_id for c in merged]

    by_id = {c.asset_id: c for c in merged}
    assert by_id["a"].retrieval_reasons == ("exact_raw_sha256", "canonical_pixel_sha256", "dhash")
    assert by_id["a"].dhash_distance == 0
    assert by_id["a"].rrf_score == pytest.approx(3.0 / (60 + 1))
    assert by_id["b"].retrieval_reasons == ("canonical_pixel_sha256", "phash")
    assert by_id["b"].phash_distance == 2
    assert by_id["c"].retrieval_reasons == ("phash",)
    assert [c.asset_id for c in merged] == ["a", "b", "c"]
    assert not hasattr(by_id["a"], "identity_probability")
    assert not hasattr(by_id["a"], "confidence")

    no_fusion = merge_hybrid_candidates(
        query_asset_id="q",
        exact_raw_matches=[("a", 1)],
        canonical_pixel_matches=[("b", 1)],
        phash_candidates=[HashCandidate("c", 1, 2, "0" * 16)],
        dhash_candidates=[],
        dinov2_candidates=[],
        top_k_final=10,
        include_fusion=False,
    )
    assert all(c.rrf_score is None and c.fusion_rank is None for c in no_fusion)
    assert [c.asset_id for c in no_fusion] == ["a", "b", "c"]
