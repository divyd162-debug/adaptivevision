"""Loopback-only FastAPI application factory (zero wildcard CORS, sanitized errors)."""

from __future__ import annotations

import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse

from adaptivevision.visual_review.api.routes import router as v1_router
from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import initialize_database
from adaptivevision.visual_review.errors import VisualReviewError
from adaptivevision.visual_review.services import (
    APP_VERSION,
    AuditExportService,
    CollectionService,
    IngestionService,
    RetrievalService,
    ReviewService,
)

logger = logging.getLogger("adaptivevision.visual_review")


def _error_payload(code: str, message: str) -> dict[str, dict[str, str]]:
    return {"error": {"code": code, "message": message}}


def create_app(
    config: VisualReviewAppConfig,
    *,
    spa_dist_dir: Path | None = None,
    worker_python: Path | None = None,
    model_dir: Path | None = None,
) -> FastAPI:
    """Create a configured loopback-only FastAPI app with no wildcard CORS.

    When spa_dist_dir is supplied, serves the built React SPA single-origin
    while ensuring /api/* routes are never swallowed by the SPA fallback.
    """
    logging.getLogger("adaptivevision.visual_review").setLevel(config.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        initialize_database(config)
        app.state.config = config
        app.state.collection_service = CollectionService(config)
        app.state.ingestion_service = IngestionService(config)
        app.state.retrieval_service = RetrievalService(config)
        app.state.review_service = ReviewService(config)
        app.state.audit_export_service = AuditExportService(config)
        app.state.worker_python = worker_python
        app.state.model_dir = model_dir
        yield

    app = FastAPI(
        title="AdaptiveVision Visual Retrieval & Review API",
        version=APP_VERSION,
        lifespan=lifespan,
    )
    app.state.config = config
    app.state.collection_service = CollectionService(config)
    app.state.ingestion_service = IngestionService(config)
    app.state.retrieval_service = RetrievalService(config)
    app.state.review_service = ReviewService(config)
    app.state.audit_export_service = AuditExportService(config)
    app.state.worker_python = worker_python
    app.state.model_dir = model_dir

    @app.exception_handler(VisualReviewError)
    async def _handle_domain_error(
        _request: Request, exc: VisualReviewError
    ) -> JSONResponse:
        logger.warning("domain error code=%s status=%d", exc.code, exc.http_status)
        return JSONResponse(
            status_code=exc.http_status,
            content=_error_payload(exc.code, exc.public_message),
        )

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(
        _request: Request, _exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=_error_payload("VALIDATION_ERROR", "request validation failed"),
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected_error(
        _request: Request, exc: Exception
    ) -> JSONResponse:
        logger.error("unexpected server error type=%s", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content=_error_payload("INTERNAL_ERROR", "internal server error"),
        )

    app.include_router(v1_router, prefix="/api/v1")

    if spa_dist_dir is not None and spa_dist_dir.is_dir() and not os.path.islink(spa_dist_dir):
        resolved_dist = spa_dist_dir.resolve(strict=True)
        index_html = resolved_dist / "index.html"

        @app.get("/{full_path:path}", include_in_schema=False)
        async def _serve_spa(full_path: str) -> object:
            # Never swallow API paths.
            if full_path == "api" or full_path.startswith("api/"):
                return JSONResponse(
                    status_code=404,
                    content=_error_payload("NOT_FOUND", "API endpoint not found"),
                )
            if full_path:
                candidate = (resolved_dist / full_path).resolve(strict=False)
                if (
                    candidate.is_relative_to(resolved_dist)
                    and candidate.is_file()
                    and not os.path.islink(candidate)
                ):
                    return FileResponse(candidate)
            if index_html.is_file() and not os.path.islink(index_html):
                return FileResponse(index_html)
            return JSONResponse(
                status_code=404,
                content=_error_payload("NOT_FOUND", "resource not found"),
            )

    return app
