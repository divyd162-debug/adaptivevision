"""Sanitized loopback startup diagnostics (never leaks absolute host paths or secrets)."""

from __future__ import annotations

import os
import stat
from pathlib import Path
from typing import Any

from adaptivevision.visual_review.config import VisualReviewAppConfig, discover_repo_root
from adaptivevision.visual_review.database import DB_SCHEMA_VERSION, open_connection
from adaptivevision.visual_review.repositories import IndexRepository
from adaptivevision.visual_review.retrieval.dinov2_client import (
    PINNED_DINOV2_REVISION,
    PINNED_MODEL_FILES,
)
from adaptivevision.visual_review.storage import sha256_file_stream

APP_VERSION = "0.6.0"


def _check_model_checkpoint(model_dir: Path) -> tuple[bool, bool]:
    """Return (model_dir_ready, checkpoint_verified) without loading weights or leaking paths."""
    if os.path.islink(model_dir) or not model_dir.is_dir():
        return False, False
    for fname, expected_sha in PINNED_MODEL_FILES.items():
        fpath = model_dir / fname
        try:
            st = os.lstat(fpath)
        except OSError:
            return True, False
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
            return True, False
        try:
            actual_sha, _ = sha256_file_stream(fpath)
        except Exception:
            return True, False
        if actual_sha != expected_sha:
            return True, False
    return True, True


def build_startup_diagnostics(
    config: VisualReviewAppConfig,
    *,
    worker_python: Path | None = None,
    model_dir: Path | None = None,
) -> dict[str, Any]:
    """Collect sanitized readiness diagnostics without returning local paths or env vars."""
    repo_root = discover_repo_root()
    data_root = config.data_root_path
    data_root_exists = data_root.is_dir() and not os.path.islink(config.data_root)
    data_root_outside_repo = (
        not data_root.is_relative_to(repo_root)
        and not repo_root.is_relative_to(data_root)
    )
    object_store_ready = (
        config.object_store_path.is_dir() and not os.path.islink(config.object_store_root)
    )
    temp_root_ready = (
        config.temp_root_path.is_dir() and not os.path.islink(config.temp_root)
    )

    db_ready = False
    user_version: int | None = None
    collection_count = 0
    indexed_count = 0
    stale_count = 0
    try:
        conn = open_connection(config)
        try:
            uv_row = conn.execute("PRAGMA user_version").fetchone()
            user_version = int(uv_row[0]) if uv_row is not None else None
            col_rows = conn.execute("SELECT collection_id FROM collections").fetchall()
            collection_count = len(col_rows)
            idx_repo = IndexRepository(conn)
            for row in col_rows:
                cid = str(row[0])
                active = idx_repo.get_active_generation(cid)
                if active is None:
                    continue
                from adaptivevision.visual_review.indexing.index_builder import (
                    compute_source_manifest_digest,
                )
                gen, _ = active
                indexed_count += 1
                current_assets = idx_repo.list_all_collection_asset_digests(cid)
                if compute_source_manifest_digest(current_assets) != gen.source_manifest_digest:
                    stale_count += 1
            db_ready = True
        finally:
            conn.close()
    except Exception:
        db_ready = False

    configured = worker_python is not None or model_dir is not None
    interpreter_ready = False
    model_dir_ready = False
    checkpoint_verified = False
    if worker_python is not None:
        interpreter_ready = worker_python.is_file() and os.access(worker_python, os.X_OK)
    if model_dir is not None:
        model_dir_ready, checkpoint_verified = _check_model_checkpoint(model_dir)

    if not configured:
        worker_status = "not_configured"
    elif interpreter_ready and model_dir_ready and checkpoint_verified:
        worker_status = "ready"
    else:
        worker_status = "unavailable"

    core_ready = db_ready and data_root_exists and data_root_outside_repo
    return {
        "status": "ready" if core_ready else "degraded",
        "app_version": APP_VERSION,
        "config_schema_version": config.config_schema_version,
        "bind_host": config.bind_host,
        "bind_port": config.bind_port,
        "loopback_only": config.bind_host in {"127.0.0.1", "::1"},
        "database": {
            "ready": db_ready,
            "user_version": user_version,
            "schema_version": DB_SCHEMA_VERSION,
        },
        "storage": {
            "data_root_valid": data_root_exists,
            "data_root_outside_repo": data_root_outside_repo,
            "object_store_ready": object_store_ready,
            "temp_root_ready": temp_root_ready,
        },
        "retrieval_indexes": {
            "collection_count": collection_count,
            "indexed_collection_count": indexed_count,
            "stale_collection_count": stale_count,
        },
        "worker": {
            "status": worker_status,
            "configured": configured,
            "interpreter_ready": interpreter_ready,
            "model_dir_ready": model_dir_ready,
            "checkpoint_verified": checkpoint_verified,
            "model_revision": PINNED_DINOV2_REVISION,
            "offline_only": True,
        },
    }
