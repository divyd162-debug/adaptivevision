"""V2 FastAPI TestClient tests (no persistent server, no wildcard CORS, zero path leaks)."""

from __future__ import annotations

import hashlib
from pathlib import Path

from fastapi.testclient import TestClient

from adaptivevision.visual_review.api import create_app
from adaptivevision.visual_review.config import VisualReviewAppConfig, load_visual_review_config

from conftest import make_config_dict, make_image_bytes


def test_health_and_no_wildcard_cors_and_loopback_config(
    app_config: VisualReviewAppConfig,
) -> None:
    app = create_app(app_config)
    with TestClient(app, base_url="http://127.0.0.1") as client:
        resp = client.get(
            "/api/v1/healthz",
            headers={"Origin": "https://evil.example"},
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body == {
        "status": "ok",
        "schema_version": "visual_review_db_v1",
        "config_schema_version": "visual_review_app_v1",
        "bind_host": "127.0.0.1",
        "bind_port": 8000,
    }
    assert "access-control-allow-origin" not in {
        k.lower() for k in resp.headers
    }
    assert str(app_config.data_root_path) not in resp.text


def test_collection_upload_list_metadata_and_content_roundtrip(
    app_config: VisualReviewAppConfig,
) -> None:
    app = create_app(app_config)
    img_bytes = make_image_bytes("PNG", size=(30, 20), color=(90, 10, 200))
    expected_sha = hashlib.sha256(img_bytes).hexdigest()

    with TestClient(app, base_url="http://127.0.0.1") as client:
        c_resp = client.post(
            "/api/v1/collections",
            json={"name": "Fixture Set", "description": "synthetic only"},
        )
        assert c_resp.status_code == 201
        cid = c_resp.json()["collection_id"]

        listed = client.get("/api/v1/collections")
        assert listed.status_code == 200
        assert listed.json()["total"] == 1
        assert listed.json()["items"][0]["collection_id"] == cid

        fetched = client.get(f"/api/v1/collections/{cid}")
        assert fetched.status_code == 200
        assert fetched.json()["name"] == "Fixture Set"

        # Upload with deliberately wrong client MIME type; server trusts decoded bytes.
        u_resp = client.post(
            f"/api/v1/collections/{cid}/assets",
            files={"file": ("../../dir/sample.png", img_bytes, "application/octet-stream")},
        )
        assert u_resp.status_code == 201
        asset = u_resp.json()
        assert asset["content_sha256"] == expected_sha
        assert asset["detected_format"] == "PNG"
        assert asset["width"] == 30
        assert asset["height"] == 20
        assert asset["original_filename"] == "sample.png"
        assert asset["exact_duplicate_candidate"] is False
        assert "object_relpath" not in asset
        assert str(app_config.data_root_path) not in u_resp.text

        aid = asset["asset_id"]
        a_list = client.get(f"/api/v1/collections/{cid}/assets")
        assert a_list.status_code == 200
        assert a_list.json()["total"] == 1

        meta = client.get(f"/api/v1/assets/{aid}")
        assert meta.status_code == 200
        assert meta.json()["asset_id"] == aid

        content = client.get(f"/api/v1/assets/{aid}/content")
        assert content.status_code == 200
        assert content.content == img_bytes
        assert content.headers["content-type"] == "image/png"
        assert content.headers["x-content-type-options"] == "nosniff"
        assert content.headers["etag"] == f'"{expected_sha}"'


def test_api_error_contracts_do_not_leak_paths(
    app_config: VisualReviewAppConfig, tmp_path: Path
) -> None:
    small_cfg = load_visual_review_config(
        make_config_dict(tmp_path / "vr_api_small", max_file_bytes=120)
    )
    app = create_app(small_cfg)
    with TestClient(app, base_url="http://127.0.0.1") as client:
        # Invalid / missing collection.
        bad_c = client.get("/api/v1/collections/not-a-uuid")
        assert bad_c.status_code == 404
        assert bad_c.json()["error"]["code"] == "COLLECTION_NOT_FOUND"

        missing_c = client.get(
            "/api/v1/collections/00000000-0000-4000-8000-000000000000"
        )
        assert missing_c.status_code == 404

        col_id = client.post("/api/v1/collections", json={"name": "Errors"}).json()[
            "collection_id"
        ]

        # Unsupported SVG upload.
        svg_resp = client.post(
            f"/api/v1/collections/{col_id}/assets",
            files={"file": ("x.svg", b"<svg></svg>", "image/png")},
        )
        assert svg_resp.status_code == 415
        assert svg_resp.json()["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"

        # Oversized upload.
        big_png = make_image_bytes("PNG", size=(64, 64))
        assert len(big_png) > 120
        big_resp = client.post(
            f"/api/v1/collections/{col_id}/assets",
            files={"file": ("big.png", big_png, "image/png")},
        )
        assert big_resp.status_code == 413
        assert big_resp.json()["error"]["code"] == "IMPORT_LIMIT_EXCEEDED"

        # Unknown extra field on collection creation.
        extra_resp = client.post(
            "/api/v1/collections", json={"name": "Bad", "unexpected": True}
        )
        assert extra_resp.status_code == 422
        assert extra_resp.json()["error"]["code"] == "VALIDATION_ERROR"

        for resp in (bad_c, missing_c, svg_resp, big_resp, extra_resp):
            assert str(small_cfg.data_root_path) not in resp.text
            assert "Traceback" not in resp.text
            assert "DELETE" not in resp.text
