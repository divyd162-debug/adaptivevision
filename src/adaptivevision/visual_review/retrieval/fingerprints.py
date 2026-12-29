"""Deterministic canonical pixel fingerprint and S3-compatible pHash/dHash channels.

Explicit policies:
- Orientation: PIL.ImageOps.exif_transpose applied in memory (originals never altered).
- Alpha compositing (alpha_composite_policy = 'rgba_over_white_v1'): images with an
  alpha channel (RGBA, LA, or palette transparency) are composited over opaque white
  (255, 255, 255, 255) before RGB/grayscale conversion. Standard RGB inputs are
  untouched, preserving exact compatibility with S3 Process A pHash/dHash.
- ICC color profile (icc_color_policy = 'ignore_icc_raw_decoded_rgb_v1'): raw decoded
  pixel values are used without ICC profile transformation.
- Canonical pixel serialization:
    b'adaptivevision:pixel_fp:canonical_rgb_v1\\x00'
    + uint32_be(width) + uint32_be(height)
    + b'RGB\\x00' + raw_rgb_bytes
  hashed with SHA-256. Equality establishes equality under this policy only, NOT
  physical-unit identity.
- dHash ('dhash_64_s3_v1'): exact S3 Process A definition:
    exif_transpose -> [alpha composite if alpha] -> L -> resize(9,8,LANCZOS)
    -> (arr[:, 1:] > arr[:, :-1]) -> big-endian packbits (16 lowercase hex chars).
- pHash ('phash_64_s3_v1'): exact S3 Process A definition:
    exif_transpose -> [alpha composite if alpha] -> L -> resize(32,32,LANCZOS)
    -> float64 scipy.fft.dctn(type=2, norm='ortho')[:8,:8]
    -> (> median(63 AC coeffs excl DC)) -> big-endian packbits (16 lowercase hex chars).
"""

from __future__ import annotations

import hashlib
import os
import re
import stat
import struct
import warnings
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageFile, ImageOps
from scipy.fft import dctn

from adaptivevision.visual_review.errors import ImageLimitExceededError, InvalidImageError

ImageFile.LOAD_TRUNCATED_IMAGES = False

CANONICAL_PIXEL_HASH_VERSION = "canonical_rgb_v1"
ALPHA_COMPOSITE_POLICY = "rgba_over_white_v1"
ICC_COLOR_POLICY = "ignore_icc_raw_decoded_rgb_v1"
DHASH_VERSION = "dhash_64_s3_v1"
PHASH_VERSION = "phash_64_s3_v1"

_PIXEL_FP_DOMAIN = f"adaptivevision:pixel_fp:{CANONICAL_PIXEL_HASH_VERSION}".encode("ascii") + b"\x00"
_HEX64_RE = re.compile(r"^[0-9a-f]{16}$")


@dataclass(frozen=True)
class CanonicalPixelFingerprint:
    digest_sha256: str
    version: str
    alpha_composite_policy: str
    icc_color_policy: str
    width: int
    height: int
    alpha_composited: bool
    exif_orientation_applied: bool


@dataclass(frozen=True)
class HashCandidate:
    asset_id: str
    rank: int
    hamming_distance: int
    hash_hex: str


def _has_alpha_channel(img: Image.Image) -> bool:
    return img.mode in {"RGBA", "LA"} or (img.mode == "P" and "transparency" in img.info)


def _load_canonical_rgb(path: Path) -> tuple[Image.Image, bool, bool]:
    """Open regular non-symlink image and return (RGB Image, alpha_composited, exif_applied)."""
    try:
        lst = os.lstat(path)
    except OSError as exc:
        raise InvalidImageError("image file is inaccessible for fingerprinting") from exc
    if stat.S_ISLNK(lst.st_mode) or not stat.S_ISREG(lst.st_mode):
        raise InvalidImageError("image path must be a regular non-symlink file")

    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        try:
            with Image.open(path) as raw:
                raw.load()
                exif_orientation = None
                try:
                    exif_orientation = raw.getexif().get(274)
                except Exception:
                    exif_orientation = None
                exif_applied = isinstance(exif_orientation, int) and exif_orientation not in (0, 1)
                oriented = ImageOps.exif_transpose(raw)
                alpha_composited = _has_alpha_channel(oriented)
                if alpha_composited:
                    rgba = oriented.convert("RGBA")
                    background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                    rgb = Image.alpha_composite(background, rgba).convert("RGB")
                elif oriented.mode == "RGB":
                    rgb = oriented.copy()
                else:
                    rgb = oriented.convert("RGB")
                return rgb, alpha_composited, exif_applied
        except (Image.DecompressionBombWarning, Image.DecompressionBombError) as exc:
            raise ImageLimitExceededError("image rejected as decompression bomb") from exc
        except InvalidImageError:
            raise
        except Exception as exc:
            raise InvalidImageError("failed to decode image for fingerprinting") from exc


