"""Explicit local CLI entry point for building/activating an immutable index generation.

HTTP endpoints never execute long-running model extraction; run this command locally:
  PYTHONPATH=src .runtime/visual-review-venv/bin/python \
    -m adaptivevision.visual_review.indexing.cli \
    --config <app_config.json> \
    --collection-id <uuid> \
    --worker-python .runtime/bdup-venv/bin/python \
    --model-dir <local_dinov2_dir>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from adaptivevision.visual_review.config import load_visual_review_config
from adaptivevision.visual_review.database import initialize_database
from adaptivevision.visual_review.errors import VisualReviewError
from adaptivevision.visual_review.indexing import IndexBuilder


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build and activate an immutable V3 visual retrieval index generation"
    )
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--collection-id", required=True)
    parser.add_argument("--worker-python", required=True, type=Path)
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--num-threads", type=int, default=2)
    args = parser.parse_args(argv)

    try:
        config = load_visual_review_config(args.config)
        initialize_database(config)
        builder = IndexBuilder(
            config,
            worker_python=args.worker_python,
            model_dir=args.model_dir,
            num_threads=args.num_threads,
        )
        record = builder.build_and_activate(args.collection_id)
        summary = {
            "status": "activated",
            "collection_id": record.collection_id,
            "generation_id": record.generation_id,
            "manifest_sha256": record.manifest_sha256,
            "asset_count": record.asset_count,
        }
        sys.stdout.write(json.dumps(summary, sort_keys=True) + "\n")
        return 0
    except VisualReviewError as exc:
        sys.stderr.write(
            json.dumps({"error": {"code": exc.code, "message": exc.public_message}}) + "\n"
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
