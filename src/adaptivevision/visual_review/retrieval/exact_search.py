"""Exact bounded-memory blocked NumPy Top-K cosine search (no FAISS/ANN)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

EXPECTED_EMBEDDING_DIM = 384
_NORM_TOL = 1e-4


@dataclass(frozen=True)
class VectorCandidate:
    asset_id: str
    rank: int
    cosine_similarity: float


def validate_embedding_matrix(
    vectors: np.ndarray,
    *,
    expected_dim: int = EXPECTED_EMBEDDING_DIM,
    norm_tol: float = _NORM_TOL,
) -> None:
    """Validate 2-D finite L2-normalized FP32 embedding matrix."""
    if not isinstance(vectors, np.ndarray):
        raise ValueError("embeddings must be a NumPy ndarray")
    if vectors.ndim != 2:
        raise ValueError(f"embeddings must be 2-D, got shape {vectors.shape}")
    if vectors.shape[1] != expected_dim:
        raise ValueError(f"expected embedding dim {expected_dim}, got {vectors.shape[1]}")
    if vectors.dtype != np.float32:
        raise ValueError(f"expected float32 embeddings, got {vectors.dtype}")
    if vectors.shape[0] == 0:
        return
    if not np.all(np.isfinite(vectors)):
        raise ValueError("embeddings contain non-finite values")
    norms = np.linalg.norm(vectors, axis=1)
    if np.any(norms <= 1e-12):
        raise ValueError("embeddings contain zero-norm vector")
    if np.any(np.abs(norms - 1.0) > norm_tol):
        raise ValueError("embeddings are not L2-normalized within tolerance")


def exact_blocked_cosine_topk(
    *,
    query_vector: np.ndarray,
    gallery_vectors: np.ndarray,
    gallery_asset_ids: Sequence[str],
    query_asset_id: str,
    top_k: int,
    block_size: int = 1024,
    expected_dim: int = EXPECTED_EMBEDDING_DIM,
) -> list[VectorCandidate]:
    """Exact cosine Top-K over normalized FP32 descriptors without allocating NxN matrix.

    Deterministic tie-breaking: (-cosine_similarity, asset_id ASC).
    Returns raw cosine similarities, never calibrated probabilities.
    """
    if top_k < 1:
        raise ValueError("top_k must be >= 1")
    if block_size < 1:
        raise ValueError("block_size must be >= 1")
    validate_embedding_matrix(gallery_vectors, expected_dim=expected_dim)
    if len(gallery_asset_ids) != gallery_vectors.shape[0]:
        raise ValueError("gallery_asset_ids length must match gallery_vectors rows")

    q = np.asarray(query_vector)
    if q.ndim != 1 or q.shape[0] != expected_dim or q.dtype != np.float32:
        raise ValueError(f"query_vector must be 1-D float32 of length {expected_dim}")
    if not np.all(np.isfinite(q)):
        raise ValueError("query_vector contains non-finite values")
    q_norm = float(np.linalg.norm(q))
    if q_norm <= 1e-12 or abs(q_norm - 1.0) > _NORM_TOL:
        raise ValueError("query_vector must be L2-normalized within tolerance")

    n_rows = gallery_vectors.shape[0]
    q64 = q.astype(np.float64)
    best: list[tuple[float, str]] = []

    for start in range(0, n_rows, block_size):
        end = min(start + block_size, n_rows)
        block = gallery_vectors[start:end]
        # Bounded (<= block_size,) FP64 row-wise accumulation eliminates BLAS
        # sdot/sgemv/dgemv 1-ULP variance across block sizes without altering
        # stored FP32 vectors or allocating an NxN matrix.
        scores = np.sum(block.astype(np.float64) * q64, axis=1)
        if not np.all(np.isfinite(scores)):
            raise ValueError("cosine computation produced non-finite value")

        local_candidates: list[tuple[float, str]] = []
        for offset in range(end - start):
            aid = gallery_asset_ids[start + offset]
            if aid == query_asset_id:
                continue
            local_candidates.append((float(scores[offset]), aid))

        if not local_candidates:
            continue
        merged = best + local_candidates
        merged.sort(key=lambda item: (-item[0], item[1]))
        best = merged[:top_k]

    return [
        VectorCandidate(asset_id=aid, rank=idx, cosine_similarity=score)
        for idx, (score, aid) in enumerate(best, start=1)
    ]
