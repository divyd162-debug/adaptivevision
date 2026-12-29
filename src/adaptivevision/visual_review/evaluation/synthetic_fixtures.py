"""Deterministic synthetic image fixture generator (V5).

IMPORTANT SEMANTICS:
  `source_group_id` means "derived from the same generated digital source image."
  It does NOT mean "the same physical object" or verified physical-unit ground truth.
"""

from __future__ import annotations

import hashlib
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

FIXTURE_PROTOCOL_VERSION = "synthetic_fixture_v1"
DEFAULT_SEED = 20261229
IMAGE_SIZE = 256
LABEL_SEMANTICS_NOTICE = (
    "Synthetic source_group_id denotes images derived from the same generated "
    "digital source image — NOT physical-unit identity ground truth."
)
_BENCH_NAMESPACE = uuid.UUID("c1b7c37e-6e9f-4c72-9c31-6d4b37a9e5d1")


@dataclass(frozen=True)
class SyntheticFixtureItem:
    asset_id: str
    image_id: str
    source_group_id: str
    transform_type: str
    template_family: str
    is_anchor: bool
    is_exact_or_pixel_variant: bool
    is_distractor: bool
    is_unrelated: bool
    image_format: str
    width: int
    height: int
    content_sha256: str
    file_size_bytes: int
    object_relpath: str


def _stable_asset_id(image_id: str) -> str:
    return str(uuid.uuid5(_BENCH_NAMESPACE, image_id))


