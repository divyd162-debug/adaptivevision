"""S1 tests for provenance hashing and generation-based fail-closed AtomicCache."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

import adaptivevision.provenance.cache as cache_mod
from adaptivevision.provenance import (
    CACHE_FORMAT_VERSION,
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
    sha256_bytes,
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

    assert derive_cache_key(schema_version="s1_v2", provenance=p1) != k1
    assert derive_cache_key(schema_version="s1_v1", provenance={**p1, "b": 3}) != k1
    assert canonical_json_bytes({"z": -0.0}) == canonical_json_bytes({"z": 0.0})


@pytest.mark.parametrize(
    "bad_value",
    [float("nan"), float("inf"), float("-inf"), object(), {1: "int_key"}, {1, 2}],
)
def test_rejects_nonfinite_or_unsupported_metadata(bad_value: object) -> None:
    with pytest.raises(ValueError):
        derive_cache_key(schema_version="s1_v1", provenance={"bad": bad_value})


def test_roundtrip_content_addressed_generation_and_zero_temp_files(tmp_path: Path) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    payload = b"\x00\x01adaptivevision-test\xff"

    entry = cache.write(key, payload, schema_version="s1_v1", provenance=prov)
    expected_sha = sha256_bytes(payload)
    assert entry.cache_key == key
    assert entry.payload_sha256 == expected_sha
    assert entry.payload_filename == f"{key}.{expected_sha}.bin"
    assert entry.payload_size_bytes == len(payload)
    assert _leftover_tmp_files(cache.cache_dir) == []

    loaded = cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)
    assert loaded == payload


def test_generation_replacement_preserves_old_immutable_payload_until_commit(tmp_path: Path) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)

    old_entry = cache.write(key, b"old-payload", schema_version="s1_v1", provenance=prov)
    new_entry = cache.write(key, b"new-longer-payload-v2", schema_version="s1_v1", provenance=prov)

    assert old_entry.payload_filename != new_entry.payload_filename
    assert old_entry.payload_path.is_file()  # not prematurely garbage-collected
    assert old_entry.payload_path.read_bytes() == b"old-payload"
    assert new_entry.payload_path.is_file()
    assert _leftover_tmp_files(cache.cache_dir) == []
    assert (
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)
        == b"new-longer-payload-v2"
    )


def test_interrupted_write_before_payload_replace_preserves_old_generation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    old_entry = cache.write(key, b"stable-v1", schema_version="s1_v1", provenance=prov)
    old_meta_bytes = old_entry.meta_path.read_bytes()

    real_replace = os.replace

    def fail_before_replace(src: os.PathLike[str] | str, dst: os.PathLike[str] | str) -> None:
        raise OSError("simulated interruption before payload replace")

    monkeypatch.setattr(cache_mod.os, "replace", fail_before_replace)
    with pytest.raises(CacheWriteError, match="payload replace"):
        cache.write(key, b"interrupted-v2", schema_version="s1_v1", provenance=prov)
    monkeypatch.setattr(cache_mod.os, "replace", real_replace)

    assert _leftover_tmp_files(cache.cache_dir) == []
    assert old_entry.meta_path.read_bytes() == old_meta_bytes
    assert cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov) == b"stable-v1"


def test_overwrite_sidecar_replace_failure_preserves_previous_valid_generation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Regression test: failing sidecar os.replace on overwrite must leave old generation intact."""
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)

    old_payload = b"valid-old-generation-bytes"
    old_entry = cache.write(key, old_payload, schema_version="s1_v1", provenance=prov)
    old_meta_bytes = old_entry.meta_path.read_bytes()

    new_payload = b"new-generation-bytes-failed-sidecar-commit"
    new_payload_path = cache.cache_dir / f"{key}.{sha256_bytes(new_payload)}.bin"

    real_replace = os.replace

    def fail_sidecar_replace(src: os.PathLike[str] | str, dst: os.PathLike[str] | str) -> None:
        if Path(dst) == old_entry.meta_path:
            raise OSError("simulated failure during sidecar os.replace")
        real_replace(src, dst)

    monkeypatch.setattr(cache_mod.os, "replace", fail_sidecar_replace)
    with pytest.raises(CacheWriteError, match="sidecar os.replace"):
        cache.write(key, new_payload, schema_version="s1_v1", provenance=prov)
    monkeypatch.setattr(cache_mod.os, "replace", real_replace)

    # Prior generation remains readable, sidecar unchanged, temp files clean, unreferenced payload removed.
    assert old_entry.payload_path.is_file()
    assert old_entry.payload_path.read_bytes() == old_payload
    assert old_entry.meta_path.read_bytes() == old_meta_bytes
    assert not new_payload_path.exists()
    assert _leftover_tmp_files(cache.cache_dir) == []
    assert cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov) == old_payload


