"""V3 tests for canonical decoded-pixel fingerprints and S3-exact pHash/dHash."""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pytest
from PIL import Image
from scipy.fft import dctn

from adaptivevision.visual_review.errors import InvalidImageError
from adaptivevision.visual_review.retrieval.fingerprints import (
    ALPHA_COMPOSITE_POLICY,
    CANONICAL_PIXEL_HASH_VERSION,
    DHASH_VERSION,
    ICC_COLOR_POLICY,
    PHASH_VERSION,
    compute_canonical_pixel_sha256,
    compute_dhash_64,
    compute_phash_64,
    hamming_distance_hex64,
    rank_exact_matches,
    rank_hash_candidates,
)


def _save_pattern_rgb(path: Path, *, fmt: str = "PNG", size: tuple[int, int] = (48, 36)) -> Path:
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    arr = np.stack(
        [
            ((xx * 5) % 256).astype(np.uint8),
            ((yy * 7) % 256).astype(np.uint8),
            (((xx + yy) * 3) % 256).astype(np.uint8),
        ],
        axis=-1,
    )
    Image.fromarray(arr, mode="RGB").save(path, format=fmt)
    return path


def test_canonical_pixel_digest_versioned_and_reencoding_invariant(tmp_path: Path) -> None:
    p1 = _save_pattern_rgb(tmp_path / "a.png", fmt="PNG")
    # Save identical decoded pixels as lossless WebP (different container bytes!).
    p2 = tmp_path / "b.webp"
    Image.open(p1).save(p2, format="WEBP", lossless=True)
    assert p1.read_bytes() != p2.read_bytes()

    fp1 = compute_canonical_pixel_sha256(p1)
    fp2 = compute_canonical_pixel_sha256(p2)
    assert fp1.version == CANONICAL_PIXEL_HASH_VERSION
    assert fp1.alpha_composite_policy == ALPHA_COMPOSITE_POLICY
    assert fp1.icc_color_policy == ICC_COLOR_POLICY
    assert fp1.digest_sha256 == fp2.digest_sha256

    # Modify a single pixel -> digest changes.
    arr = np.asarray(Image.open(p1)).copy()
    arr[0, 0, 0] = (int(arr[0, 0, 0]) + 1) % 256
    p3 = tmp_path / "c.png"
    Image.fromarray(arr, mode="RGB").save(p3, format="PNG")
    assert compute_canonical_pixel_sha256(p3).digest_sha256 != fp1.digest_sha256


def test_exif_orientation_and_alpha_policy_are_deterministic(tmp_path: Path) -> None:
    # Build asymmetric RGB image and save rotated with EXIF=6 (90° CW -> transpose gives original).
    arr = np.zeros((20, 30, 3), dtype=np.uint8)
    arr[:10, :15, 0] = 255
    arr[10:, 15:, 2] = 255
    upright = tmp_path / "upright.png"
    Image.fromarray(arr, mode="RGB").save(upright, format="PNG")

    rotated = Image.fromarray(arr, mode="RGB").rotate(90, expand=True)
    exif = Image.Exif()
    exif[274] = 6  # Rotate 90 CW on display -> matches upright!
    exif_path = tmp_path / "exif_rot.png"
    rotated.save(exif_path, format="PNG", exif=exif.tobytes())

    fp_up = compute_canonical_pixel_sha256(upright)
    fp_ex = compute_canonical_pixel_sha256(exif_path)
    assert fp_ex.exif_orientation_applied is True
    assert fp_up.digest_sha256 == fp_ex.digest_sha256
    assert compute_dhash_64(upright) == compute_dhash_64(exif_path)
    assert compute_phash_64(upright) == compute_phash_64(exif_path)

    # Alpha image composited over white must match explicit white-background RGB.
    rgba = np.zeros((16, 16, 4), dtype=np.uint8)
    rgba[:, :8] = (200, 100, 50, 255)
    rgba[:, 8:] = (0, 0, 0, 0)  # fully transparent -> composites to white (255,255,255)
    alpha_path = tmp_path / "alpha.png"
    Image.fromarray(rgba, mode="RGBA").save(alpha_path, format="PNG")

    flat_rgb = np.full((16, 16, 3), 255, dtype=np.uint8)
    flat_rgb[:, :8] = (200, 100, 50)
    flat_path = tmp_path / "flat.png"
    Image.fromarray(flat_rgb, mode="RGB").save(flat_path, format="PNG")

    fp_alpha = compute_canonical_pixel_sha256(alpha_path)
    fp_flat = compute_canonical_pixel_sha256(flat_path)
    assert fp_alpha.alpha_composited is True
    assert fp_alpha.digest_sha256 == fp_flat.digest_sha256
    assert compute_dhash_64(alpha_path) == compute_dhash_64(flat_path)
    assert compute_phash_64(alpha_path) == compute_phash_64(flat_path)


