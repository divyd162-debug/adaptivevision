"""V2 tests for strict, independent VisualReviewAppConfig validation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptivevision.config.schema import RuntimeConfig
from adaptivevision.visual_review.config import (
    CONFIG_SCHEMA_VERSION,
    VisualReviewAppConfig,
    discover_repo_root,
    load_visual_review_config,
)
from adaptivevision.visual_review.errors import AppConfigError

from conftest import make_config_dict


def test_valid_config_from_mapping_and_json_file(tmp_path: Path) -> None:
    data_root = tmp_path / "vr_root"
    payload = make_config_dict(data_root)
    cfg = load_visual_review_config(payload)
    assert isinstance(cfg, VisualReviewAppConfig)
    assert cfg.config_schema_version == CONFIG_SCHEMA_VERSION
    assert cfg.bind_host == "127.0.0.1"
    assert cfg.allowed_formats == ("JPEG", "PNG", "WEBP")
    assert cfg.data_root_path == data_root.resolve()

    cfg_path = tmp_path / "app.json"
    cfg_path.write_text(json.dumps(payload), encoding="utf-8")
    loaded = load_visual_review_config(cfg_path)
    assert loaded == cfg


def test_config_is_immutable_and_distinct_from_s1_runtime_config(tmp_path: Path) -> None:
    cfg = load_visual_review_config(make_config_dict(tmp_path / "vr"))
    with pytest.raises(Exception):
        cfg.max_file_bytes = 10  # type: ignore[misc]
    assert set(VisualReviewAppConfig.model_fields) != set(RuntimeConfig.model_fields)
    assert "protocol_tag" not in VisualReviewAppConfig.model_fields
    assert "data_root" not in RuntimeConfig.model_fields


def test_rejects_missing_required_fields(tmp_path: Path) -> None:
    base = make_config_dict(tmp_path / "vr")
    for key in list(base):
        payload = dict(base)
        del payload[key]
        with pytest.raises(AppConfigError):
            load_visual_review_config(payload)


def test_rejects_unknown_extra_field(tmp_path: Path) -> None:
    payload = make_config_dict(tmp_path / "vr", similarity_threshold=0.95)
    with pytest.raises(AppConfigError, match="extra"):
        load_visual_review_config(payload)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("config_schema_version", "runtime_v1"),
        ("max_file_bytes", 0),
        ("max_file_bytes", -5),
        ("max_file_bytes", True),
        ("max_file_bytes", "1024"),
        ("max_width", 0),
        ("max_height", 0),
        ("max_pixels", 0),
        ("allowed_formats", []),
        ("allowed_formats", ["JPEG", "GIF"]),
        ("allowed_formats", ["JPEG", "JPEG"]),
        ("allowed_formats", "JPEG"),
        ("bind_host", "0.0.0.0"),
        ("bind_host", "localhost"),
        ("bind_port", 0),
        ("bind_port", 70000),
        ("log_level", "TRACE"),
    ],
)
def test_rejects_invalid_limits_formats_and_bind(
    tmp_path: Path, field: str, value: object
) -> None:
    payload = make_config_dict(tmp_path / "vr", **{field: value})
    with pytest.raises(AppConfigError):
        load_visual_review_config(payload)


def test_rejects_relative_traversal_and_outside_data_root_paths(tmp_path: Path) -> None:
    data_root = tmp_path / "vr"
    other = tmp_path / "other"

    with pytest.raises(AppConfigError):
        load_visual_review_config(make_config_dict(Path("relative/vr")))
    with pytest.raises(AppConfigError):
        load_visual_review_config(
            make_config_dict(data_root, temp_root=f"{data_root}/sub/../tmp")
        )
    with pytest.raises(AppConfigError):
        load_visual_review_config(
            make_config_dict(data_root, object_store_root=str(other / "collections"))
        )
    with pytest.raises(AppConfigError):
        load_visual_review_config(
            make_config_dict(data_root, database_path=str(data_root / "db" / "bad.txt"))
        )
    with pytest.raises(AppConfigError):
        load_visual_review_config(
            make_config_dict(data_root, temp_root=str(data_root / "collections" / "tmp"))
        )


def test_rejects_symlink_data_root_and_symlink_subpath(tmp_path: Path) -> None:
    real_dir = tmp_path / "real_vr"
    real_dir.mkdir()
    link_dir = tmp_path / "link_vr"
    link_dir.symlink_to(real_dir)
    with pytest.raises(AppConfigError, match="symlink"):
        load_visual_review_config(make_config_dict(link_dir))

    data_root = tmp_path / "vr2"
    data_root.mkdir()
    real_tmp = tmp_path / "outside_tmp"
    real_tmp.mkdir()
    (data_root / "tmp").symlink_to(real_tmp)
    with pytest.raises(AppConfigError, match="symlink"):
        load_visual_review_config(make_config_dict(data_root))


def test_rejects_data_root_inside_git_repo_and_ancestor_of_repo() -> None:
    repo_root = discover_repo_root()
    with pytest.raises(AppConfigError, match="outside the Git repository"):
        load_visual_review_config(make_config_dict(repo_root / "local_vr_data"))
    with pytest.raises(AppConfigError, match="ancestor"):
        load_visual_review_config(make_config_dict(repo_root.parent))


def test_rejects_nonfinite_json_and_non_object_root(tmp_path: Path) -> None:
    cfg_path = tmp_path / "bad.json"
    raw = json.dumps(make_config_dict(tmp_path / "vr")).replace(
        '"bind_port": 8000', '"bind_port": NaN'
    )
    cfg_path.write_text(raw, encoding="utf-8")
    with pytest.raises(AppConfigError, match="invalid JSON"):
        load_visual_review_config(cfg_path)

    cfg_path.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(AppConfigError, match="object"):
        load_visual_review_config(cfg_path)
