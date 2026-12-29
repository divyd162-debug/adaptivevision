"""Read-only retrieval service verifying immutable index generations before search."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import open_connection
from adaptivevision.visual_review.errors import (
    AssetNotFoundError,
    CollectionNotFoundError,
    IndexCorruptError,
    IndexMissingError,
    IndexStaleError,
    RequestValidationDomainError,
)
from adaptivevision.visual_review.indexing.index_builder import (
    compute_source_manifest_digest,
    verify_generation_directory,
)
from adaptivevision.visual_review.repositories import (
    AssetRepository,
    CollectionRepository,
    IndexGenerationRecord,
    IndexRepository,
)
from adaptivevision.visual_review.retrieval import (
    NON_CONFIDENCE_DISCLOSURE,
    RANK_FUSION_VERSION,
    HybridCandidate,
    exact_blocked_cosine_topk,
    merge_hybrid_candidates,
    rank_exact_matches,
    rank_hash_candidates,
)
from adaptivevision.visual_review.storage import validate_uuid_str


@dataclass(frozen=True)
class IndexStatusResult:
    collection_id: str
    status: str  # "ready" | "missing" | "stale"
    generation: IndexGenerationRecord | None
    activated_at: str | None
    current_asset_count: int


@dataclass(frozen=True)
class SearchResult:
    collection_id: str
    query_asset_id: str
    generation_id: str
    rank_fusion_version: str | None
    score_disclosure: str
    candidates: list[HybridCandidate]


class RetrievalService:
    def __init__(self, config: VisualReviewAppConfig) -> None:
        self._config = config

    def get_index_status(self, collection_id: str) -> IndexStatusResult:
        try:
            validate_uuid_str(collection_id, field_name="collection_id")
        except ValueError as exc:
            raise CollectionNotFoundError("collection not found") from exc

        conn = open_connection(self._config)
        try:
            if CollectionRepository(conn).get(collection_id) is None:
                raise CollectionNotFoundError("collection not found")
            idx_repo = IndexRepository(conn)
            active = idx_repo.get_active_generation(collection_id)
            current_assets = idx_repo.list_all_collection_asset_digests(collection_id)
        finally:
            conn.close()

        if active is None:
            return IndexStatusResult(
                collection_id=collection_id,
                status="missing",
                generation=None,
                activated_at=None,
                current_asset_count=len(current_assets),
            )
        generation, activated_at = active
        current_digest = compute_source_manifest_digest(current_assets)
        is_stale = current_digest != generation.source_manifest_digest
        return IndexStatusResult(
            collection_id=collection_id,
            status="stale" if is_stale else "ready",
            generation=generation,
            activated_at=activated_at,
            current_asset_count=len(current_assets),
        )

    def search_collection(
        self,
        *,
        collection_id: str,
        query_asset_id: str,
        top_k_per_channel: int = 20,
        top_k_final: int = 20,
        block_size: int = 1024,
        include_fusion: bool = True,
    ) -> SearchResult:
        try:
            validate_uuid_str(collection_id, field_name="collection_id")
        except ValueError as exc:
            raise CollectionNotFoundError("collection not found") from exc
        try:
            validate_uuid_str(query_asset_id, field_name="query_asset_id")
        except ValueError as exc:
            raise AssetNotFoundError("query asset not found") from exc
        if (
            top_k_per_channel < 1
            or top_k_per_channel > 200
            or top_k_final < 1
            or top_k_final > 200
            or block_size < 1
            or block_size > 16384
        ):
            raise RequestValidationDomainError("invalid search parameters")

        conn = open_connection(self._config)
        try:
            if CollectionRepository(conn).get(collection_id) is None:
                raise CollectionNotFoundError("collection not found")
            asset = AssetRepository(conn).get(query_asset_id)
            if asset is None or asset.collection_id != collection_id:
                raise AssetNotFoundError("query asset not found in collection")
            idx_repo = IndexRepository(conn)
            active = idx_repo.get_active_generation(collection_id)
            current_assets = idx_repo.list_all_collection_asset_digests(collection_id)
            if active is None:
                raise IndexMissingError("no active index generation for collection")
            generation, _ = active
            current_digest = compute_source_manifest_digest(current_assets)
            if current_digest != generation.source_manifest_digest:
                raise IndexStaleError("active index generation does not match current collection assets")
            members = idx_repo.list_members(generation.generation_id)
        finally:
            conn.close()

        gen_dir = self._config.object_store_path / generation.generation_relpath
        if not gen_dir.resolve(strict=False).is_relative_to(self._config.object_store_path):
            raise IndexCorruptError("index generation path escaped object store")
        verify_generation_directory(
            gen_dir,
            expected_generation_id=generation.generation_id,
            expected_manifest_sha256=generation.manifest_sha256,
        )

        ordered_ids = [m.asset_id for m in members]
        if len(ordered_ids) != generation.asset_count or query_asset_id not in ordered_ids:
            raise IndexCorruptError("query asset missing from active index members")

        raw_digests = {m.asset_id: m.content_sha256 for m in members}
        px_digests = {m.asset_id: m.canonical_pixel_sha256 for m in members}
        phashes = {m.asset_id: m.phash_hex for m in members}
        dhashes = {m.asset_id: m.dhash_hex for m in members}

        exact_raw = rank_exact_matches(
            query_asset_id=query_asset_id,
            query_digest=raw_digests[query_asset_id],
            gallery_digests=raw_digests,
        )
        exact_px = rank_exact_matches(
            query_asset_id=query_asset_id,
            query_digest=px_digests[query_asset_id],
            gallery_digests=px_digests,
        )
        ph_cands = rank_hash_candidates(
            query_asset_id=query_asset_id,
            gallery_hashes=phashes,
            top_k=top_k_per_channel,
        )
        dh_cands = rank_hash_candidates(
            query_asset_id=query_asset_id,
            gallery_hashes=dhashes,
            top_k=top_k_per_channel,
        )

        emb_path = gen_dir / "dinov2_embeddings.npy"
        try:
            vectors = np.load(emb_path, mmap_mode="r", allow_pickle=False)
        except Exception as exc:
            raise IndexCorruptError("failed to open index embeddings") from exc

        q_idx = ordered_ids.index(query_asset_id)
        q_vec = np.array(vectors[q_idx], dtype=np.float32, copy=True)
        vec_cands = exact_blocked_cosine_topk(
            query_vector=q_vec,
            gallery_vectors=vectors,
            gallery_asset_ids=ordered_ids,
            query_asset_id=query_asset_id,
            top_k=top_k_per_channel,
            block_size=block_size,
            expected_dim=generation.vector_dim,
        )

        merged = merge_hybrid_candidates(
            query_asset_id=query_asset_id,
            exact_raw_matches=exact_raw,
            canonical_pixel_matches=exact_px,
            phash_candidates=ph_cands,
            dhash_candidates=dh_cands,
            dinov2_candidates=vec_cands,
            top_k_final=top_k_final,
            include_fusion=include_fusion,
        )
        return SearchResult(
            collection_id=collection_id,
            query_asset_id=query_asset_id,
            generation_id=generation.generation_id,
            rank_fusion_version=RANK_FUSION_VERSION if include_fusion else None,
            score_disclosure=NON_CONFIDENCE_DISCLOSURE,
            candidates=merged,
        )

    def get_candidates_for_asset(
        self,
        *,
        asset_id: str,
        top_k_per_channel: int = 20,
        top_k_final: int = 20,
        include_fusion: bool = True,
    ) -> SearchResult:
        try:
            validate_uuid_str(asset_id, field_name="asset_id")
        except ValueError as exc:
            raise AssetNotFoundError("asset not found") from exc

        conn = open_connection(self._config)
        try:
            asset = AssetRepository(conn).get(asset_id)
        finally:
            conn.close()
        if asset is None:
            raise AssetNotFoundError("asset not found")

        return self.search_collection(
            collection_id=asset.collection_id,
            query_asset_id=asset_id,
            top_k_per_channel=top_k_per_channel,
            top_k_final=top_k_final,
            include_fusion=include_fusion,
        )
