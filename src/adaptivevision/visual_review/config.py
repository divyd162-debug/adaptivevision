"""Strict, immutable application configuration (separate from S1 RuntimeConfig).

Zero implicit defaults exist on VisualReviewAppConfig for security-sensitive
fields. Named V2_* constants document the approved V2 safety limits for callers
and tests without injecting hidden runtime defaults.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from adaptivevision.provenance.hashing import parse_strict_json_bytes
from adaptivevision.visual_review.errors import AppConfigError

CONFIG_SCHEMA_VERSION: Literal["visual_review_app_v1"] = "visual_review_app_v1"

# Approved V2 engineering safety limits (not scientific thresholds).
V2_MAX_FILE_BYTES: int = 25 * 1024 * 1024  # 25 MiB
V2_MAX_IMAGE_WIDTH: int = 10_000
V2_MAX_IMAGE_HEIGHT: int = 10_000
V2_MAX_IMAGE_PIXELS: int = 25_000_000
V2_ALLOWED_FORMATS: tuple[Literal["JPEG", "PNG", "WEBP"], ...] = ("JPEG", "PNG", "WEBP")
V2_BIND_HOST: Literal["127.0.0.1"] = "127.0.0.1"
V2_BIND_PORT: int = 8000

AllowedFormat = Literal["JPEG", "PNG", "WEBP"]
_SQLITE_SUFFIXES = (".sqlite3", ".sqlite", ".db")


def discover_repo_root(start: Path | None = None) -> Path:
    """Find the repository root containing .git, falling back safely."""
    anchor = (start or Path(__file__)).resolve()
    for candidate in (anchor, *anchor.parents):
        if (candidate / ".git").exists():
            return candidate
    return Path(__file__).resolve().parents[3]


def _check_clean_str(value: str, *, field_name: str) -> str:
    if "\x00" in value or not value.strip():
        raise ValueError(f"{field_name} must be non-empty and contain no NUL bytes")
    if value != value.strip():
        raise ValueError(f"{field_name} must not have leading or trailing whitespace")
    return value


def _check_absolute_safe_path(raw: str, *, field_name: str) -> Path:
    _check_clean_str(raw, field_name=field_name)
    path = Path(raw)
    if not path.is_absolute():
        raise ValueError(f"{field_name} must be an absolute path")
    if ".." in path.parts:
        raise ValueError(f"{field_name} must not contain '..' path traversal components")
    if os.path.islink(path):
        raise ValueError(f"{field_name} must not be a symlink")
    return path


def _reject_symlinks_below(root: Path, target: Path, *, field_name: str) -> None:
    """Reject any symlink component strictly below root (avoids macOS /var -> /private/var)."""
    resolved_root = root.resolve(strict=False)
    try:
        rel_parts = target.relative_to(root).parts
    except ValueError:
        try:
            rel_parts = target.relative_to(resolved_root).parts
            root = resolved_root
        except ValueError:
            raise ValueError(f"{field_name} must reside within data_root") from None

    current = root
    for part in rel_parts:
        current = current / part
        if os.path.islink(current):
            raise ValueError(f"{field_name} path component must not be a symlink")


def _paths_overlap(a: Path, b: Path) -> bool:
    return a == b or a.is_relative_to(b) or b.is_relative_to(a)


class VisualReviewAppConfig(BaseModel):
    """Strict, immutable configuration for Visual Retrieval & Review (V2+)."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    config_schema_version: Literal["visual_review_app_v1"]
    data_root: str = Field(min_length=1)
    database_path: str = Field(min_length=1)
    object_store_root: str = Field(min_length=1)
    temp_root: str = Field(min_length=1)
    max_file_bytes: int = Field(ge=1)
    max_width: int = Field(ge=1)
    max_height: int = Field(ge=1)
    max_pixels: int = Field(ge=1)
    allowed_formats: tuple[AllowedFormat, ...] = Field(min_length=1)
    bind_host: Literal["127.0.0.1", "::1"]
    bind_port: int = Field(ge=1, le=65535)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"]

    @field_validator("allowed_formats", mode="before")
    @classmethod
    def _coerce_format_sequence(cls, value: Any) -> Any:
        if isinstance(value, (list, tuple)):
            return tuple(value)
        raise ValueError("allowed_formats must be a list or tuple of format names")

    @field_validator("allowed_formats")
    @classmethod
    def _validate_unique_formats(
        cls, value: tuple[AllowedFormat, ...]
    ) -> tuple[AllowedFormat, ...]:
        if len(set(value)) != len(value):
            raise ValueError("allowed_formats must not contain duplicates")
        return value

    @field_validator("data_root", "database_path", "object_store_root", "temp_root")
    @classmethod
    def _validate_path_syntax(cls, value: str, info: Any) -> str:
        _check_absolute_safe_path(value, field_name=str(info.field_name))
        return value

    @model_validator(mode="after")
    def _validate_relationships(self) -> VisualReviewAppConfig:
        repo_root = discover_repo_root()
        data_root_raw = Path(self.data_root)
        data_root_resolved = data_root_raw.resolve(strict=False)

        # Fail closed if data_root is inside the Git repository or contains it.
        if data_root_resolved == repo_root or data_root_resolved.is_relative_to(repo_root):
            raise ValueError("data_root must be outside the Git repository")
        if repo_root.is_relative_to(data_root_resolved):
            raise ValueError("data_root must not be an ancestor of the Git repository")

        # Reject symlinked managed roots/paths relative to data_root.
        subpaths = {
            "database_path": Path(self.database_path),
            "object_store_root": Path(self.object_store_root),
            "temp_root": Path(self.temp_root),
        }
        resolved_subpaths: dict[str, Path] = {}
        for name, raw_path in subpaths.items():
            if os.path.islink(raw_path):
                raise ValueError(f"{name} must not be a symlink")
            _reject_symlinks_below(data_root_raw, raw_path, field_name=name)
            resolved = raw_path.resolve(strict=False)
            if not resolved.is_relative_to(data_root_resolved) or resolved == data_root_resolved:
                raise ValueError(f"{name} must be strictly contained within data_root")
            resolved_subpaths[name] = resolved

        db_resolved = resolved_subpaths["database_path"]
        obj_resolved = resolved_subpaths["object_store_root"]
        tmp_resolved = resolved_subpaths["temp_root"]

        if not db_resolved.name.lower().endswith(_SQLITE_SUFFIXES):
            raise ValueError(f"database_path must end with one of {_SQLITE_SUFFIXES}")
        if db_resolved.parent == data_root_resolved:
            raise ValueError("database_path should reside in a dedicated subdirectory of data_root")
        if _paths_overlap(db_resolved.parent, obj_resolved):
            raise ValueError("database directory must not overlap object_store_root")
        if _paths_overlap(db_resolved.parent, tmp_resolved):
            raise ValueError("database directory must not overlap temp_root")
        if _paths_overlap(obj_resolved, tmp_resolved):
            raise ValueError("object_store_root must not overlap temp_root")

        return self

    @property
    def data_root_path(self) -> Path:
        return Path(self.data_root).resolve(strict=False)

    @property
    def database_file_path(self) -> Path:
        return Path(self.database_path).resolve(strict=False)

    @property
    def object_store_path(self) -> Path:
        return Path(self.object_store_root).resolve(strict=False)

    @property
    def temp_root_path(self) -> Path:
        return Path(self.temp_root).resolve(strict=False)

    @property
    def allowed_formats_set(self) -> frozenset[str]:
        return frozenset(self.allowed_formats)


def load_visual_review_config(
    source: Path | str | Mapping[str, Any],
) -> VisualReviewAppConfig:
    """Load and strictly validate a VisualReviewAppConfig from JSON or a mapping."""
    if isinstance(source, (Path, str)):
        path = Path(source)
        try:
            raw = path.read_bytes()
        except OSError as exc:
            raise AppConfigError("failed to read application config file") from exc
        try:
            data = parse_strict_json_bytes(raw)
        except ValueError as exc:
            raise AppConfigError("invalid JSON in application config file") from exc
        if not isinstance(data, Mapping):
            raise AppConfigError("application config JSON root must be an object")
    elif isinstance(source, Mapping):
        data = dict(source)
    else:
        raise AppConfigError(
            f"config source must be a Path, str, or Mapping, got {type(source).__name__}"
        )

    try:
        return VisualReviewAppConfig.model_validate(data)
    except ValidationError as exc:
        raise AppConfigError(f"application config validation failed: {exc}") from exc