def test_phash_and_dhash_match_s3_process_a_formula_exactly(tmp_path: Path) -> None:
    p = _save_pattern_rgb(tmp_path / "rgb.png", fmt="PNG", size=(64, 48))

    # Independent S3 Process A reference implementation from process_a_perceptual_summary.json.
    with Image.open(p) as raw:
        g_d = raw.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
        a_d = np.asarray(g_d, dtype=np.uint8)
        ref_dhash = np.packbits((a_d[:, 1:] > a_d[:, :-1]).reshape(-1), bitorder="big").tobytes().hex()

        g_p = raw.convert("L").resize((32, 32), Image.Resampling.LANCZOS)
        a_p = np.asarray(g_p, dtype=np.float64)
        dct8 = dctn(a_p, type=2, norm="ortho")[:8, :8].reshape(-1)
        ref_phash = np.packbits(dct8 > np.median(dct8[1:]), bitorder="big").tobytes().hex()

    assert DHASH_VERSION == "dhash_64_s3_v1"
    assert PHASH_VERSION == "phash_64_s3_v1"
    assert compute_dhash_64(p) == ref_dhash
    assert compute_phash_64(p) == ref_phash


def test_hamming_edge_cases_ties_and_corrupt_image(tmp_path: Path) -> None:
    assert hamming_distance_hex64("0" * 16, "0" * 16) == 0
    assert hamming_distance_hex64("0" * 16, "f" * 16) == 64
    assert hamming_distance_hex64("0" * 15 + "1", "0" * 15 + "3") == 1
    with pytest.raises(ValueError):
        hamming_distance_hex64("ZZ", "00")

    gallery = {
        "q": "0" * 16,
        "b": "0" * 15 + "1",  # dist 1
        "a": "0" * 15 + "2",  # dist 1 (must precede b on tie)
        "c": "0" * 15 + "f",  # dist 4
    }
    ranked = rank_hash_candidates(query_asset_id="q", gallery_hashes=gallery, top_k=3)
    assert [(r.asset_id, r.hamming_distance, r.rank) for r in ranked] == [
        ("a", 1, 1),
        ("b", 1, 2),
        ("c", 4, 3),
    ]

    exact = rank_exact_matches(
        query_asset_id="q",
        query_digest="x" * 64,
        gallery_digests={"q": "x" * 64, "z": "x" * 64, "a": "x" * 64, "m": "y" * 64},
    )
    assert exact == [("a", 1), ("z", 2)]

    bad = tmp_path / "bad.png"
    bad.write_bytes(b"not-a-valid-image")
    with pytest.raises(InvalidImageError):
        compute_canonical_pixel_sha256(bad)
    # Symlink rejected too.
    link = tmp_path / "sym.png"
    link.symlink_to(bad)
    with pytest.raises(InvalidImageError):
        compute_canonical_pixel_sha256(link)
    buf = io.BytesIO()
    assert buf.tell() == 0
