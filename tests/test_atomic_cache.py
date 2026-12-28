"""S1 tests for provenance hashing and fail-closed AtomicCache."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

import adaptivevision.provenance.cache as cache_mod
from adaptivevision.provenance import (
    AtomicCache,
    CacheCorruptError,
    CacheKeyError,
    CacheKeyMismatchError,
    CacheMissingError,
    CacheProvenanceMismatchError,
    CacheSchemaMismatchError,
    CacheWriteError,
    canonical_json_bytes,
    derive_cache_key,
)


def _sample_provenance() -> dict[str, object]:
    return {
        "stage": "S1",
        "component": "synthetic_cache_test",
        "dtype": "bytes",
        "params": {"alpha": 1, "tags": ["a", "b"]},
    }


def _leftover_tmp_files(directory: Path) -> list[Path]:
    return [p for p in directory.iterdir() if p.name.endswith(".tmp")]


def test_deterministic_cache_key_invariance_and_sensitivity() -> None:
    p1 = {"b": 2, "a": 1, "nested": {"y": True, "x": [1, 2]}}
    p2 = {"nested": {"x": [1, 2], "y": True}, "a": 1, "b": 2}
    k1 = derive_cache_key(schema_version="s1_v1", provenance=p1)
    k2 = derive_cache_key(schema_version="s1_v1", provenance=p2)
    assert k1 == k2
    assert len(k1) == 64

    k_schema = derive_cache_key(schema_version="s1_v2", provenance=p1)
    assert k_schema != k1

    k_prov = derive_cache_key(schema_version="s1_v1", provenance={**p1, "b": 3})
    assert k_prov != k1

    # Negative zero canonicalizes identically to positive zero.
    assert canonical_json_bytes({"z": -0.0}) == canonical_json_bytes({"z": 0.0})


@pytest.mark.parametrize(
    "bad_value",
    [float("nan"), float("inf"), float("-inf"), object(), {1: "int_key"}, {1, 2}],
)
def test_rejects_nonfinite_or_unsupported_metadata(bad_value: object) -> None:
    with pytest.raises(ValueError):
        derive_cache_key(schema_version="s1_v1", provenance={"bad": bad_value})


def test_roundtrip_and_zero_temp_files(tmp_path: Path) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    payload = b"\x00\x01adaptivevision-test\xff"

    entry = cache.write(key, payload, schema_version="s1_v1", provenance=prov)
    assert entry.cache_key == key
    assert entry.payload_size_bytes == len(payload)
    assert _leftover_tmp_files(cache.cache_dir) == []

    loaded = cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)
    assert loaded == payload


def test_atomic_replacement_overwrites_cleanly(tmp_path: Path) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)

    cache.write(key, b"old-payload", schema_version="s1_v1", provenance=prov)
    cache.write(key, b"new-longer-payload-v2", schema_version="s1_v1", provenance=prov)
    assert _leftover_tmp_files(cache.cache_dir) == []
    assert (
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)
        == b"new-longer-payload-v2"
    )


def test_interrupted_write_preserves_prior_entry_and_cleans_temp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    cache.write(key, b"stable-v1", schema_version="s1_v1", provenance=prov)

    real_replace = os.replace

    def fail_before_replace(src: os.PathLike[str] | str, dst: os.PathLike[str] | str) -> None:
        raise OSError("simulated interruption before os.replace")

    monkeypatch.setattr(cache_mod.os, "replace", fail_before_replace)
    with pytest.raises(CacheWriteError, match="simulated interruption"):
        cache.write(key, b"interrupted-v2", schema_version="s1_v1", provenance=prov)
    monkeypatch.setattr(cache_mod.os, "replace", real_replace)

    assert _leftover_tmp_files(cache.cache_dir) == []
    assert cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov) == b"stable-v1"


def test_failure_on_sidecar_replace_cleans_temp_and_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)

    real_replace = os.replace
    calls = {"n": 0}

    def fail_second_replace(src: os.PathLike[str] | str, dst: os.PathLike[str] | str) -> None:
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("simulated failure on sidecar replace")
        real_replace(src, dst)

    monkeypatch.setattr(cache_mod.os, "replace", fail_second_replace)
    with pytest.raises(CacheWriteError, match="sidecar replace"):
        cache.write(key, b"partial-write", schema_version="s1_v1", provenance=prov)

    assert _leftover_tmp_files(cache.cache_dir) == []
    with pytest.raises(CacheMissingError):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)


def test_corrupt_payload_and_truncated_payload_rejected(tmp_path: Path) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    entry = cache.write(key, b"abcdefgh", schema_version="s1_v1", provenance=prov)

    # Same size, flipped byte -> checksum mismatch
    entry.payload_path.write_bytes(b"abcdefgX")
    with pytest.raises(CacheCorruptError, match="checksum"):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)

    # Truncated -> size mismatch
    entry.payload_path.write_bytes(b"abc")
    with pytest.raises(CacheCorruptError, match="size"):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)


def test_missing_payload_or_sidecar_rejected(tmp_path: Path) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    entry = cache.write(key, b"hello", schema_version="s1_v1", provenance=prov)

    entry.meta_path.unlink()
    with pytest.raises(CacheMissingError, match="sidecar"):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)

    cache.write(key, b"hello", schema_version="s1_v1", provenance=prov)
    entry.payload_path.unlink()
    with pytest.raises(CacheMissingError, match="payload"):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)


def test_corrupt_and_nonfinite_sidecar_rejected(tmp_path: Path) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    entry = cache.write(key, b"hello", schema_version="s1_v1", provenance=prov)

    entry.meta_path.write_bytes(b"{not-valid-json")
    with pytest.raises(CacheCorruptError):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)

    bad = json.loads(
        json.dumps(
            {
                "schema_version": "s1_v1",
                "cache_key": key,
                "payload_sha256": "0" * 64,
                "payload_size_bytes": 5,
                "provenance": prov,
            }
        )
    )
    entry.meta_path.write_text(
        json.dumps(bad).replace('"payload_size_bytes": 5', '"payload_size_bytes": NaN'),
        encoding="utf-8",
    )
    with pytest.raises(CacheCorruptError):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)


def test_wrong_key_schema_mismatch_and_stale_provenance_rejected(tmp_path: Path) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    cache.write(key, b"data", schema_version="s1_v1", provenance=prov)

    # Wrong key provided on write/read
    wrong_key = "a" * 64
    with pytest.raises(CacheKeyMismatchError):
        cache.write(wrong_key, b"data", schema_version="s1_v1", provenance=prov)
    with pytest.raises(CacheKeyMismatchError):
        cache.read(wrong_key, expected_schema_version="s1_v1", expected_provenance=prov)

    # Tampered sidecar schema_version (still matched by key argument check)
    entry_meta = cache.cache_dir / f"{key}.meta.json"
    sidecar = json.loads(entry_meta.read_text(encoding="utf-8"))
    sidecar["schema_version"] = "s1_old"
    entry_meta.write_text(json.dumps(sidecar), encoding="utf-8")
    with pytest.raises(CacheSchemaMismatchError):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)

    # Tampered sidecar provenance (stale metadata)
    sidecar["schema_version"] = "s1_v1"
    sidecar["provenance"] = {**prov, "stage": "S0"}
    entry_meta.write_text(json.dumps(sidecar), encoding="utf-8")
    with pytest.raises(CacheProvenanceMismatchError):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)

    # Tampered sidecar cache_key
    sidecar["provenance"] = prov
    sidecar["cache_key"] = "b" * 64
    entry_meta.write_text(json.dumps(sidecar), encoding="utf-8")
    with pytest.raises(CacheKeyMismatchError):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)

    # Non-bytes payload rejected & invalid key format rejected
    with pytest.raises(CacheWriteError):
        cache.write(key, "not-bytes", schema_version="s1_v1", provenance=prov)  # type: ignore[arg-type]
    with pytest.raises(CacheKeyError):
        cache.read("not-a-sha", expected_schema_version="s1_v1", expected_provenance=prov)


def test_no_pickle_usage_in_provenance_modules() -> None:
    prov_dir = Path(cache_mod.__file__).parent
    for py_file in prov_dir.glob("*.py"):
        text = py_file.read_text(encoding="utf-8")
        assert "import pickle" not in text
        assert "from pickle" not in text
        assert "pickle.load" not in text
