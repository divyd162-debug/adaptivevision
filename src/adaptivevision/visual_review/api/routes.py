"""Typed `/api/v1` endpoints for V2 collections and secure image ingestion."""

from __future__ import annotations

from fastapi import APIRouter, File, Query, Request, UploadFile, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import DB_SCHEMA_VERSION
from adaptivevision.visual_review.repositories import CollectionRecord
from adaptivevision.visual_review.services import (
    AssetWithDuplicateInfo,
    CollectionService,
    IngestionService,
    RetrievalService,
    SearchResult,
)
from adaptivevision.visual_review.validation import CANONICAL_EXTENSIONS

router = APIRouter()
_UPLOAD_CHUNK_SIZE = 65536


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: str
    schema_version: str
    config_schema_version: str
    bind_host: str
    bind_port: int


class CreateCollectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)


class CollectionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    collection_id: str
    name: str
    description: str | None
    schema_version: str
    created_at: str


class CollectionListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    items: list[CollectionResponse]
    total: int
    limit: int
    offset: int


class AssetResponse(BaseModel):
    """Asset metadata returned to clients (never exposes local filesystem paths)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    asset_id: str
    collection_id: str
    content_sha256: str
    original_filename: str
    detected_format: str
    width: int
    height: int
    file_size_bytes: int
    exif_orientation: int | None
    exact_duplicate_candidate: bool
    exact_duplicate_candidate_count: int
    created_at: str


class AssetListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    items: list[AssetResponse]
    total: int
    limit: int
    offset: int


def _to_collection_response(record: CollectionRecord) -> CollectionResponse:
    return CollectionResponse(
        collection_id=record.collection_id,
        name=record.name,
        description=record.description,
        schema_version=record.schema_version,
        created_at=record.created_at,
    )


def _to_asset_response(info: AssetWithDuplicateInfo) -> AssetResponse:
    rec = info.asset
    return AssetResponse(
        asset_id=rec.asset_id,
        collection_id=rec.collection_id,
        content_sha256=rec.content_sha256,
        original_filename=rec.original_filename,
        detected_format=rec.detected_format,
        width=rec.width,
        height=rec.height,
        file_size_bytes=rec.file_size_bytes,
        exif_orientation=rec.exif_orientation,
        exact_duplicate_candidate=info.exact_duplicate_candidate_count > 0,
        exact_duplicate_candidate_count=info.exact_duplicate_candidate_count,
        created_at=rec.created_at,
    )


@router.get("/healthz", response_model=HealthResponse)
def healthz(request: Request) -> HealthResponse:
    cfg: VisualReviewAppConfig = request.app.state.config
    return HealthResponse(
        status="ok",
        schema_version=DB_SCHEMA_VERSION,
        config_schema_version=cfg.config_schema_version,
        bind_host=cfg.bind_host,
        bind_port=cfg.bind_port,
    )


@router.post(
    "/collections",
    response_model=CollectionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_collection(
    payload: CreateCollectionRequest, request: Request
) -> CollectionResponse:
    service: CollectionService = request.app.state.collection_service
    record = service.create_collection(name=payload.name, description=payload.description)
    return _to_collection_response(record)


@router.get("/collections", response_model=CollectionListResponse)
def list_collections(
    request: Request,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> CollectionListResponse:
    service: CollectionService = request.app.state.collection_service
    items, total = service.list_collections(limit=limit, offset=offset)
    return CollectionListResponse(
        items=[_to_collection_response(r) for r in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/collections/{collection_id}", response_model=CollectionResponse)
def get_collection(collection_id: str, request: Request) -> CollectionResponse:
    service: CollectionService = request.app.state.collection_service
    return _to_collection_response(service.get_collection(collection_id))


@router.post(
    "/collections/{collection_id}/assets",
    response_model=AssetResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_asset(
    collection_id: str,
    request: Request,
    file: UploadFile = File(...),
) -> AssetResponse:
    """Stream one multipart image upload into staging, validate, store, and record."""
    cfg: VisualReviewAppConfig = request.app.state.config
    ingestion: IngestionService = request.app.state.ingestion_service
    try:
        ingestion.ensure_collection_exists(collection_id)
        with ingestion.store.open_staging_writer(
            max_file_bytes=cfg.max_file_bytes
        ) as writer:
            while True:
                chunk = await file.read(_UPLOAD_CHUNK_SIZE)
                if not chunk:
                    break
                writer.write(chunk)
            staged = writer.finish()

        # Client MIME header (file.content_type) is deliberately ignored.
        info = ingestion.finalize_staged_upload(
            collection_id=collection_id,
            staged=staged,
            original_filename=file.filename,
        )
        return _to_asset_response(info)
    finally:
        await file.close()


@router.get("/collections/{collection_id}/assets", response_model=AssetListResponse)
def list_collection_assets(
    collection_id: str,
    request: Request,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> AssetListResponse:
    ingestion: IngestionService = request.app.state.ingestion_service
    items, total = ingestion.list_assets(
        collection_id=collection_id, limit=limit, offset=offset
    )
    return AssetListResponse(
        items=[_to_asset_response(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/assets/{asset_id}", response_model=AssetResponse)
def get_asset(asset_id: str, request: Request) -> AssetResponse:
    ingestion: IngestionService = request.app.state.ingestion_service
    return _to_asset_response(ingestion.get_asset(asset_id))


class IndexStatusResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    collection_id: str
    status: str
    generation_id: str | None
    manifest_sha256: str | None
    asset_count: int | None
    current_asset_count: int
    vector_dim: int | None
    vector_dtype: str | None
    canonical_pixel_hash_version: str | None
    alpha_composite_policy: str | None
    icc_color_policy: str | None
    phash_version: str | None
    dhash_version: str | None
    dinov2_model_revision: str | None
    dinov2_checkpoint_sha256: str | None
    rank_fusion_version: str | None
    created_at: str | None
    activated_at: str | None


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    query_asset_id: str = Field(min_length=1, max_length=64)
    top_k_per_channel: int = Field(default=20, ge=1, le=200)
    top_k_final: int = Field(default=20, ge=1, le=200)
    block_size: int = Field(default=1024, ge=1, le=16384)
    include_fusion: bool = True


class RetrievalCandidateResponse(BaseModel):
    """Per-channel evidence (never contains identity_probability or confidence)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    asset_id: str
    retrieval_reasons: list[str]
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


class SearchResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    collection_id: str
    query_asset_id: str
    generation_id: str
    rank_fusion_version: str | None
    score_disclosure: str
    candidates: list[RetrievalCandidateResponse]


def _to_search_response(res: SearchResult) -> SearchResponse:
    return SearchResponse(
        collection_id=res.collection_id,
        query_asset_id=res.query_asset_id,
        generation_id=res.generation_id,
        rank_fusion_version=res.rank_fusion_version,
        score_disclosure=res.score_disclosure,
        candidates=[
            RetrievalCandidateResponse(
                asset_id=c.asset_id,
                retrieval_reasons=list(c.retrieval_reasons),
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
                fusion_rank=c.fusion_rank,
            )
            for c in res.candidates
        ],
    )


@router.get("/collections/{collection_id}/index", response_model=IndexStatusResponse)
def get_collection_index_status(
    collection_id: str, request: Request
) -> IndexStatusResponse:
    retrieval: RetrievalService = request.app.state.retrieval_service
    st = retrieval.get_index_status(collection_id)
    gen = st.generation
    return IndexStatusResponse(
        collection_id=st.collection_id,
        status=st.status,
        generation_id=None if gen is None else gen.generation_id,
        manifest_sha256=None if gen is None else gen.manifest_sha256,
        asset_count=None if gen is None else gen.asset_count,
        current_asset_count=st.current_asset_count,
        vector_dim=None if gen is None else gen.vector_dim,
        vector_dtype=None if gen is None else gen.vector_dtype,
        canonical_pixel_hash_version=None if gen is None else gen.canonical_pixel_hash_version,
        alpha_composite_policy=None if gen is None else gen.alpha_composite_policy,
        icc_color_policy=None if gen is None else gen.icc_color_policy,
        phash_version=None if gen is None else gen.phash_version,
        dhash_version=None if gen is None else gen.dhash_version,
        dinov2_model_revision=None if gen is None else gen.dinov2_model_revision,
        dinov2_checkpoint_sha256=None if gen is None else gen.dinov2_checkpoint_sha256,
        rank_fusion_version=None if gen is None else gen.rank_fusion_version,
        created_at=None if gen is None else gen.created_at,
        activated_at=st.activated_at,
    )


@router.post("/collections/{collection_id}/search", response_model=SearchResponse)
def search_collection(
    collection_id: str, payload: SearchRequest, request: Request
) -> SearchResponse:
    retrieval: RetrievalService = request.app.state.retrieval_service
    res = retrieval.search_collection(
        collection_id=collection_id,
        query_asset_id=payload.query_asset_id,
        top_k_per_channel=payload.top_k_per_channel,
        top_k_final=payload.top_k_final,
        block_size=payload.block_size,
        include_fusion=payload.include_fusion,
    )
    return _to_search_response(res)


@router.get("/assets/{asset_id}/retrieval-candidates", response_model=SearchResponse)
def get_asset_retrieval_candidates(
    asset_id: str,
    request: Request,
    top_k_per_channel: int = Query(default=20, ge=1, le=200),
    top_k_final: int = Query(default=20, ge=1, le=200),
    include_fusion: bool = Query(default=True),
) -> SearchResponse:
    retrieval: RetrievalService = request.app.state.retrieval_service
    res = retrieval.get_candidates_for_asset(
        asset_id=asset_id,
        top_k_per_channel=top_k_per_channel,
        top_k_final=top_k_final,
        include_fusion=include_fusion,
    )
    return _to_search_response(res)


@router.get("/assets/{asset_id}/content")
def get_asset_content(asset_id: str, request: Request) -> StreamingResponse:
    ingestion: IngestionService = request.app.state.ingestion_service
    record, media_type, handle = ingestion.open_asset_content(asset_id)
    ext = CANONICAL_EXTENSIONS[record.detected_format]
    headers = {
        "Content-Disposition": f'inline; filename="{record.asset_id}{ext}"',
        "Content-Length": str(handle.file_size_bytes),
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
        "ETag": f'"{record.content_sha256}"',
    }
    return StreamingResponse(
        handle.iter_chunks(),
        media_type=media_type,
        headers=headers,
    )
