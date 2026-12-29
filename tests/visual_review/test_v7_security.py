"""V7 security regression tests: Host-header, CSRF Origin, headers, diagnostics, CLI, runpy."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from adaptivevision.visual_review.api import create_app
from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import initialize_database

_REPO_ROOT = Path(__file__).resolve().parents[2]


def test_loopback_host_allowlist_blocks_dns_rebinding(
    app_config: VisualReviewAppConfig,
) -> None:
    initialize_database(app_config)
    app = create_app(app_config)

    # Allowed loopback hosts pass.
    for ok_url in ("http://127.0.0.1:8000", "http://localhost:5173", "http://[::1]:8000"):
        with TestClient(app, base_url=ok_url) as client:
            r = client.get("/api/v1/healthz")
            assert r.status_code == 200, f"expected 200 for {ok_url}"

    # Non-loopback / DNS-rebinding / TestClient default hosts are rejected (400).
    for bad_host in ("evil.example", "evil.example:8000", "0.0.0.0:8000", "192.168.1.5", "testserver", "user@127.0.0.1"):
        with TestClient(app, base_url="http://127.0.0.1:8000") as client:
            r = client.get("/api/v1/healthz", headers={"host": bad_host})
            assert r.status_code == 400, f"expected 400 for Host={bad_host}"
            assert r.json()["error"]["code"] == "INVALID_HOST"
            assert r.headers["x-content-type-options"] == "nosniff"
            assert r.headers["x-frame-options"] == "DENY"


def test_cross_origin_mutating_request_rejected_and_security_headers_present(
    app_config: VisualReviewAppConfig,
) -> None:
    initialize_database(app_config)
    app = create_app(app_config)

    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        # Cross-origin browser POST blocked (403).
        bad = client.post(
            "/api/v1/collections",
            headers={"Origin": "https://attacker.example"},
            json={"name": "Blocked"},
        )
        assert bad.status_code == 403
        assert bad.json()["error"]["code"] == "CROSS_ORIGIN_REJECTED"

        # Same-origin loopback POST allowed (201).
        good = client.post(
            "/api/v1/collections",
            headers={"Origin": "http://127.0.0.1:8000"},
            json={"name": "Allowed"},
        )
        assert good.status_code == 201

        # Security headers enforced across API & diagnostics responses.
        diag = client.get("/api/v1/diagnostics")
        assert diag.status_code == 200
        assert diag.headers["cache-control"] == "no-store"
        assert diag.headers["x-content-type-options"] == "nosniff"
        assert diag.headers["referrer-policy"] == "no-referrer"
        assert diag.headers["x-frame-options"] == "DENY"
        assert diag.headers["cross-origin-resource-policy"] == "same-origin"
        assert diag.headers["cross-origin-opener-policy"] == "same-origin"
        csp = diag.headers["content-security-policy"]
        assert "default-src 'self'" in csp
        assert "frame-ancestors 'none'" in csp
        assert "object-src 'none'" in csp


def test_demo_cli_validation_and_zero_runpy_warning() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            "-W",
            "error::RuntimeWarning",
            "-m",
            "adaptivevision.visual_review.demo.cli",
            "--help",
        ],
        cwd=str(_REPO_ROOT),
        env={"PYTHONPATH": "src", "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "RuntimeWarning" not in proc.stderr

    bad_port = subprocess.run(
        [
            sys.executable,
            "-m",
            "adaptivevision.visual_review.demo.cli",
            "--self-test",
            "--port",
            "99999",
            "--worker-python",
            "x",
            "--model-dir",
            "y",
        ],
        cwd=str(_REPO_ROOT),
        env={"PYTHONPATH": "src", "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert bad_port.returncode != 0
    assert "--port" in bad_port.stderr

    bad_max = subprocess.run(
        [
            sys.executable,
            "-m",
            "adaptivevision.visual_review.demo.cli",
            "--self-test",
            "--max-images",
            "1",
            "--worker-python",
            "x",
            "--model-dir",
            "y",
        ],
        cwd=str(_REPO_ROOT),
        env={"PYTHONPATH": "src", "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert bad_max.returncode != 0
    assert "--max-images" in bad_max.stderr

    # Verify indexing.cli imports cleanly in a fresh process (no circular import with diagnostics).
    idx_cli = subprocess.run(
        [sys.executable, "-m", "adaptivevision.visual_review.indexing.cli", "--help"],
        cwd=str(_REPO_ROOT),
        env={"PYTHONPATH": "src", "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert idx_cli.returncode == 0, idx_cli.stderr