def compute_canonical_pixel_sha256(path: Path) -> CanonicalPixelFingerprint:
    """Compute versioned deterministic SHA-256 over canonical decoded RGB pixels."""
    rgb, alpha_composited, exif_applied = _load_canonical_rgb(path)
    width, height = rgb.size
    digest = hashlib.sha256()
    digest.update(_PIXEL_FP_DOMAIN)
    digest.update(struct.pack(">II", width, height))
    digest.update(b"RGB\x00")
    digest.update(rgb.tobytes())
    return CanonicalPixelFingerprint(
        digest_sha256=digest.hexdigest(),
        version=CANONICAL_PIXEL_HASH_VERSION,
        alpha_composite_policy=ALPHA_COMPOSITE_POLICY,
        icc_color_policy=ICC_COLOR_POLICY,
        width=width,
        height=height,
        alpha_composited=alpha_composited,
        exif_orientation_applied=exif_applied,
    )


def compute_dhash_64(path: Path) -> str:
    """Compute S3-compatible 64-bit dHash (16 lowercase hex chars)."""
    rgb, _, _ = _load_canonical_rgb(path)
    gray = rgb.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    arr = np.asarray(gray, dtype=np.uint8)
    bits = (arr[:, 1:] > arr[:, :-1]).reshape(-1)
    packed = np.packbits(bits, bitorder="big")
    return packed.tobytes().hex()


def compute_phash_64(path: Path) -> str:
    """Compute S3-compatible 64-bit pHash (16 lowercase hex chars)."""
    rgb, _, _ = _load_canonical_rgb(path)
    gray = rgb.convert("L").resize((32, 32), Image.Resampling.LANCZOS)
    arr = np.asarray(gray, dtype=np.float64)
    dct_8x8 = dctn(arr, type=2, norm="ortho")[:8, :8]
    flat = dct_8x8.reshape(-1)
    median_ac = float(np.median(flat[1:]))
    bits = flat > median_ac
    packed = np.packbits(bits, bitorder="big")
    return packed.tobytes().hex()


def hamming_distance_hex64(hash_a: str, hash_b: str) -> int:
    """Return exact Hamming distance (0..64) between two 64-bit lowercase hex hashes."""
    if not _HEX64_RE.match(hash_a) or not _HEX64_RE.match(hash_b):
        raise ValueError("hash values must be 16-character lowercase hex strings")
    return (int(hash_a, 16) ^ int(hash_b, 16)).bit_count()


def rank_exact_matches(
    *,
    query_asset_id: str,
    query_digest: str,
    gallery_digests: Mapping[str, str],
) -> list[tuple[str, int]]:
    """Return sorted (asset_id, 1-based rank) exact digest matches excluding query."""
    matches = sorted(
        asset_id
        for asset_id, digest in gallery_digests.items()
        if asset_id != query_asset_id and digest == query_digest
    )
    return [(asset_id, idx) for idx, asset_id in enumerate(matches, start=1)]


def rank_hash_candidates(
    *,
    query_asset_id: str,
    gallery_hashes: Mapping[str, str],
    top_k: int,
) -> list[HashCandidate]:
    """Rank perceptual hash candidates by (ascending Hamming distance, ascending asset_id)."""
    if top_k < 1:
        raise ValueError("top_k must be >= 1")
    query_hash = gallery_hashes.get(query_asset_id)
    if query_hash is None:
        raise KeyError("query_asset_id is missing from gallery_hashes")
    scored: list[tuple[int, str, str]] = []
    for asset_id, h in gallery_hashes.items():
        if asset_id == query_asset_id:
            continue
        dist = hamming_distance_hex64(query_hash, h)
        scored.append((dist, asset_id, h))
    scored.sort(key=lambda item: (item[0], item[1]))
    return [
        HashCandidate(asset_id=asset_id, rank=idx, hamming_distance=dist, hash_hex=h)
        for idx, (dist, asset_id, h) in enumerate(scored[:top_k], start=1)
    ]
