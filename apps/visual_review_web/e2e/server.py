"""Ephemeral loopback FastAPI + built SPA server for Playwright browser E2E tests (V7)."""

from __future__ import annotations

import json
import os
import signal
import socket
import sys
import tempfile
from pathlib import Path

import uvicorn

from adaptivevision.visual_review.api import create_app
from adaptivevision.visual_review.config import (
    CONFIG_SCHEMA_VERSION,
    V2_ALLOWED_FORMATS,
    V2_MAX_FILE_BYTES,
    V2_MAX_IMAGE_HEIGHT,
    V2_MAX_IMAGE_PIXELS,
    V2_MAX_IMAGE_WIDTH,
    VisualReviewAppConfig,
)
from adaptivevision.visual_review.database import initialize_database


def _free_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def main() -> int:
    repo_root = Path(__file__).resolve().parents[3]
    dist_dir = repo_root / "apps" / "visual_review_web" / "dist"
    worker_python: Path | None = None
    model_dir: Path | None = None
    if os.environ.get("AV_E2E_NO_MODEL") != "1":
        worker_python = repo_root / ".runtime" / "bdup-venv" / "bin" / "python"
        model_dir = Path.home() / "Datasets" / "AdaptiveVision" / "models" / "facebook_dinov2-small"
    ready_file = Path(os.environ["AV_E2E_READY_FILE"])
    port = _free_loopback_port()

    with tempfile.TemporaryDirectory(prefix="av_v7_e2e_") as td:
        workspace = Path(td).resolve()
        data_root = workspace / "app_data"
        data_root.mkdir(mode=0o700, parents=True, exist_ok=True)
        cfg_dict = {
            "config_schema_version": CONFIG_SCHEMA_VERSION,
            "data_root": str(data_root),
            "database_path": str(data_root / "visual_review" / "database" / "visual_review.sqlite3"),
            "object_store_root": str(data_root / "visual_review" / "collections"),
            "temp_root": str(data_root / "visual_review" / "tmp"),
            "max_file_bytes": V2_MAX_FILE_BYTES,
            "max_width": V2_MAX_IMAGE_WIDTH,
            "max_height": V2_MAX_IMAGE_HEIGHT,
            "max_pixels": V2_MAX_IMAGE_PIXELS,
            "allowed_formats": list(V2_ALLOWED_FORMATS),
            "bind_host": "127.0.0.1",
            "bind_port": port,
            "log_level": "WARNING",
        }
        cfg_path = workspace / "app_config.json"
        cfg_path.write_text(json.dumps(cfg_dict, indent=2), encoding="utf-8")
        config = VisualReviewAppConfig.model_validate(cfg_dict)
        initialize_database(config)

        app = create_app(
            config,
            spa_dist_dir=dist_dir,
            worker_python=worker_python,
            model_dir=model_dir,
        )
        uv_config = uvicorn.Config(
            app,
            host="127.0.0.1",
            port=port,
            log_level="warning",
            access_log=False,
        )
        server = uvicorn.Server(uv_config)

        def _stop(_sig: int, _frame: object) -> None:
            server.should_exit = True

        signal.signal(signal.SIGTERM, _stop)
        signal.signal(signal.SIGINT, _stop)

        ready_payload = {
            "url": f"http://127.0.0.1:{port}",
            "config_path": str(cfg_path),
            "workspace_root": str(workspace),
            "model_dir": str(model_dir) if model_dir is not None else "",
            "worker_python": str(worker_python) if worker_python is not None else "",
            "model_configured": model_dir is not None and worker_python is not None,
        }
        ready_file.write_text(json.dumps(ready_payload), encoding="utf-8")
        server.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
