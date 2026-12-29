"""Typed `/api/v1` endpoints for V2 collections and secure image ingestion."""

from __future__ import annotations

import json
from typing import Literal

from fastapi import APIRouter, File, Query, Request, Response, UploadFile, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import DB_SCHEMA_VERSION
from adaptivevision.visual_review.repositories import CollectionRecord, ReviewEventRecord
from adaptivevision.visual_review.services import (
    AssetWithDuplicateInfo,
    AuditExportService,
    CollectionService,
    IngestionService,
    RetrievalService,
    ReviewService,
    SearchResult,
    build_startup_diagnostics,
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


@router.get("/diagnostics")
def diagnostics(request: Request) -> dict[str, object]:
    """Sanitized loopback readiness diagnostics (never returns paths or env values)."""
    cfg: VisualReviewAppConfig = request.app.state.config
    return build_startup_diagnostics(
        cfg,
        worker_python=getattr(request.app.state, "worker_python", None),
        model_dir=getattr(request.app.state, "model_dir", None),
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


class RetrievalSnapshotInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    generation_id: str = Field(min_length=64, max_length=64)
    query_asset_id: str = Field(min_length=1, max_length=64)
    candidate_asset_id: str = Field(min_length=1, max_length=64)
    retrieval_schema_version: str = Field(min_length=1, max_length=64)
    retrieval_reasons: list[str]
    exact_raw_sha256_match: bool
    exact_raw_sha256_rank: int | None = None
    canonical_pixel_sha256_match: bool
    canonical_pixel_sha256_rank: int | None = None
    phash_distance: int | None = None
    phash_rank: int | None = None
    dhash_distance: int | None = None
    dhash_rank: int | None = None
    dinov2_cosine: float | None = None
    dinov2_rank: int | None = None
    rank_fusion_version: str | None = None
    rrf_score: float | None = None
    fusion_rank: int | None = None


class CreateReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    collection_id: str = Field(min_length=1, max_length=64)
    presented_query_asset_id: str = Field(min_length=1, max_length=64)
    presented_candidate_asset_id: str = Field(min_length=1, max_length=64)
    physical_unit_relationship: Literal["same", "different", "unknown"]
    product_model_relationship: Literal["same", "different", "unknown"]
    visual_relationship: Literal["similar", "not_similar", "unknown"]
    assessment_quality: Literal["sufficient", "insufficient_image_quality"]
    evidence_codes: list[str] = Field(default_factory=list)
    evidence_note: str | None = Field(default=None, max_length=1000)
    rationale: str | None = Field(default=None, max_length=4000)
    reviewer_label: str | None = Field(default=None, max_length=100)
    retrieval_source: Literal["retrieval", "manual"] = "manual"
    retrieval_snapshot: RetrievalSnapshotInput | None = None
    supersedes_event_id: str | None = Field(default=None, max_length=64)
    idempotency_key: str | None = Field(default=None, max_length=128)


class ReviewEventResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    event_id: str
    collection_id: str
    pair_key: str
    asset_id_a: str
    asset_id_b: str
    presented_query_asset_id: str
    presented_candidate_asset_id: str
    index_generation_id: str | None
    retrieval_source: str
    retrieval_snapshot: dict[str, object] | None
    physical_unit_relationship: str
    product_model_relationship: str
    visual_relationship: str
    assessment_quality: str
    evidence_codes: list[str]
    evidence_note: str | None
    rationale: str | None
    reviewer_label: str | None
    supersedes_event_id: str | None
    schema_version: str
    created_at: str
    replayed: bool = False
    is_current: bool | None = None


class PairReviewResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    pair_key: str
    collection_id: str
    asset_id_a: str
    asset_id_b: str
    current_event: ReviewEventResponse
    history: list[ReviewEventResponse]


class ReviewListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    items: list[ReviewEventResponse]
    total: int
    limit: int
    offset: int


def _to_review_response(
    event: ReviewEventRecord,
    *,
    replayed: bool = False,
    is_current: bool | None = None,
) -> ReviewEventResponse:
    snapshot_obj = (
        None
        if event.retrieval_snapshot_json is None
        else json.loads(event.retrieval_snapshot_json)
    )
    resolved_current = event.is_current if is_current is None else is_current
    return ReviewEventResponse(
        event_id=event.event_id,
        collection_id=event.collection_id,
        pair_key=event.pair_key,
        asset_id_a=event.asset_id_a,
        asset_id_b=event.asset_id_b,
        presented_query_asset_id=event.presented_query_asset_id,
        presented_candidate_asset_id=event.presented_candidate_asset_id,
        index_generation_id=event.index_generation_id,
        retrieval_source=event.retrieval_source,
        retrieval_snapshot=snapshot_obj,
        physical_unit_relationship=event.physical_unit_relationship,
        product_model_relationship=event.product_model_relationship,
        visual_relationship=event.visual_relationship,
        assessment_quality=event.assessment_quality,
        evidence_codes=list(event.evidence_codes),
        evidence_note=event.evidence_note,
        rationale=event.rationale,
        reviewer_label=event.reviewer_label,
        supersedes_event_id=event.supersedes_event_id,
        schema_version=event.schema_version,
        created_at=event.created_at,
        replayed=replayed,
        is_current=resolved_current,
    )


@router.post(
    "/reviews",
    response_model=ReviewEventResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_review(
    payload: CreateReviewRequest, request: Request, response: Response
) -> ReviewEventResponse:
    service: ReviewService = request.app.state.review_service
    res = service.submit_review(
        collection_id=payload.collection_id,
        presented_query_asset_id=payload.presented_query_asset_id,
        presented_candidate_asset_id=payload.presented_candidate_asset_id,
        physical_unit_relationship=payload.physical_unit_relationship,
        product_model_relationship=payload.product_model_relationship,
        visual_relationship=payload.visual_relationship,
        assessment_quality=payload.assessment_quality,
        evidence_codes=payload.evidence_codes,
        evidence_note=payload.evidence_note,
        rationale=payload.rationale,
        reviewer_label=payload.reviewer_label,
        retrieval_source=payload.retrieval_source,
        retrieval_snapshot=(
            None
            if payload.retrieval_snapshot is None
            else payload.retrieval_snapshot.model_dump()
        ),
        supersedes_event_id=payload.supersedes_event_id,
        idempotency_key=payload.idempotency_key,
    )
    if res.replayed:
        response.status_code = status.HTTP_200_OK
    return _to_review_response(
        res.event,
        replayed=res.replayed,
        is_current=None if res.replayed else True,
    )


@router.get("/reviews/pairs/{pair_key}", response_model=PairReviewResponse)
def get_pair_review(pair_key: str, request: Request) -> PairReviewResponse:
    service: ReviewService = request.app.state.review_service
    detail = service.get_pair_review(pair_key)
    return PairReviewResponse(
        pair_key=detail.pair_key,
        collection_id=detail.collection_id,
        asset_id_a=detail.asset_id_a,
        asset_id_b=detail.asset_id_b,
        current_event=_to_review_response(detail.current_event),
        history=[_to_review_response(e) for e in detail.history],
    )


@router.get("/collections/{collection_id}/reviews/lookup", response_model=PairReviewResponse)
def lookup_collection_pair_review(
    collection_id: str,
    request: Request,
    asset_id_1: str = Query(min_length=1, max_length=64),
    asset_id_2: str = Query(min_length=1, max_length=64),
) -> PairReviewResponse:
    service: ReviewService = request.app.state.review_service
    detail = service.lookup_pair_review_by_assets(
        collection_id=collection_id,
        asset_id_1=asset_id_1,
        asset_id_2=asset_id_2,
    )
    return PairReviewResponse(
        pair_key=detail.pair_key,
        collection_id=detail.collection_id,
        asset_id_a=detail.asset_id_a,
        asset_id_b=detail.asset_id_b,
        current_event=_to_review_response(detail.current_event),
        history=[_to_review_response(e) for e in detail.history],
    )


@router.get("/collections/{collection_id}/reviews", response_model=ReviewListResponse)
def list_collection_reviews(
    collection_id: str,
    request: Request,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> ReviewListResponse:
    service: ReviewService = request.app.state.review_service
    items, total = service.list_current_reviews(
        collection_id=collection_id, limit=limit, offset=offset
    )
    return ReviewListResponse(
        items=[_to_review_response(e) for e in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/collections/{collection_id}/review-events", response_model=ReviewListResponse)
def list_collection_review_events(
    collection_id: str,
    request: Request,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> ReviewListResponse:
    service: ReviewService = request.app.state.review_service
    items, total = service.list_collection_events(
        collection_id=collection_id, limit=limit, offset=offset
    )
    return ReviewListResponse(
        items=[_to_review_response(e) for e in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/collections/{collection_id}/reviews/export")
def export_collection_reviews(collection_id: str, request: Request) -> Response:
    exporter: AuditExportService = request.app.state.audit_export_service
    bundle = exporter.build_jsonl_export(collection_id)
    headers = {
        "Content-Disposition": f'attachment; filename="review-audit-{bundle.collection_id}.jsonl"',
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
        "X-Export-Content-Sha256": bundle.content_sha256,
        "X-Export-Record-Count": str(bundle.record_count),
    }
    return Response(
        content=bundle.jsonl_bytes,
        media_type="application/x-ndjson",
        headers=headers,
    )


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
