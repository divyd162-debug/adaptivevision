"""V2 tests for fail-closed image signature, limit, bomb, and decode validation."""

from __future__ import annotations

import io
import warnings
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from adaptivevision.visual_review.errors import (
    ImageLimitExceededError,
    InvalidImageError,
    UnsupportedMediaError,
)
from adaptivevision.visual_review.validation import (
    sanitize_original_filename,
    validate_image_file,
)

from conftest import make_animated_webp_bytes, make_gif_bytes, make_image_bytes

_ALLOWED = frozenset({"JPEG", "PNG", "WEBP"})


def _write(tmp_path: Path, name: str, data: bytes) -> Path:
    p = tmp_path / name
    p.write_bytes(data)
    return p


@pytest.mark.parametrize(
    ("fmt", "filename", "expected_ext"),
    [
        ("JPEG", "sample.jpg", ".jpg"),
        ("JPEG", "sample.jpeg", ".jpg"),
        ("PNG", "sample.png", ".png"),
        ("WEBP", "sample.webp", ".webp"),
    ],
)
def test_accepts_valid_jpeg_png_webp(
    tmp_path: Path, fmt: str, filename: str, expected_ext: str
) -> None:
    data = make_image_bytes(fmt, size=(40, 30), exif_orientation=6 if fmt == "JPEG" else None)
    p = _write(tmp_path, filename, data)
    result = validate_image_file(
        p,
        original_filename=filename,
        file_size_bytes=len(data),
        max_width=1000,
        max_height=1000,
        max_pixels=1_000_000,
        allowed_formats=_ALLOWED,
    )
    assert result.detected_format == fmt
    assert result.canonical_ext == expected_ext
    assert (result.width, result.height) == (40, 30)
    if fmt == "JPEG":
        assert result.exif_orientation == 6


def test_rejects_unsupported_formats_and_archives(tmp_path: Path) -> None:
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w") as zf:
        zf.writestr("a.png", make_image_bytes("PNG"))

    cases = [
        ("vector.svg", b'<svg xmlns="http://www.w3.org/2000/svg"></svg>'),
        ("xml.svg", b'<?xml version="1.0"?><svg></svg>'),
        ("static.gif", make_gif_bytes(animated=False)),
        ("anim.gif", make_gif_bytes(animated=True)),
        ("anim.webp", make_animated_webp_bytes()),
        ("scan.tiff", make_image_bytes("TIFF")),
        ("bundle.zip", zbuf.getvalue()),
        ("doc.pdf", b"%PDF-1.7\n"),
        ("fake.jpg", b"not really an image at all"),
    ]
    for name, payload in cases:
        p = _write(tmp_path, name, payload)
        with pytest.raises(UnsupportedMediaError):
            validate_image_file(
                p,
                original_filename=name,
                file_size_bytes=len(payload),
                max_width=1000,
                max_height=1000,
                max_pixels=1_000_000,
                allowed_formats=_ALLOWED,
            )


def test_rejects_extension_signature_mismatch(tmp_path: Path) -> None:
    png_bytes = make_image_bytes("PNG")
    p = _write(tmp_path, "actually_png.jpg", png_bytes)
    with pytest.raises(UnsupportedMediaError, match="extension"):
        validate_image_file(
            p,
            original_filename="actually_png.jpg",
            file_size_bytes=len(png_bytes),
            max_width=1000,
            max_height=1000,
            max_pixels=1_000_000,
            allowed_formats=_ALLOWED,
        )


def test_rejects_empty_corrupt_and_truncated_images(tmp_path: Path) -> None:
    empty = _write(tmp_path, "empty.png", b"")
    with pytest.raises(InvalidImageError, match="empty"):
        validate_image_file(
            empty,
            original_filename="empty.png",
            file_size_bytes=0,
            max_width=1000,
            max_height=1000,
            max_pixels=1_000_000,
            allowed_formats=_ALLOWED,
        )

    full_jpg = make_image_bytes("JPEG", size=(128, 128))
    truncated = _write(tmp_path, "trunc.jpg", full_jpg[: len(full_jpg) // 2])
    with pytest.raises(InvalidImageError):
        validate_image_file(
            truncated,
            original_filename="trunc.jpg",
            file_size_bytes=len(full_jpg) // 2,
            max_width=1000,
            max_height=1000,
            max_pixels=1_000_000,
            allowed_formats=_ALLOWED,
        )

    full_png = make_image_bytes("PNG", size=(64, 64))
    corrupt_png = _write(tmp_path, "corrupt.png", full_png[:-12])
    with pytest.raises(InvalidImageError):
        validate_image_file(
            corrupt_png,
            original_filename="corrupt.png",
            file_size_bytes=len(full_png) - 12,
            max_width=1000,
            max_height=1000,
            max_pixels=1_000_000,
            allowed_formats=_ALLOWED,
        )


def test_rejects_dimension_and_pixel_limits(tmp_path: Path) -> None:
    data = make_image_bytes("PNG", size=(50, 40))
    p = _write(tmp_path, "big.png", data)

    with pytest.raises(ImageLimitExceededError, match="dimensions"):
        validate_image_file(
            p,
            original_filename="big.png",
            file_size_bytes=len(data),
            max_width=49,
            max_height=100,
            max_pixels=10_000,
            allowed_formats=_ALLOWED,
        )
    with pytest.raises(ImageLimitExceededError, match="dimensions"):
        validate_image_file(
            p,
            original_filename="big.png",
            file_size_bytes=len(data),
            max_width=100,
            max_height=39,
            max_pixels=10_000,
            allowed_formats=_ALLOWED,
        )
    with pytest.raises(ImageLimitExceededError, match="pixel count"):
        validate_image_file(
            p,
            original_filename="big.png",
            file_size_bytes=len(data),
            max_width=100,
            max_height=100,
            max_pixels=1999,
            allowed_formats=_ALLOWED,
        )


def test_decompression_bomb_warning_treated_as_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = make_image_bytes("PNG", size=(16, 16))
    p = _write(tmp_path, "bomb.png", data)
    real_open = Image.open

    def bomb_open(*args: object, **kwargs: object) -> object:
        warnings.warn("simulated bomb", Image.DecompressionBombWarning)
        return real_open(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Image, "open", bomb_open)
    with pytest.raises(ImageLimitExceededError, match="decompression bomb"):
        validate_image_file(
            p,
            original_filename="bomb.png",
            file_size_bytes=len(data),
            max_width=1000,
            max_height=1000,
            max_pixels=1_000_000,
            allowed_formats=_ALLOWED,
        )


def test_sanitize_original_filename_strips_paths_and_controls() -> None:
    assert sanitize_original_filename("../../etc/passwd\x00.png") == "passwd.png"
    assert sanitize_original_filename(r"C:\secret\dir\photo.jpg") == "photo.jpg"
    assert sanitize_original_filename("   \n\t  ") == "unnamed"
    assert sanitize_original_filename("..") == "unnamed"
    long_name = "a" * 300 + ".webp"
    sanitized = sanitize_original_filename(long_name)
    assert len(sanitized) <= 255
    assert sanitized.endswith(".webp")