def _make_base_canvas(rng: np.random.Generator, bg_rgb: tuple[int, int, int]) -> Image.Image:
    base = np.empty((IMAGE_SIZE, IMAGE_SIZE, 3), dtype=np.int16)
    base[:, :, 0] = bg_rgb[0]
    base[:, :, 1] = bg_rgb[1]
    base[:, :, 2] = bg_rgb[2]
    # Subtle deterministic texture so images are not flat solid blocks.
    noise = rng.integers(-6, 7, size=(IMAGE_SIZE, IMAGE_SIZE, 1), dtype=np.int16)
    arr = np.clip(base + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")


def _draw_shared_frame(draw: ImageDraw.ImageDraw) -> None:
    """Shared industrial-like frame used to construct template-collapse distractors."""
    draw.rectangle([10, 10, 245, 245], outline=(40, 48, 58), width=6)
    draw.rectangle([24, 24, 231, 46], fill=(55, 65, 81))
    draw.rectangle([24, 210, 231, 231], fill=(55, 65, 81))
    for x in range(36, 224, 30):
        draw.ellipse([x - 4, 31, x + 4, 39], fill=(210, 218, 228))
        draw.ellipse([x - 4, 217, x + 4, 225], fill=(210, 218, 228))


def _generate_source_image(idx: int, rng: np.random.Generator) -> Image.Image:
    """Generate 4 visually distinct structured synthetic digital source images."""
    palettes = [
        ((232, 235, 240), (15, 94, 138), (217, 119, 6)),
        ((238, 233, 224), (153, 27, 27), (22, 101, 52)),
        ((226, 236, 232), (67, 56, 202), (180, 83, 9)),
        ((235, 235, 230), (17, 94, 89), (190, 24, 93)),
    ]
    bg, primary, accent = palettes[idx]
    img = _make_base_canvas(rng, bg)
    draw = ImageDraw.Draw(img)
    _draw_shared_frame(draw)

    if idx == 0:
        # Concentric ring housing with diagonal slot + offset rivets.
        draw.ellipse([60, 62, 196, 198], fill=primary, outline=(20, 28, 38), width=3)
        draw.ellipse([96, 98, 160, 162], fill=bg, outline=(20, 28, 38), width=3)
        draw.line([54, 190, 202, 70], fill=accent, width=10)
        draw.rectangle([168, 158, 198, 188], fill=accent)
    elif idx == 1:
        # Asymmetric notched bar assembly with grid pads.
        draw.rectangle([48, 70, 208, 120], fill=primary, outline=(20, 28, 38), width=3)
        draw.rectangle([48, 134, 136, 192], fill=accent, outline=(20, 28, 38), width=3)
        for row in range(2):
            for col in range(3):
                x0 = 152 + col * 20
                y0 = 138 + row * 26
                draw.ellipse([x0, y0, x0 + 13, y0 + 13], fill=(30, 41, 59))
    elif idx == 2:
        # Triangular bracket with vertical calibration ticks.
        draw.polygon([(128, 56), (208, 190), (48, 190)], fill=primary, outline=(20, 28, 38))
        draw.polygon([(128, 102), (168, 174), (88, 174)], fill=bg)
        for y in range(74, 186, 16):
            draw.line([36, y, 56, y], fill=accent, width=4)
        draw.ellipse([180, 74, 212, 106], fill=accent)
    else:
        # Dual-chamber cross plate with asymmetric diagonal stripes.
        draw.rectangle([50, 66, 118, 192], fill=primary, outline=(20, 28, 38), width=3)
        draw.rectangle([138, 66, 206, 192], fill=primary, outline=(20, 28, 38), width=3)
        draw.rectangle([118, 112, 138, 146], fill=accent)
        for off in range(0, 70, 18):
            draw.line([142, 74 + off, 202, 114 + off], fill=bg, width=5)
        draw.ellipse([66, 86, 102, 122], fill=accent)

    return img


def _generate_distractor(idx: int, rng: np.random.Generator) -> Image.Image:
    """Generate shared-template distractor images (different source_group_id)."""
    bg = (232, 235, 240)
    img = _make_base_canvas(rng, bg)
    draw = ImageDraw.Draw(img)
    _draw_shared_frame(draw)
    colors = [
        (15, 94, 138),
        (153, 27, 27),
        (67, 56, 202),
        (17, 94, 89),
    ]
    c = colors[idx]
    # Intentionally keeps outer frame identical while varying interior layout.
    if idx == 0:
        draw.rectangle([72, 74, 184, 186], fill=c, outline=(20, 28, 38), width=3)
        draw.rectangle([104, 106, 152, 154], fill=bg)
    elif idx == 1:
        draw.ellipse([54, 68, 130, 144], fill=c)
        draw.ellipse([126, 114, 202, 190], fill=(71, 85, 105))
    elif idx == 2:
        draw.polygon([(48, 66), (208, 66), (128, 196)], fill=c, outline=(20, 28, 38))
        draw.ellipse([110, 88, 146, 124], fill=bg)
    else:
        for i in range(4):
            y = 66 + i * 32
            draw.rectangle([50, y, 206, y + 18], fill=c if i % 2 == 0 else (100, 116, 139))
    return img


def _generate_unrelated(idx: int, rng: np.random.Generator) -> Image.Image:
    """Generate visually unrelated images without the shared frame."""
    y_grid, x_grid = np.mgrid[0:IMAGE_SIZE, 0:IMAGE_SIZE]
    if idx == 0:
        r = ((np.sin(x_grid / 9.0) * 0.5 + 0.5) * 255).astype(np.uint8)
        g = ((np.cos(y_grid / 13.0) * 0.5 + 0.5) * 255).astype(np.uint8)
        b = np.full_like(r, 80)
        arr = np.stack([r, g, b], axis=-1)
    elif idx == 1:
        block = ((x_grid // 16 + y_grid // 16) % 2).astype(np.uint8)
        arr = np.where(
            block[..., None] == 1,
            np.array([250, 204, 21], dtype=np.uint8),
            np.array([30, 27, 75], dtype=np.uint8),
        )
    elif idx == 2:
        dist = np.sqrt((x_grid - 128) ** 2 + (y_grid - 128) ** 2)
        wave = ((np.sin(dist / 5.5) * 0.5 + 0.5) * 255).astype(np.uint8)
        arr = np.stack([wave, (255 - wave) // 2, np.full_like(wave, 190)], axis=-1)
    else:
        grad = (x_grid * 255 // (IMAGE_SIZE - 1)).astype(np.uint8)
        noise = rng.integers(0, 45, size=(IMAGE_SIZE, IMAGE_SIZE), dtype=np.uint8)
        arr = np.stack([noise, grad, np.flipud(grad)], axis=-1)
    return Image.fromarray(arr, mode="RGB")


def _write_image(img: Image.Image, path: Path, fmt: str, *, quality: int | None = None) -> tuple[str, int]:
    path.parent.mkdir(parents=True, exist_ok=True)
    save_kwargs: dict[str, object] = {}
    if fmt == "JPEG":
        save_kwargs = {"quality": quality or 85, "subsampling": 0, "optimize": False}
    elif fmt == "PNG":
        save_kwargs = {"optimize": False, "compress_level": 6}
    elif fmt == "WEBP":
        save_kwargs = {"lossless": True, "method": 4}
    img.save(path, format=fmt, **save_kwargs)
    data = path.read_bytes()
    return hashlib.sha256(data).hexdigest(), len(data)


def generate_synthetic_fixture_set(
    object_store_root: Path,
    *,
    seed: int = DEFAULT_SEED,
) -> list[SyntheticFixtureItem]:
    """Generate the 40-image deterministic benchmark fixture set under object_store_root."""
    rng = np.random.default_rng(seed)
    items: list[SyntheticFixtureItem] = []

    def _register(
        *,
        image_id: str,
        source_group_id: str,
        transform_type: str,
        template_family: str,
        is_anchor: bool,
        is_exact_or_pixel_variant: bool,
        is_distractor: bool,
        is_unrelated: bool,
        relpath: str,
        fmt: str,
        sha: str,
        size: int,
    ) -> None:
        items.append(
            SyntheticFixtureItem(
                asset_id=_stable_asset_id(image_id),
                image_id=image_id,
                source_group_id=source_group_id,
                transform_type=transform_type,
                template_family=template_family,
                is_anchor=is_anchor,
                is_exact_or_pixel_variant=is_exact_or_pixel_variant,
                is_distractor=is_distractor,
                is_unrelated=is_unrelated,
                image_format=fmt,
                width=IMAGE_SIZE,
                height=IMAGE_SIZE,
                content_sha256=sha,
                file_size_bytes=size,
                object_relpath=relpath,
            )
        )

    for idx in range(4):
        group_id = f"src_{idx + 1:02d}"
        base = _generate_source_image(idx, rng)

        # 1. Anchor PNG
        anchor_id = f"{group_id}_anchor_png"
        anchor_rel = f"bench/{anchor_id}.png"
        anchor_path = object_store_root / anchor_rel
        sha, size = _write_image(base, anchor_path, "PNG")
        _register(
            image_id=anchor_id,
            source_group_id=group_id,
            transform_type="canonical_png",
            template_family="shared_frame_a",
            is_anchor=True,
            is_exact_or_pixel_variant=False,
            is_distractor=False,
            is_unrelated=False,
            relpath=anchor_rel,
            fmt="PNG",
            sha=sha,
            size=size,
        )

        # 2. Exact byte-identical copy
        exact_id = f"{group_id}_exact_byte_dup"
        exact_rel = f"bench/{exact_id}.png"
        exact_path = object_store_root / exact_rel
        shutil.copyfile(anchor_path, exact_path)
        exact_bytes = exact_path.read_bytes()
        _register(
            image_id=exact_id,
            source_group_id=group_id,
            transform_type="exact_byte_dup",
            template_family="shared_frame_a",
            is_anchor=False,
            is_exact_or_pixel_variant=True,
            is_distractor=False,
            is_unrelated=False,
            relpath=exact_rel,
            fmt="PNG",
            sha=hashlib.sha256(exact_bytes).hexdigest(),
            size=len(exact_bytes),
        )

        # 3. Lossless WebP re-encoding (same decoded pixels, different bytes)
        webp_id = f"{group_id}_lossless_webp"
        webp_rel = f"bench/{webp_id}.webp"
        sha, size = _write_image(base, object_store_root / webp_rel, "WEBP")
        _register(
            image_id=webp_id,
            source_group_id=group_id,
            transform_type="reencoded_lossless_webp",
            template_family="shared_frame_a",
            is_anchor=False,
            is_exact_or_pixel_variant=True,
            is_distractor=False,
            is_unrelated=False,
            relpath=webp_rel,
            fmt="WEBP",
            sha=sha,
            size=size,
        )

        # 4. JPEG compression (quality=60)
        jpg_id = f"{group_id}_jpeg_q60"
        jpg_rel = f"bench/{jpg_id}.jpg"
        sha, size = _write_image(base, object_store_root / jpg_rel, "JPEG", quality=60)
        _register(
            image_id=jpg_id,
            source_group_id=group_id,
            transform_type="jpeg_q60",
            template_family="shared_frame_a",
            is_anchor=False,
            is_exact_or_pixel_variant=False,
            is_distractor=False,
            is_unrelated=False,
            relpath=jpg_rel,
            fmt="JPEG",
            sha=sha,
            size=size,
        )

        # 5. Center crop (15% margin) + BICUBIC scale back
        margin = int(round(IMAGE_SIZE * 0.15))
        cropped = base.crop((margin, margin, IMAGE_SIZE - margin, IMAGE_SIZE - margin)).resize(
            (IMAGE_SIZE, IMAGE_SIZE), resample=Image.Resampling.BICUBIC
        )
        crop_id = f"{group_id}_crop_scale_15pct"
        crop_rel = f"bench/{crop_id}.png"
        sha, size = _write_image(cropped, object_store_root / crop_rel, "PNG")
        _register(
            image_id=crop_id,
            source_group_id=group_id,
            transform_type="crop_scale_15pct",
            template_family="shared_frame_a",
            is_anchor=False,
            is_exact_or_pixel_variant=False,
            is_distractor=False,
            is_unrelated=False,
            relpath=crop_rel,
            fmt="PNG",
            sha=sha,
            size=size,
        )

        # 6. Lighting / brightness shift (1.28x)
        lit = ImageEnhance.Brightness(base).enhance(1.28)
        lit_id = f"{group_id}_brightness_128"
        lit_rel = f"bench/{lit_id}.png"
        sha, size = _write_image(lit, object_store_root / lit_rel, "PNG")
        _register(
            image_id=lit_id,
            source_group_id=group_id,
            transform_type="brightness_128",
            template_family="shared_frame_a",
            is_anchor=False,
            is_exact_or_pixel_variant=False,
            is_distractor=False,
            is_unrelated=False,
            relpath=lit_rel,
            fmt="PNG",
            sha=sha,
            size=size,
        )

        # 7. Gaussian blur (radius=1.5)
        blurred = base.filter(ImageFilter.GaussianBlur(radius=1.5))
        blur_id = f"{group_id}_blur_r15"
        blur_rel = f"bench/{blur_id}.png"
        sha, size = _write_image(blurred, object_store_root / blur_rel, "PNG")
        _register(
            image_id=blur_id,
            source_group_id=group_id,
            transform_type="gaussian_blur_r15",
            template_family="shared_frame_a",
            is_anchor=False,
            is_exact_or_pixel_variant=False,
            is_distractor=False,
            is_unrelated=False,
            relpath=blur_rel,
            fmt="PNG",
            sha=sha,
            size=size,
        )

        # 8. Viewpoint / background shift (rotate 8 deg + contrasting fill)
        rotated = base.rotate(8.0, resample=Image.Resampling.BICUBIC, fillcolor=(120, 130, 145))
        rot_id = f"{group_id}_rotate_8deg_bg"
        rot_rel = f"bench/{rot_id}.png"
        sha, size = _write_image(rotated, object_store_root / rot_rel, "PNG")
        _register(
            image_id=rot_id,
            source_group_id=group_id,
            transform_type="rotate_8deg_bg",
            template_family="shared_frame_a",
            is_anchor=False,
            is_exact_or_pixel_variant=False,
            is_distractor=False,
            is_unrelated=False,
            relpath=rot_rel,
            fmt="PNG",
            sha=sha,
            size=size,
        )

    # 4 shared-template distractors (distinct source_group_id)
    for idx in range(4):
        d_img = _generate_distractor(idx, rng)
        d_id = f"distractor_{idx + 1:02d}"
        d_rel = f"bench/{d_id}.png"
        sha, size = _write_image(d_img, object_store_root / d_rel, "PNG")
        _register(
            image_id=d_id,
            source_group_id=d_id,
            transform_type="shared_template_distractor",
            template_family="shared_frame_a",
            is_anchor=False,
            is_exact_or_pixel_variant=False,
            is_distractor=True,
            is_unrelated=False,
            relpath=d_rel,
            fmt="PNG",
            sha=sha,
            size=size,
        )

    # 4 unrelated images
    for idx in range(4):
        u_img = _generate_unrelated(idx, rng)
        u_id = f"unrelated_{idx + 1:02d}"
        u_rel = f"bench/{u_id}.png"
        sha, size = _write_image(u_img, object_store_root / u_rel, "PNG")
        _register(
            image_id=u_id,
            source_group_id=u_id,
            transform_type="unrelated_pattern",
            template_family="unrelated",
            is_anchor=False,
            is_exact_or_pixel_variant=False,
            is_distractor=False,
            is_unrelated=True,
            relpath=u_rel,
            fmt="PNG",
            sha=sha,
            size=size,
        )

    items.sort(key=lambda item: item.asset_id)
    return items
