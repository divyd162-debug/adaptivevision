"""Shared fixtures and synthetic image factories for V2 tests (no VisA/TWIN data)."""

from __future__ import annotations

import io
import sys
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

# Ensure isolated .runtime/visual-review-venv can import src/ without altering pyproject.toml.
_SRC_DIR = Path(__file__).resolve().parents[2] / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from adaptivevision.visual_review.config import (  # noqa: E402
    CONFIG_SCHEMA_VERSION,
    V2_ALLOWED_FORMATS,
    V2_BIND_HOST,
    V2_BIND_PORT,
    V2_MAX_FILE_BYTES,
    V2_MAX_IMAGE_HEIGHT,
    V2_MAX_IMAGE_PIXELS,
    V2_MAX_IMAGE_WIDTH,
    VisualReviewAppConfig,
    load_visual_review_config,
)


def make_config_dict(
    data_root: Path,
    **overrides: Any,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "config_schema_version": CONFIG_SCHEMA_VERSION,
        "data_root": str(data_root),
        "database_path": str(data_root / "database" / "visual_review.sqlite3"),
        "object_store_root": str(data_root / "collections"),
        "temp_root": str(data_root / "tmp"),
        "max_file_bytes": V2_MAX_FILE_BYTES,
        "max_width": V2_MAX_IMAGE_WIDTH,
        "max_height": V2_MAX_IMAGE_HEIGHT,
        "max_pixels": V2_MAX_IMAGE_PIXELS,
        "allowed_formats": list(V2_ALLOWED_FORMATS),
        "bind_host": V2_BIND_HOST,
        "bind_port": V2_BIND_PORT,
        "log_level": "INFO",
    }
    payload.update(overrides)
    return payload


@pytest.fixture
def app_config(tmp_path: Path) -> VisualReviewAppConfig:
    data_root = tmp_path / "visual_review_data"
    return load_visual_review_config(make_config_dict(data_root))


def make_image_bytes(
    fmt: str,
    *,
    size: tuple[int, int] = (32, 24),
    color: tuple[int, int, int] = (40, 120, 200),
    exif_orientation: int | None = None,
) -> bytes:
    img = Image.new("RGB", size, color=color)
    buf = io.BytesIO()
    save_kwargs: dict[str, Any] = {}
    if exif_orientation is not None and fmt in {"JPEG", "PNG", "WEBP"}:
        exif = Image.Exif()
        exif[274] = exif_orientation
        save_kwargs["exif"] = exif.tobytes()
    img.save(buf, format=fmt, **save_kwargs)
    return buf.getvalue()


def make_animated_webp_bytes() -> bytes:
    f1 = Image.new("RGB", (16, 16), color=(255, 0, 0))
    f2 = Image.new("RGB", (16, 16), color=(0, 255, 0))
    buf = io.BytesIO()
    f1.save(buf, format="WEBP", save_all=True, append_images=[f2], duration=100, loop=0)
    return buf.getvalue()


def make_gif_bytes(*, animated: bool = False) -> bytes:
    f1 = Image.new("RGB", (16, 16), color=(10, 20, 30))
    buf = io.BytesIO()
    if animated:
        f2 = Image.new("RGB", (16, 16), color=(200, 100, 50))
        f1.save(buf, format="GIF", save_all=True, append_images=[f2], duration=100, loop=0)
    else:
        f1.save(buf, format="GIF")
    return buf.getvalue()
