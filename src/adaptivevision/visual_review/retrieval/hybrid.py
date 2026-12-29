"""Hybrid candidate union preserving independent channel provenance and optional RRF.

Fusion rule ('rrf_k60_v1'):
  rrf_score(c) = sum_{ch where c present} 1.0 / (60 + rank_ch(c))

Raw cosine similarities and Hamming distances are NEVER blended directly.
RRF is strictly a queue/display-ordering mechanism — NEVER calibrated confidence,
identity probability, or proof of physical-unit identity.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from adaptivevision.visual_review.retrieval.exact_search import VectorCandidate
from adaptivevision.visual_review.retrieval.fingerprints import HashCandidate

RANK_FUSION_VERSION = "rrf_k60_v1"
RRF_K = 60
NON_CONFIDENCE_DISCLOSURE = (
    "Retrieval scores, Hamming distances, and rank-fusion values are candidate-discovery "
    "signals only — NOT calibrated confidence, identity probabilities, or proof of "
    "physical-unit identity."
)


@dataclass(frozen=True)
class HybridCandidate:
    asset_id: str
    retrieval_reasons: tuple[str, ...]
    exact_raw_sha256_match: bool
    exact_raw_sha256_rank: int | None
    canonical_pixel_sha256_match: bool
    canonical_pixel_sha256_rank: int | None
    phash_distance: int | None
    phash_rank: int | None
    dhash_distance: int | None
    dhash_rank: int | None
    dinov2_cosine: float | None
    dinov2_rank: int | None
    rrf_score: float | None
    fusion_rank: int | None


def merge_hybrid_candidates(
    *,
    query_asset_id: str,
    exact_raw_matches: Sequence[tuple[str, int]],
    canonical_pixel_matches: Sequence[tuple[str, int]],
    phash_candidates: Sequence[HashCandidate],
    dhash_candidates: Sequence[HashCandidate],
    dinov2_candidates: Sequence[VectorCandidate],
    top_k_final: int,
    include_fusion: bool = True,
) -> list[HybridCandidate]:
    """Union candidates across all 5 channels without discarding per-channel provenance."""
    if top_k_final < 1:
        raise ValueError("top_k_final must be >= 1")

    raw_map = {aid: r for aid, r in exact_raw_matches if aid != query_asset_id}
    px_map = {aid: r for aid, r in canonical_pixel_matches if aid != query_asset_id}
    ph_map = {c.asset_id: c for c in phash_candidates if c.asset_id != query_asset_id}
    dh_map = {c.asset_id: c for c in dhash_candidates if c.asset_id != query_asset_id}
    dv_map = {c.asset_id: c for c in dinov2_candidates if c.asset_id != query_asset_id}

    all_ids = set(raw_map) | set(px_map) | set(ph_map) | set(dh_map) | set(dv_map)
    built: list[HybridCandidate] = []

    for aid in all_ids:
        reasons: list[str] = []
        ranks_for_rrf: list[int] = []

        raw_rank = raw_map.get(aid)
        if raw_rank is not None:
            reasons.append("exact_raw_sha256")
            ranks_for_rrf.append(raw_rank)

        px_rank = px_map.get(aid)
        if px_rank is not None:
            reasons.append("canonical_pixel_sha256")
            ranks_for_rrf.append(px_rank)

        ph = ph_map.get(aid)
        if ph is not None:
            reasons.append("phash")
            ranks_for_rrf.append(ph.rank)

        dh = dh_map.get(aid)
        if dh is not None:
            reasons.append("dhash")
            ranks_for_rrf.append(dh.rank)

        dv = dv_map.get(aid)
        if dv is not None:
            reasons.append("dinov2_cls")
            ranks_for_rrf.append(dv.rank)

        rrf_score = (
            sum(1.0 / (RRF_K + r) for r in ranks_for_rrf) if include_fusion else None
        )

        built.append(
            HybridCandidate(
                asset_id=aid,
                retrieval_reasons=tuple(reasons),
                exact_raw_sha256_match=raw_rank is not None,
                exact_raw_sha256_rank=raw_rank,
                canonical_pixel_sha256_match=px_rank is not None,
                canonical_pixel_sha256_rank=px_rank,
                phash_distance=None if ph is None else ph.hamming_distance,
                phash_rank=None if ph is None else ph.rank,
                dhash_distance=None if dh is None else dh.hamming_distance,
                dhash_rank=None if dh is None else dh.rank,
                dinov2_cosine=None if dv is None else dv.cosine_similarity,
                dinov2_rank=None if dv is None else dv.rank,
                rrf_score=rrf_score,
                fusion_rank=None,
            )
        )

    if include_fusion:
        built.sort(key=lambda c: (-(c.rrf_score or 0.0), c.asset_id))
        return [
            HybridCandidate(
                asset_id=c.asset_id,
                retrieval_reasons=c.retrieval_reasons,
                exact_raw_sha256_match=c.exact_raw_sha256_match,
                exact_raw_sha256_rank=c.exact_raw_sha256_rank,
                canonical_pixel_sha256_match=c.canonical_pixel_sha256_match,
                canonical_pixel_sha256_rank=c.canonical_pixel_sha256_rank,
                phash_distance=c.phash_distance,
                phash_rank=c.phash_rank,
                dhash_distance=c.dhash_distance,
                dhash_rank=c.dhash_rank,
                dinov2_cosine=c.dinov2_cosine,
                dinov2_rank=c.dinov2_rank,
                rrf_score=c.rrf_score,
                fusion_rank=idx,
            )
            for idx, c in enumerate(built[:top_k_final], start=1)
        ]

    # Without fusion: deterministic ordering by exact matches first, then asset_id.
    built.sort(
        key=lambda c: (
            0 if c.exact_raw_sha256_match else 1,
            0 if c.canonical_pixel_sha256_match else 1,
            c.asset_id,
        )
    )
    return built[:top_k_final]
