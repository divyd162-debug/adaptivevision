"""Strict environment/runtime configuration schemas (S1 foundation).

This module deliberately defines ONLY environment and runtime configuration.
Scientific experiment configuration (data splits, calibration, arms, quarantine,
and unresolved OD-09 / OD-17 thresholds) belongs to later stages and must never
receive silent defaults here.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from adaptivevision.provenance.hashing import parse_strict_json_bytes


class ConfigValidationError(ValueError):
    """Raised when configuration JSON or schema validation fails."""


class RuntimeConfig(BaseModel):
    """Strict, immutable environment/runtime configuration.

    Every field is required and has zero implicit default. Unknown keys,
    missing fields, invalid types (including bool-as-int or string-as-int),
    and empty strings are rejected.
    """

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    config_schema_version: Literal["runtime_v1"]
    protocol_tag: str = Field(min_length=1)
    cache_root: str = Field(min_length=1)
    temp_root: str = Field(min_length=1)
    device: Literal["cpu", "mps"]
    num_threads: int = Field(ge=1)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"]
    require_no_faiss: bool

    @field_validator("protocol_tag", "cache_root", "temp_root")
    @classmethod
    def _reject_blank_or_nul(cls, value: str) -> str:
        if "\x00" in value or not value.strip():
            raise ValueError("value must be non-empty and must not contain NUL bytes")
        if value != value.strip():
            raise ValueError("value must not have leading or trailing whitespace")
        return value

    @property
    def cache_root_path(self) -> Path:
        return Path(self.cache_root)

    @property
    def temp_root_path(self) -> Path:
        return Path(self.temp_root)


def load_runtime_config(source: Path | str | Mapping[str, Any]) -> RuntimeConfig:
    """Load and strictly validate a RuntimeConfig from a JSON path or mapping."""
    if isinstance(source, (Path, str)):
        path = Path(source)
        try:
            raw = path.read_bytes()
        except OSError as exc:
            raise ConfigValidationError(f"failed to read config file {path}: {exc}") from exc
        try:
            data = parse_strict_json_bytes(raw)
        except ValueError as exc:
            raise ConfigValidationError(f"invalid config JSON in {path}: {exc}") from exc
        if not isinstance(data, Mapping):
            raise ConfigValidationError("config JSON root must be an object")
    elif isinstance(source, Mapping):
        data = dict(source)
    else:
        raise ConfigValidationError(
            f"config source must be a Path, str, or Mapping, got {type(source).__name__}"
        )

    try:
        return RuntimeConfig.model_validate(data)
    except ValidationError as exc:
        raise ConfigValidationError(f"runtime config validation failed: {exc}") from exc
