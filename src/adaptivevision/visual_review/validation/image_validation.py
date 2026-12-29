"""Fail-closed image signature, dimension, pixel-limit, and decode validation.

Validates actual decoded image format rather than trusting HTTP MIME headers.
Preserves original source bytes untouched; extracts only safe EXIF orientation
(tag 274, integer 1..8) and never reads or stores GPS/personal metadata.
"""

from __future__ import annotations

import os
import stat
import warnings
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageFile, UnidentifiedImageError

from adaptivevision.visual_review.errors import (
    ImageLimitExceededError,
    InvalidImageError,
    UnsupportedMediaError,
)

# Never accept silently truncated images during bounded full decode.
ImageFile.LOAD_TRUNCATED_IMAGES = False

CANONICAL_EXTENSIONS: dict[str, str] = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
}

FORMAT_MEDIA_TYPES: dict[str, str] = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}

_EXTENSION_TO_FORMAT: dict[str, str] = {
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".png": "PNG",
    ".webp": "WEBP",
}

_EXIF_ORIENTATION_TAG = 274
_MAX_FILENAME_LEN = 255


@dataclass(frozen=True)
class ValidatedImage:
    """Safe metadata returned after signature check, verify(), and full decode."""

    detected_format: str
    canonical_ext: str
    media_type: str
    width: int
    height: int
    file_size_bytes: int
    exif_orientation: int | None
    sanitized_filename: str


def sanitize_original_filename(raw_name: str | None) -> str:
    """Normalize client filename for display metadata only (never used as a path)."""
    if not raw_name:
        return "unnamed"
    # Take basename across both POSIX and Windows separators.
    base = raw_name.replace("\\", "/").rsplit("/", 1)[-1]
    cleaned = "".join(ch for ch in base if ord(ch) >= 32 and ord(ch) != 127).strip()
    if not cleaned or cleaned in {".", ".."}:
        return "unnamed"
    if len(cleaned) <= _MAX_FILENAME_LEN:
        return cleaned
    # Preserve extension suffix if possible while capping total length.
    stem, dot, ext = cleaned.rpartition(".")
    if dot and 0 < len(ext) <= 10:
        keep_stem = _MAX_FILENAME_LEN - len(ext) - 1
        return f"{stem[:keep_stem]}.{ext}" if keep_stem > 0 else cleaned[:_MAX_FILENAME_LEN]
    return cleaned[:_MAX_FILENAME_LEN]


