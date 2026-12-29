"""Loopback-only FastAPI application factory (zero wildcard CORS, sanitized errors)."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from adaptivevision.visual_review.api.routes import router as v1_router
from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import initialize_database
from adaptivevision.visual_review.errors import VisualReviewError
from adaptivevision.visual_review.services import (
    CollectionService,
    IngestionService,
    RetrievalService,
)

logger = logging.getLogger("adaptivevision.visual_review")


def _error_payload(code: str, message: str) -> dict[str, dict[str, str]]:
    return {"error": {"code": code, "message": message}}


def create_app(config: VisualReviewAppConfig) -> FastAPI:
    """Create a configured loopback-only FastAPI app with no wildcard CORS."""
    logging.getLogger("adaptivevision.visual_review").setLevel(config.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        initialize_database(config)
        app.state.config = config
        app.state.collection_service = CollectionService(config)
        app.state.ingestion_service = IngestionService(config)
        app.state.retrieval_service = RetrievalService(config)
        yield

    app = FastAPI(
        title="AdaptiveVision Visual Retrieval & Review API",
        version="0.3.0",
        lifespan=lifespan,
    )
    app.state.config = config
    app.state.collection_service = CollectionService(config)
    app.state.ingestion_service = IngestionService(config)
    app.state.retrieval_service = RetrievalService(config)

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
    return app
