"""Deterministic canonical JSON serialization and SHA-256 provenance hashing."""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping
from typing import Any


def normalize_json_value(value: Any) -> Any:
    """Validate and normalize a value into strict canonical JSON primitives.

    Rejects non-finite floats (NaN, +Inf, -Inf), non-string mapping keys,
    and arbitrary Python objects. Does not use Python's salted hash().
    """
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"non-finite float is not permitted in canonical JSON: {value!r}")
        # Canonicalize IEEE-754 negative zero to positive zero for digest stability.
        return 0.0 if value == 0.0 else value
    if isinstance(value, (list, tuple)):
        return [normalize_json_value(item) for item in value]
    if isinstance(value, Mapping):
        normalized: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError(
                    f"canonical JSON object keys must be strings, got {type(key).__name__}"
                )
            normalized[key] = normalize_json_value(item)
        return normalized
    raise ValueError(f"unsupported type in canonical JSON metadata: {type(value).__name__}")


def canonical_json_bytes(value: Any) -> bytes:
    """Serialize a validated JSON value into canonical UTF-8 bytes."""
    normalized = normalize_json_value(value)
    return json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")


def _reject_nonfinite_constant(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant is not permitted: {token}")


def parse_strict_json_bytes(raw: bytes) -> Any:
    """Decode UTF-8 JSON bytes while rejecting NaN/Infinity/-Infinity."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"invalid UTF-8 JSON bytes: {exc}") from exc
    return json.loads(text, parse_constant=_reject_nonfinite_constant)


def sha256_bytes(data: bytes) -> str:
    """Return lowercase hexadecimal SHA-256 digest of raw bytes."""
    if not isinstance(data, bytes):
        raise TypeError(f"expected bytes, got {type(data).__name__}")
    return hashlib.sha256(data).hexdigest()


def derive_cache_key(*, schema_version: str, provenance: Mapping[str, Any]) -> str:
    """Derive a deterministic SHA-256 cache key from schema version and provenance."""
    if not isinstance(schema_version, str) or not schema_version.strip():
        raise ValueError("schema_version must be a non-empty string")
    if not isinstance(provenance, Mapping):
        raise ValueError(f"provenance must be a mapping, got {type(provenance).__name__}")
    payload = {"schema_version": schema_version, "provenance": provenance}
    return sha256_bytes(canonical_json_bytes(payload))