def _sniff_blocked_signature(header: bytes) -> str | None:
    """Explicitly classify common disallowed formats before invoking Pillow."""
    if header.startswith((b"GIF87a", b"GIF89a")):
        return "GIF format is not supported"
    if header.startswith((b"II*\x00", b"MM\x00*")):
        return "TIFF format is not supported"
    if header.startswith((b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")):
        return "archive uploads are not supported"
    if header.startswith((b"\x1f\x8b", b"BZh", b"\xfd7zXZ\x00", b"Rar!", b"7z\xbc\xaf\x27\x1c")):
        return "archive uploads are not supported"
    if len(header) >= 262 and header[257:262] == b"ustar":
        return "archive uploads are not supported"
    if header.startswith(b"%PDF-"):
        return "PDF format is not supported"
    stripped = header.lstrip(b"\xef\xbb\xbf \t\r\n")
    lower = stripped.lower()
    if lower.startswith(b"<svg") or (lower.startswith(b"<?xml") and b"<svg" in lower[:512]):
        return "SVG format is not supported"
    return None


def _extract_safe_exif_orientation(img: Image.Image) -> int | None:
    """Read EXIF orientation tag (274) only; ignore all other metadata/GPS tags."""
    try:
        exif = img.getexif()
        value = exif.get(_EXIF_ORIENTATION_TAG) if exif else None
    except Exception:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if 1 <= value <= 8:
        return value
    return None


def _check_extension_consistency(sanitized_filename: str, detected_format: str) -> None:
    """Reject misleading file extensions that conflict with the detected format."""
    if "." not in sanitized_filename:
        return
    ext = "." + sanitized_filename.rsplit(".", 1)[-1].lower()
    if ext == ".":
        return
    expected = _EXTENSION_TO_FORMAT.get(ext)
    if expected is None or expected != detected_format:
        raise UnsupportedMediaError(
            "filename extension does not match detected image format"
        )


def validate_image_file(
    path: Path,
    *,
    original_filename: str | None,
    file_size_bytes: int,
    max_width: int,
    max_height: int,
    max_pixels: int,
    allowed_formats: frozenset[str],
) -> ValidatedImage:
    """Validate a staged regular file with signature checks, verify(), and full decode."""
    if file_size_bytes <= 0:
        raise InvalidImageError("image file is empty")

    try:
        st = os.lstat(path)
    except OSError as exc:
        raise InvalidImageError("staged image file is inaccessible") from exc
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
        raise InvalidImageError("staged image path must be a regular file")

    sanitized_name = sanitize_original_filename(original_filename)

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
        with os.fdopen(fd, "rb") as handle:
            header = handle.read(512)
    except OSError as exc:
        raise InvalidImageError("failed to inspect staged image header") from exc

    if not header:
        raise InvalidImageError("image file is empty")
    blocked_reason = _sniff_blocked_signature(header)
    if blocked_reason is not None:
        raise UnsupportedMediaError(blocked_reason)

    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        try:
            with Image.open(path) as img:
                raw_format = (img.format or "").upper()
                if raw_format not in allowed_formats or raw_format not in CANONICAL_EXTENSIONS:
                    raise UnsupportedMediaError("unsupported image format")

                width, height = img.size
                if width <= 0 or height <= 0:
                    raise InvalidImageError("image dimensions must be positive")
                if width > max_width or height > max_height:
                    raise ImageLimitExceededError("image dimensions exceed configured limit")
                if width * height > max_pixels:
                    raise ImageLimitExceededError("image pixel count exceeds configured limit")

                _check_extension_consistency(sanitized_name, raw_format)
                # Pillow requires verify() immediately after open() on PNG before inspecting EXIF/frames.
                img.verify()
        except (Image.DecompressionBombWarning, Image.DecompressionBombError) as exc:
            raise ImageLimitExceededError("image rejected as decompression bomb") from exc
        except (UnsupportedMediaError, ImageLimitExceededError, InvalidImageError):
            raise
        except UnidentifiedImageError as exc:
            raise UnsupportedMediaError("unrecognized or unsupported image file") from exc
        except Exception as exc:
            raise InvalidImageError("image header verification failed") from exc

        # Reopen after verify() to reject animated containers, read safe EXIF orientation, and decode.
        try:
            with Image.open(path) as decoded:
                dec_format = (decoded.format or "").upper()
                if dec_format != raw_format:
                    raise InvalidImageError("image format changed across decode passes")
                dec_w, dec_h = decoded.size
                if dec_w != width or dec_h != height:
                    raise InvalidImageError("image dimensions changed across decode passes")
                if bool(getattr(decoded, "is_animated", False)) or int(
                    getattr(decoded, "n_frames", 1)
                ) > 1:
                    raise UnsupportedMediaError("animated images are not supported")
                exif_orientation = _extract_safe_exif_orientation(decoded)
                decoded.load()
        except (Image.DecompressionBombWarning, Image.DecompressionBombError) as exc:
            raise ImageLimitExceededError("image rejected as decompression bomb") from exc
        except (UnsupportedMediaError, ImageLimitExceededError, InvalidImageError):
            raise
        except Exception as exc:
            raise InvalidImageError("image payload is corrupt or truncated") from exc

    return ValidatedImage(
        detected_format=raw_format,
        canonical_ext=CANONICAL_EXTENSIONS[raw_format],
        media_type=FORMAT_MEDIA_TYPES[raw_format],
        width=width,
        height=height,
        file_size_bytes=file_size_bytes,
        exif_orientation=exif_orientation,
        sanitized_filename=sanitized_name,
    )