def test_interruption_after_payload_promoted_before_sidecar_commit_keeps_old_generation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Crash after new immutable payload is promoted, before sidecar temp write/commit."""
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)

    old_payload = b"committed-generation-1"
    old_entry = cache.write(key, old_payload, schema_version="s1_v1", provenance=prov)
    old_meta_bytes = old_entry.meta_path.read_bytes()

    real_write_temp = cache_mod._write_temp_fsync
    new_payload = b"promoted-but-uncommitted-generation-2"
    new_payload_path = cache.cache_dir / f"{key}.{sha256_bytes(new_payload)}.bin"

    def crash_on_meta_temp(directory: Path, *, prefix: str, suffix: str, data: bytes) -> Path:
        if ".meta." in prefix:
            raise OSError("simulated crash after payload promotion before sidecar commit")
        return real_write_temp(directory, prefix=prefix, suffix=suffix, data=data)

    monkeypatch.setattr(cache_mod, "_write_temp_fsync", crash_on_meta_temp)
    with pytest.raises(CacheWriteError, match="simulated crash"):
        cache.write(key, new_payload, schema_version="s1_v1", provenance=prov)
    monkeypatch.setattr(cache_mod, "_write_temp_fsync", real_write_temp)

    assert old_entry.meta_path.read_bytes() == old_meta_bytes
    assert old_entry.payload_path.read_bytes() == old_payload
    assert not new_payload_path.exists()
    assert _leftover_tmp_files(cache.cache_dir) == []
    assert cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov) == old_payload

    # Even if an abrupt SIGKILL left the unreferenced new payload on disk, old sidecar still reads old generation.
    new_payload_path.write_bytes(new_payload)
    assert cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov) == old_payload


def test_initial_write_failure_on_sidecar_replace_cleans_up_and_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    meta_path = cache.cache_dir / f"{key}.meta.json"
    new_payload = b"initial-partial-write"
    new_payload_path = cache.cache_dir / f"{key}.{sha256_bytes(new_payload)}.bin"

    real_replace = os.replace

    def fail_sidecar(src: os.PathLike[str] | str, dst: os.PathLike[str] | str) -> None:
        if Path(dst) == meta_path:
            raise OSError("simulated initial sidecar failure")
        real_replace(src, dst)

    monkeypatch.setattr(cache_mod.os, "replace", fail_sidecar)
    with pytest.raises(CacheWriteError, match="initial sidecar failure"):
        cache.write(key, new_payload, schema_version="s1_v1", provenance=prov)
    monkeypatch.setattr(cache_mod.os, "replace", real_replace)

    assert not new_payload_path.exists()
    assert _leftover_tmp_files(cache.cache_dir) == []
    with pytest.raises(CacheMissingError):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)


def test_corrupt_payload_and_truncated_payload_rejected(tmp_path: Path) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    entry = cache.write(key, b"abcdefgh", schema_version="s1_v1", provenance=prov)

    entry.payload_path.write_bytes(b"abcdefgX")
    with pytest.raises(CacheCorruptError, match="checksum"):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)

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

    entry = cache.write(key, b"hello", schema_version="s1_v1", provenance=prov)
    entry.payload_path.unlink()
    with pytest.raises(CacheMissingError, match="payload"):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)


@pytest.mark.parametrize(
    "bad_filename",
    [
        "../outside.bin",
        "/etc/passwd",
        "subdir/file.bin",
        "arbitrary.bin",
        "a" * 64 + "." + "b" * 64 + ".bin",  # syntactically valid but wrong key/sha
    ],
)
def test_rejects_traversal_absolute_and_arbitrary_payload_filenames(
    tmp_path: Path, bad_filename: str
) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    entry = cache.write(key, b"hello", schema_version="s1_v1", provenance=prov)

    sidecar = json.loads(entry.meta_path.read_text(encoding="utf-8"))
    sidecar["payload_filename"] = bad_filename
    entry.meta_path.write_text(json.dumps(sidecar), encoding="utf-8")

    with pytest.raises(CacheCorruptError, match="payload_filename"):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)


def test_corrupt_and_nonfinite_sidecar_rejected(tmp_path: Path) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    entry = cache.write(key, b"hello", schema_version="s1_v1", provenance=prov)

    entry.meta_path.write_bytes(b"{not-valid-json")
    with pytest.raises(CacheCorruptError):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)

    bad = {
        "cache_format_version": CACHE_FORMAT_VERSION,
        "schema_version": "s1_v1",
        "cache_key": key,
        "payload_filename": entry.payload_filename,
        "payload_sha256": entry.payload_sha256,
        "payload_size_bytes": 5,
        "provenance": prov,
    }
    entry.meta_path.write_text(
        json.dumps(bad).replace('"payload_size_bytes": 5', '"payload_size_bytes": NaN'),
        encoding="utf-8",
    )
    with pytest.raises(CacheCorruptError):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)


def test_wrong_key_format_schema_mismatch_and_stale_provenance_rejected(tmp_path: Path) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    entry = cache.write(key, b"data", schema_version="s1_v1", provenance=prov)

    wrong_key = "a" * 64
    with pytest.raises(CacheKeyMismatchError):
        cache.write(wrong_key, b"data", schema_version="s1_v1", provenance=prov)
    with pytest.raises(CacheKeyMismatchError):
        cache.read(wrong_key, expected_schema_version="s1_v1", expected_provenance=prov)

    sidecar = json.loads(entry.meta_path.read_text(encoding="utf-8"))
    sidecar["cache_format_version"] = "legacy_v1"
    entry.meta_path.write_text(json.dumps(sidecar), encoding="utf-8")
    with pytest.raises(CacheSchemaMismatchError, match="format"):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)

    sidecar["cache_format_version"] = CACHE_FORMAT_VERSION
    sidecar["schema_version"] = "s1_old"
    entry.meta_path.write_text(json.dumps(sidecar), encoding="utf-8")
    with pytest.raises(CacheSchemaMismatchError, match="schema"):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)

    sidecar["schema_version"] = "s1_v1"
    sidecar["provenance"] = {**prov, "stage": "S0"}
    entry.meta_path.write_text(json.dumps(sidecar), encoding="utf-8")
    with pytest.raises(CacheProvenanceMismatchError):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)

    sidecar["provenance"] = prov
    sidecar["cache_key"] = "b" * 64
    entry.meta_path.write_text(json.dumps(sidecar), encoding="utf-8")
    with pytest.raises(CacheKeyMismatchError):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)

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


def test_existing_valid_content_addressed_payload_is_verified_and_reused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    payload = b"immutable-valid-generation"
    first = cache.write(key, payload, schema_version="s1_v1", provenance=prov)
    first_stat = first.payload_path.stat()

    payload_temp_writes = {"n": 0}
    real_write_temp = cache_mod._write_temp_fsync

    def spy_write_temp(directory: Path, *, prefix: str, suffix: str, data: bytes) -> Path:
        if ".payload." in prefix:
            payload_temp_writes["n"] += 1
        return real_write_temp(directory, prefix=prefix, suffix=suffix, data=data)

    monkeypatch.setattr(cache_mod, "_write_temp_fsync", spy_write_temp)
    second = cache.write(key, payload, schema_version="s1_v1", provenance=prov)
    assert payload_temp_writes["n"] == 0
    assert second.payload_path.stat().st_ino == first_stat.st_ino
    assert _leftover_tmp_files(cache.cache_dir) == []
    assert cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov) == payload


def test_corrupted_existing_payload_is_repaired_atomically_on_rewrite(tmp_path: Path) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    payload = b"known-good-payload-bytes"
    entry = cache.write(key, payload, schema_version="s1_v1", provenance=prov)

    # Corrupt existing payload in place (same byte length).
    entry.payload_path.write_bytes(b"known-bad!-payload-bytes")
    with pytest.raises(CacheCorruptError, match="checksum"):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)

    # Rewrite known-good bytes -> verifies, detects corruption, atomically repairs, commits sidecar.
    repaired = cache.write(key, payload, schema_version="s1_v1", provenance=prov)
    assert repaired.payload_path == entry.payload_path
    assert _leftover_tmp_files(cache.cache_dir) == []
    assert cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov) == payload


def test_existing_payload_with_wrong_size_is_repaired_or_fails_safely(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    payload = b"expected-exact-length-payload"
    entry = cache.write(key, payload, schema_version="s1_v1", provenance=prov)
    old_meta = entry.meta_path.read_bytes()

    # Truncate existing payload file -> wrong size.
    entry.payload_path.write_bytes(b"short")
    with pytest.raises(CacheCorruptError, match="size"):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)

    # Failed repair must raise, leave zero temp files, and not replace sidecar.
    real_replace = os.replace

    def fail_payload_repair(src: os.PathLike[str] | str, dst: os.PathLike[str] | str) -> None:
        if Path(dst) == entry.payload_path:
            raise OSError("simulated repair failure")
        real_replace(src, dst)

    monkeypatch.setattr(cache_mod.os, "replace", fail_payload_repair)
    with pytest.raises(CacheWriteError, match="simulated repair failure"):
        cache.write(key, payload, schema_version="s1_v1", provenance=prov)
    monkeypatch.setattr(cache_mod.os, "replace", real_replace)
    assert entry.meta_path.read_bytes() == old_meta
    assert _leftover_tmp_files(cache.cache_dir) == []
    with pytest.raises(CacheCorruptError, match="size"):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)

    # Successful repair restores full verified payload.
    cache.write(key, payload, schema_version="s1_v1", provenance=prov)
    assert _leftover_tmp_files(cache.cache_dir) == []
    assert cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov) == payload


def test_symlink_payload_is_never_trusted_or_followed(tmp_path: Path) -> None:
    cache = AtomicCache(tmp_path / "cache")
    cache.cache_dir.mkdir(parents=True, exist_ok=True)
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    payload = b"legit-bytes-in-external-target"
    target = tmp_path / "external_target.bin"
    target.write_bytes(payload)

    # Place symlink at exact expected content-addressed payload path.
    payload_sha = sha256_bytes(payload)
    payload_path = cache.cache_dir / f"{key}.{payload_sha}.bin"
    payload_path.symlink_to(target)
    meta_path = cache.cache_dir / f"{key}.meta.json"

    # write() must reject symlink and must NOT commit a sidecar pointing to it.
    with pytest.raises(CacheCorruptError, match="symlink"):
        cache.write(key, payload, schema_version="s1_v1", provenance=prov)
    assert not meta_path.exists()
    assert payload_path.is_symlink()
    assert _leftover_tmp_files(cache.cache_dir) == []

    # Even if a sidecar already points to that symlink path, read() must refuse to follow it.
    meta_path.write_text(
        json.dumps(
            {
                "cache_format_version": CACHE_FORMAT_VERSION,
                "schema_version": "s1_v1",
                "cache_key": key,
                "payload_filename": payload_path.name,
                "payload_sha256": payload_sha,
                "payload_size_bytes": len(payload),
                "provenance": prov,
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(CacheCorruptError, match="symlink"):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)

    # Symlinked sidecar must also be rejected.
    target_meta = tmp_path / "external_meta.json"
    target_meta.write_bytes(meta_path.read_bytes())
    meta_path.unlink()
    meta_path.symlink_to(target_meta)
    with pytest.raises(CacheCorruptError, match="symlink"):
        cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov)


def test_failed_repair_of_second_generation_preserves_valid_first_generation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)

    gen1_payload = b"generation-1-intact"
    gen1_entry = cache.write(key, gen1_payload, schema_version="s1_v1", provenance=prov)
    gen1_meta = gen1_entry.meta_path.read_bytes()

    # Pre-seed a corrupt regular file at gen2's exact content-addressed path.
    gen2_payload = b"generation-2-valid-bytes"
    gen2_path = cache.cache_dir / f"{key}.{sha256_bytes(gen2_payload)}.bin"
    gen2_path.write_bytes(b"corrupt-gen2")

    real_replace = os.replace

    def fail_gen2_repair(src: os.PathLike[str] | str, dst: os.PathLike[str] | str) -> None:
        if Path(dst) == gen2_path:
            raise OSError("simulated gen2 repair os.replace failure")
        real_replace(src, dst)

    monkeypatch.setattr(cache_mod.os, "replace", fail_gen2_repair)
    with pytest.raises(CacheWriteError, match="gen2 repair"):
        cache.write(key, gen2_payload, schema_version="s1_v1", provenance=prov)
    monkeypatch.setattr(cache_mod.os, "replace", real_replace)

    # Gen1 sidecar & payload are untouched, zero temp files left.
    assert gen1_entry.meta_path.read_bytes() == gen1_meta
    assert gen1_entry.payload_path.read_bytes() == gen1_payload
    assert _leftover_tmp_files(cache.cache_dir) == []
    assert cache.read(key, expected_schema_version="s1_v1", expected_provenance=prov) == gen1_payload


def test_nonregular_directory_at_payload_path_is_rejected(tmp_path: Path) -> None:
    cache = AtomicCache(tmp_path / "cache")
    prov = _sample_provenance()
    key = derive_cache_key(schema_version="s1_v1", provenance=prov)
    payload = b"bytes-blocked-by-dir"
    payload_path = cache.cache_dir / f"{key}.{sha256_bytes(payload)}.bin"
    payload_path.mkdir(parents=True, exist_ok=True)
    meta_path = cache.cache_dir / f"{key}.meta.json"

    with pytest.raises(CacheCorruptError, match="not a regular file"):
        cache.write(key, payload, schema_version="s1_v1", provenance=prov)
    assert not meta_path.exists()
    assert _leftover_tmp_files(cache.cache_dir) == []
