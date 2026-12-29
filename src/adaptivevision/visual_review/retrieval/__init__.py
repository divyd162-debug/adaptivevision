"""V3 deterministic retrieval engine (fingerprints, Top-K, hybrid, offline worker client)."""

from adaptivevision.visual_review.retrieval.exact_search import (
    VectorCandidate,
    exact_blocked_cosine_topk,
    validate_embedding_matrix,
)
from adaptivevision.visual_review.retrieval.fingerprints import (
    ALPHA_COMPOSITE_POLICY,
    CANONICAL_PIXEL_HASH_VERSION,
    DHASH_VERSION,
    ICC_COLOR_POLICY,
    PHASH_VERSION,
    CanonicalPixelFingerprint,
    HashCandidate,
    compute_canonical_pixel_sha256,
    compute_dhash_64,
    compute_phash_64,
    hamming_distance_hex64,
    rank_exact_matches,
    rank_hash_candidates,
)
from adaptivevision.visual_review.retrieval.hybrid import (
    NON_CONFIDENCE_DISCLOSURE,
    RANK_FUSION_VERSION,
    RRF_K,
    HybridCandidate,
    merge_hybrid_candidates,
)

__all__ = [
    "ALPHA_COMPOSITE_POLICY",
    "CANONICAL_PIXEL_HASH_VERSION",
    "DHASH_VERSION",
    "ICC_COLOR_POLICY",
    "NON_CONFIDENCE_DISCLOSURE",
    "PHASH_VERSION",
    "RANK_FUSION_VERSION",
    "RRF_K",
    "CanonicalPixelFingerprint",
    "HashCandidate",
    "HybridCandidate",
    "VectorCandidate",
    "compute_canonical_pixel_sha256",
    "compute_dhash_64",
    "compute_phash_64",
    "exact_blocked_cosine_topk",
    "hamming_distance_hex64",
    "merge_hybrid_candidates",
    "rank_exact_matches",
    "rank_hash_candidates",
    "validate_embedding_matrix",
]
