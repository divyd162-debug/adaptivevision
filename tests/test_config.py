"""S1 tests for strict environment/runtime configuration validation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptivevision.config import ConfigValidationError, RuntimeConfig, load_runtime_config


def _valid_payload() -> dict[str, object]:
    return {
        "config_schema_version": "runtime_v1",
        "protocol_tag": "protocol-v0.9-pre-data",
        "cache_root": "/tmp/adaptivevision_cache",
        "temp_root": "/tmp/adaptivevision_tmp",
        "device": "cpu",
        "num_threads": 4,
        "log_level": "INFO",
        "require_no_faiss": True,
    }


def test_valid_minimal_runtime_config_from_mapping() -> None:
    cfg = load_runtime_config(_valid_payload())
    assert isinstance(cfg, RuntimeConfig)
    assert cfg.protocol_tag == "protocol-v0.9-pre-data"
    assert cfg.device == "cpu"
    assert cfg.num_threads == 4
    assert cfg.require_no_faiss is True
    assert cfg.cache_root_path == Path("/tmp/adaptivevision_cache")
    assert cfg.temp_root_path == Path("/tmp/adaptivevision_tmp")


def test_valid_runtime_config_from_json_file(tmp_path: Path) -> None:
    cfg_path = tmp_path / "runtime.json"
    cfg_path.write_text(json.dumps(_valid_payload()), encoding="utf-8")
    cfg = load_runtime_config(cfg_path)
    assert cfg.config_schema_version == "runtime_v1"


def test_runtime_config_is_immutable() -> None:
    cfg = load_runtime_config(_valid_payload())
    with pytest.raises(Exception):
        cfg.num_threads = 2  # type: ignore[misc]


def test_rejects_unknown_key() -> None:
    payload = _valid_payload()
    payload["delta_min"] = 0.01  # must never be silently accepted
    with pytest.raises(ConfigValidationError, match="extra"):
        load_runtime_config(payload)


def test_rejects_missing_required_fields() -> None:
    for field in list(_valid_payload().keys()):
        payload = _valid_payload()
        del payload[field]
        with pytest.raises(ConfigValidationError):
            load_runtime_config(payload)


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("config_schema_version", "runtime_v2"),
        ("protocol_tag", ""),
        ("protocol_tag", "   "),
        ("protocol_tag", " tag"),
        ("cache_root", "bad\x00path"),
        ("temp_root", Path("/tmp/not_a_str")),
        ("device", "cuda"),
        ("num_threads", "4"),
        ("num_threads", True),
        ("num_threads", 0),
        ("num_threads", 2.0),
        ("log_level", "TRACE"),
        ("require_no_faiss", "true"),
        ("require_no_faiss", 1),
    ],
)
def test_rejects_invalid_types_and_values(field: str, bad_value: object) -> None:
    payload = _valid_payload()
    payload[field] = bad_value
    with pytest.raises(ConfigValidationError):
        load_runtime_config(payload)


@pytest.mark.parametrize("bad_literal", ["NaN", "Infinity", "-Infinity"])
def test_rejects_nonfinite_json_constants(tmp_path: Path, bad_literal: str) -> None:
    raw = json.dumps(_valid_payload()).replace('"num_threads": 4', f'"num_threads": {bad_literal}')
    cfg_path = tmp_path / "bad.json"
    cfg_path.write_text(raw, encoding="utf-8")
    with pytest.raises(ConfigValidationError, match="non-finite"):
        load_runtime_config(cfg_path)


def test_rejects_non_object_json_root(tmp_path: Path) -> None:
    cfg_path = tmp_path / "array.json"
    cfg_path.write_text("[1, 2, 3]", encoding="utf-8")
    with pytest.raises(ConfigValidationError, match="object"):
        load_runtime_config(cfg_path)


def test_no_unresolved_scientific_fields_on_runtime_config() -> None:
    fields = set(RuntimeConfig.model_fields.keys())
    forbidden = {
        "delta_min",
        "delta_auc",
        "delta_fpr",
        "delta_tpr",
        "theta_rel",
        "k_min",
        "u_min",
        "alpha_sup",
        "tau0",
        "tau_patch",
        "epsilon_corr",
        "m",
        "ttl",
    }
    assert fields.isdisjoint(forbidden)
