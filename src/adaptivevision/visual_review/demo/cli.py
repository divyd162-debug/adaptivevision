"""Ephemeral loopback demonstration CLI for AdaptiveVision Visual Retrieval & Review (V6).

Creates an isolated TemporaryDirectory outside the Git repository, exercises the
REAL ingestion/validation/storage/SQLite/offline-DINOv2/search/review/export
pathways using deterministic generated synthetic images (`synthetic_fixture_v1`),
and deletes the temporary directory safely on exit.

Never writes to the user's persistent DATA_ROOT and never ingests VisA/TWIN images.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from adaptivevision.visual_review.api import create_app
from adaptivevision.visual_review.config import (
    CONFIG_SCHEMA_VERSION,
    V2_ALLOWED_FORMATS,
    V2_MAX_FILE_BYTES,
    V2_MAX_IMAGE_HEIGHT,
    V2_MAX_IMAGE_PIXELS,
    V2_MAX_IMAGE_WIDTH,
    VisualReviewAppConfig,
)
from adaptivevision.visual_review.database import initialize_database
from adaptivevision.visual_review.evaluation.synthetic_fixtures import (
    DEFAULT_SEED,
    FIXTURE_PROTOCOL_VERSION,
    generate_synthetic_fixture_set,
)
from adaptivevision.visual_review.indexing import IndexBuilder


def _build_ephemeral_config(workspace_root: Path, *, port: int = 8000) -> VisualReviewAppConfig:
    resolved_root = (workspace_root / "app_data").resolve(strict=False)
    resolved_root.mkdir(parents=True, exist_ok=True)
    return VisualReviewAppConfig(
        config_schema_version=CONFIG_SCHEMA_VERSION,
        data_root=str(resolved_root),
        database_path=str(resolved_root / "visual_review" / "database" / "visual_review.sqlite3"),
        object_store_root=str(resolved_root / "visual_review" / "collections"),
        temp_root=str(resolved_root / "visual_review" / "tmp"),
        max_file_bytes=V2_MAX_FILE_BYTES,
        max_width=V2_MAX_IMAGE_WIDTH,
        max_height=V2_MAX_IMAGE_HEIGHT,
        max_pixels=V2_MAX_IMAGE_PIXELS,
        allowed_formats=V2_ALLOWED_FORMATS,
        bind_host="127.0.0.1",
        bind_port=port,
        log_level="INFO",
    )


def _populate_ephemeral_demo(
    *,
    workspace_root: Path,
    worker_python: Path,
    model_dir: Path,
    spa_dist_dir: Path | None,
    seed: int,
    port: int,
    max_images: int | None,
) -> tuple[VisualReviewAppConfig, Any, dict[str, Any]]:
    """Generate synthetic images in a staging dir and ingest/index via real production code."""
    config = _build_ephemeral_config(workspace_root, port=port)
    initialize_database(config)

    staging_root = workspace_root / "generated_fixtures"
    staging_root.mkdir(parents=True, exist_ok=True)
    generated = generate_synthetic_fixture_set(staging_root, seed=seed)
    if max_images is not None:
        # Keep deterministic slice starting with anchors + exact/webp variants when requested.
        anchors = [x for x in generated if x.is_anchor]
        others = [x for x in generated if not x.is_anchor]
        selected = (anchors + others)[:max_images]
    else:
        selected = generated

    app = create_app(
        config,
        spa_dist_dir=spa_dist_dir,
        worker_python=worker_python,
        model_dir=model_dir,
    )

    with TestClient(app, base_url="http://127.0.0.1") as client:
        col_resp = client.post(
            "/api/v1/collections",
            json={
                "name": "Synthetic Demo Collection (ephemeral)",
                "description": (
                    f"Deterministic generated digital fixtures ({FIXTURE_PROTOCOL_VERSION}, "
                    f"seed={seed}). Source groups are NOT physical-unit identity ground truth."
                ),
            },
        )
        if col_resp.status_code != 201:
            raise RuntimeError(f"demo collection creation failed: {col_resp.status_code}")
        collection_id = str(col_resp.json()["collection_id"])

        ingested: list[dict[str, Any]] = []
        dup_candidates = 0
        for item in selected:
            src_path = staging_root / item.object_relpath
            raw_bytes = src_path.read_bytes()
            mime = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}[item.image_format]
            upload_resp = client.post(
                f"/api/v1/collections/{collection_id}/assets",
                files={"file": (src_path.name, raw_bytes, mime)},
            )
            if upload_resp.status_code != 201:
                raise RuntimeError(
                    f"demo upload failed for {src_path.name}: {upload_resp.status_code}"
                )
            body = upload_resp.json()
            if body["exact_duplicate_candidate"]:
                dup_candidates += 1
            ingested.append(body)

    gen = IndexBuilder(
        config,
        worker_python=worker_python,
        model_dir=model_dir,
    ).build_and_activate(collection_id)

    info: dict[str, Any] = {
        "fixture_protocol_version": FIXTURE_PROTOCOL_VERSION,
        "seed": seed,
        "collection_id": collection_id,
        "ingested_asset_count": len(ingested),
        "exact_duplicate_candidate_count": dup_candidates,
        "generation_id": gen.generation_id,
        "manifest_sha256": gen.manifest_sha256,
        "anchor_asset_id": ingested[0]["asset_id"] if ingested else None,
        "ingested_assets": ingested,
    }
    return config, app, info


def run_ephemeral_demo_self_test(
    *,
    worker_python: Path,
    model_dir: Path,
    spa_dist_dir: Path | None = None,
    seed: int = DEFAULT_SEED,
    max_images: int | None = None,
) -> dict[str, Any]:
    """Run the complete end-to-end demo workflow ephemerally and verify every invariant."""
    with tempfile.TemporaryDirectory(prefix="av_v6_demo_") as td:
        workspace = Path(td)
        _, app, info = _populate_ephemeral_demo(
            workspace_root=workspace,
            worker_python=worker_python,
            model_dir=model_dir,
            spa_dist_dir=spa_dist_dir,
            seed=seed,
            port=8000,
            max_images=max_images,
        )
        collection_id = info["collection_id"]
        with TestClient(app, base_url="http://127.0.0.1") as client:
            # 1. Startup diagnostics (verify no paths leaked!).
            diag_resp = client.get("/api/v1/diagnostics")
            if diag_resp.status_code != 200:
                raise RuntimeError("diagnostics endpoint failed")
            diag = diag_resp.json()
            if diag["status"] != "ready" or diag["worker"]["status"] != "ready":
                raise RuntimeError("diagnostics reported non-ready state")
            if str(workspace) in diag_resp.text or str(model_dir) in diag_resp.text:
                raise RuntimeError("diagnostics leaked local filesystem path")

            # 2. Index status.
            idx_resp = client.get(f"/api/v1/collections/{collection_id}/index")
            if idx_resp.status_code != 200 or idx_resp.json()["status"] != "ready":
                raise RuntimeError("index status is not ready")

            # 3. Search candidates using an uploaded asset.
            query_asset_id = str(info["ingested_assets"][0]["asset_id"])
            search_resp = client.post(
                f"/api/v1/collections/{collection_id}/search",
                json={
                    "query_asset_id": query_asset_id,
                    "top_k_per_channel": 10,
                    "top_k_final": 10,
                    "include_fusion": True,
                },
            )
            if search_resp.status_code != 200:
                raise RuntimeError("search failed")
            sbody = search_resp.json()
            if not sbody["candidates"]:
                raise RuntimeError("search returned zero candidates")
            top_cand = sbody["candidates"][0]
            cand_id = str(top_cand["asset_id"])

            # 4. Verify validation rejects invalid insufficient-quality combination.
            bad_rev = client.post(
                "/api/v1/reviews",
                json={
                    "collection_id": collection_id,
                    "presented_query_asset_id": query_asset_id,
                    "presented_candidate_asset_id": cand_id,
                    "physical_unit_relationship": "same",
                    "product_model_relationship": "same",
                    "visual_relationship": "similar",
                    "assessment_quality": "insufficient_image_quality",
                    "rationale": "should fail",
                    "evidence_codes": ["distinct_physical_markings"],
                },
            )
            if bad_rev.status_code != 422:
                raise RuntimeError("expected 422 on invalid ontology payload")

            # 5. Record an initial retrieval-backed human review assertion (manual demo action).
            snapshot = {
                "generation_id": sbody["generation_id"],
                "query_asset_id": query_asset_id,
                "candidate_asset_id": cand_id,
                "retrieval_schema_version": "retrieval_v1",
                "retrieval_reasons": top_cand["retrieval_reasons"],
                "exact_raw_sha256_match": top_cand["exact_raw_sha256_match"],
                "exact_raw_sha256_rank": top_cand["exact_raw_sha256_rank"],
                "canonical_pixel_sha256_match": top_cand["canonical_pixel_sha256_match"],
                "canonical_pixel_sha256_rank": top_cand["canonical_pixel_sha256_rank"],
                "phash_distance": top_cand["phash_distance"],
                "phash_rank": top_cand["phash_rank"],
                "dhash_distance": top_cand["dhash_distance"],
                "dhash_rank": top_cand["dhash_rank"],
                "dinov2_cosine": top_cand["dinov2_cosine"],
                "dinov2_rank": top_cand["dinov2_rank"],
                "rank_fusion_version": sbody["rank_fusion_version"],
                "rrf_score": top_cand["rrf_score"],
                "fusion_rank": top_cand["fusion_rank"],
            }
            ev1_resp = client.post(
                "/api/v1/reviews",
                json={
                    "collection_id": collection_id,
                    "presented_query_asset_id": query_asset_id,
                    "presented_candidate_asset_id": cand_id,
                    "physical_unit_relationship": "unknown",
                    "product_model_relationship": "unknown",
                    "visual_relationship": "similar",
                    "assessment_quality": "sufficient",
                    "rationale": "Demo self-test initial assertion (not derived from labels).",
                    "reviewer_label": "demo-self-test",
                    "retrieval_source": "retrieval",
                    "retrieval_snapshot": snapshot,
                    "idempotency_key": "demo-ev-1",
                },
            )
            if ev1_resp.status_code != 201:
                raise RuntimeError("initial review creation failed")
            ev1 = ev1_resp.json()

            # 6. Supersede with an explicit correction.
            ev2_resp = client.post(
                "/api/v1/reviews",
                json={
                    "collection_id": collection_id,
                    "presented_query_asset_id": cand_id,
                    "presented_candidate_asset_id": query_asset_id,
                    "physical_unit_relationship": "unknown",
                    "product_model_relationship": "unknown",
                    "visual_relationship": "unknown",
                    "assessment_quality": "insufficient_image_quality",
                    "rationale": "Demo self-test superseding assertion.",
                    "reviewer_label": "demo-self-test",
                    "retrieval_source": "manual",
                    "supersedes_event_id": ev1["event_id"],
                    "idempotency_key": "demo-ev-2",
                },
            )
            if ev2_resp.status_code != 201:
                raise RuntimeError("superseding review creation failed")
            ev2 = ev2_resp.json()

            # 7. Verify authoritative is_current on collection events endpoint.
            evs_resp = client.get(f"/api/v1/collections/{collection_id}/review-events")
            if evs_resp.status_code != 200:
                raise RuntimeError("review-events query failed")
            ev_map = {e["event_id"]: e["is_current"] for e in evs_resp.json()["items"]}
            if ev_map.get(ev2["event_id"]) is not True or ev_map.get(ev1["event_id"]) is not False:
                raise RuntimeError("authoritative is_current mismatch in review-events")

            # 8. Export sanitized audit JSONL and verify SHA-256 round-trip.
            exp_resp = client.get(f"/api/v1/collections/{collection_id}/reviews/export")
            if exp_resp.status_code != 200:
                raise RuntimeError("export failed")
            lines = exp_resp.text.splitlines()
            manifest = json.loads(lines[0])
            events_blob = ("\n".join(lines[1:]) + "\n").encode("utf-8")
            actual_sha = hashlib.sha256(events_blob).hexdigest()
            if actual_sha != manifest["content_sha256"] or actual_sha != exp_resp.headers["x-export-content-sha256"]:
                raise RuntimeError("export checksum mismatch")
            if str(workspace) in exp_resp.text or "idempotency_key" in exp_resp.text:
                raise RuntimeError("export leaked sensitive field")

            # 9. Optional SPA/API route check when dist dir provided.
            spa_ok = None
            if spa_dist_dir is not None and spa_dist_dir.is_dir():
                r_spa = client.get("/")
                r_api_404 = client.get("/api/v1/nonexistent-demo-route")
                spa_ok = (
                    r_spa.status_code == 200
                    and "AdaptiveVision" in r_spa.text
                    and r_api_404.status_code == 404
                    and "AdaptiveVision" not in r_api_404.text
                )
                if not spa_ok:
                    raise RuntimeError("SPA/API route check failed")

        summary = {
            "status": "passed",
            "ephemeral_workspace_cleaned": True,
            "fixture_protocol_version": info["fixture_protocol_version"],
            "seed": info["seed"],
            "collection_id": collection_id,
            "ingested_asset_count": info["ingested_asset_count"],
            "exact_duplicate_candidate_count": info["exact_duplicate_candidate_count"],
            "generation_id": info["generation_id"],
            "search_candidate_count": len(sbody["candidates"]),
            "score_disclosure": sbody["score_disclosure"],
            "diagnostics": diag,
            "review_events_created": 2,
            "authoritative_is_current_verified": True,
            "export_record_count": manifest["record_count"],
            "export_content_sha256": actual_sha,
            "spa_api_route_check": spa_ok,
        }
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run AdaptiveVision Visual Retrieval & Review ephemeral synthetic demo (loopback only)"
    )
    parser.add_argument("--worker-python", required=True, type=Path)
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--spa-dist-dir", type=Path, default=None)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--max-images", type=int, default=None)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--self-test", action="store_true")
    mode.add_argument("--serve", action="store_true")
    args = parser.parse_args(argv)
    if args.port < 1 or args.port > 65535:
        parser.error("--port must be between 1 and 65535")
    if args.max_images is not None and args.max_images < 2:
        parser.error("--max-images must be >= 2 when specified")

    if args.self_test:
        summary = run_ephemeral_demo_self_test(
            worker_python=args.worker_python,
            model_dir=args.model_dir,
            spa_dist_dir=args.spa_dist_dir,
            seed=args.seed,
            max_images=args.max_images,
        )
        sys.stdout.write(json.dumps(summary, indent=2, sort_keys=True) + "\n")
        return 0

    import uvicorn

    with tempfile.TemporaryDirectory(prefix="av_v6_demo_") as td:
        workspace = Path(td)
        config, app, info = _populate_ephemeral_demo(
            workspace_root=workspace,
            worker_python=args.worker_python,
            model_dir=args.model_dir,
            spa_dist_dir=args.spa_dist_dir,
            seed=args.seed,
            port=args.port,
            max_images=args.max_images,
        )
        sys.stdout.write(
            json.dumps(
                {
                    "mode": "ephemeral_loopback_serve",
                    "url": f"http://{config.bind_host}:{config.bind_port}",
                    "collection_id": info["collection_id"],
                    "ingested_asset_count": info["ingested_asset_count"],
                    "generation_id": info["generation_id"],
                    "note": "Workspace is ephemeral and deleted on exit.",
                },
                sort_keys=True,
            )
            + "\n"
        )
        sys.stdout.flush()
        uvicorn.run(app, host=config.bind_host, port=config.bind_port, log_level=config.log_level.lower())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
