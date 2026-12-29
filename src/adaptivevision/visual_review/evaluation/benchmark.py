"""Deterministic synthetic retrieval benchmark runner & CLI (V5).

Evaluates existing V3 channels independently and jointly WITHOUT modifying any
retrieval algorithm or leaking source-group labels into candidate generation.

All metrics evaluate `same_digital_source_image_group` retrieval — NEVER
physical-unit identity or calibrated probability.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import tempfile
import time
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from adaptivevision.provenance.hashing import canonical_json_bytes, sha256_bytes
from adaptivevision.visual_review.evaluation.synthetic_fixtures import (
    DEFAULT_SEED,
    FIXTURE_PROTOCOL_VERSION,
    IMAGE_SIZE,
    LABEL_SEMANTICS_NOTICE,
    SyntheticFixtureItem,
    generate_synthetic_fixture_set,
)
from adaptivevision.visual_review.retrieval.dinov2_client import (
    DINOV2_PREPROCESSING_VERSION,
    PINNED_DINOV2_REVISION,
    PINNED_MODEL_FILES,
    WorkerAssetInput,
    run_dinov2_worker,
)
from adaptivevision.visual_review.retrieval.exact_search import (
    EXPECTED_EMBEDDING_DIM,
    exact_blocked_cosine_topk,
)
from adaptivevision.visual_review.retrieval.fingerprints import (
    ALPHA_COMPOSITE_POLICY,
    CANONICAL_PIXEL_HASH_VERSION,
    DHASH_VERSION,
    ICC_COLOR_POLICY,
    PHASH_VERSION,
    compute_canonical_pixel_sha256,
    compute_dhash_64,
    compute_phash_64,
    rank_exact_matches,
    rank_hash_candidates,
)
from adaptivevision.visual_review.retrieval.hybrid import (
    RANK_FUSION_VERSION,
    RRF_K,
    merge_hybrid_candidates,
)

BENCHMARK_PROTOCOL_VERSION = "synthetic_retrieval_bench_v1"
DEFAULT_BENCHMARK_SEED = DEFAULT_SEED


def _score_ranked_list(
    *,
    query_ids: Sequence[str],
    ranked_by_query: dict[str, list[str]],
    relevant_by_query: dict[str, set[str]],
    distractor_ids: set[str],
    ks: Sequence[int] = (1, 5, 10),
) -> dict[str, Any]:
    """Compute deterministic retrieval metrics for same-digital-source-group relevance."""
    recall_sums: dict[int, float] = {k: 0.0 for k in ks}
    mrr_sum = 0.0
    cand_sizes: list[int] = []
    total_relevant = 0
    total_covered = 0
    distractor_hits_at_5 = 0
    distractor_hits_at_10 = 0

    for qid in query_ids:
        ranked = ranked_by_query[qid]
        rel = relevant_by_query[qid]
        cand_sizes.append(len(ranked))
        total_relevant += len(rel)
        total_covered += sum(1 for cid in ranked if cid in rel)

        for k in ks:
            top_k = ranked[:k]
            hits = sum(1 for cid in top_k if cid in rel)
            recall_sums[k] += (hits / len(rel)) if rel else 0.0

        rr = 0.0
        for rank_idx, cid in enumerate(ranked, start=1):
            if cid in rel:
                rr = 1.0 / rank_idx
                break
        mrr_sum += rr

        if any(cid in distractor_ids for cid in ranked[:5]):
            distractor_hits_at_5 += 1
        if any(cid in distractor_ids for cid in ranked[:10]):
            distractor_hits_at_10 += 1

    n_q = len(query_ids) or 1
    return {
        "query_count": len(query_ids),
        "recall_at_k": {f"recall@{k}": round(recall_sums[k] / n_q, 6) for k in ks},
        "mrr": round(mrr_sum / n_q, 6),
        "mean_candidate_set_size": round(sum(cand_sizes) / n_q, 6),
        "total_relevant_pairs": total_relevant,
        "covered_relevant_pairs": total_covered,
        "relevant_candidate_coverage": round(
            (total_covered / total_relevant) if total_relevant else 0.0, 6
        ),
        "distractor_in_top5_query_rate": round(distractor_hits_at_5 / n_q, 6),
        "distractor_in_top10_query_rate": round(distractor_hits_at_10 / n_q, 6),
    }


def _evaluate_fixture_set(
    *,
    items: Sequence[SyntheticFixtureItem],
    canonical_pixel_map: dict[str, str],
    phash_map: dict[str, str],
    dhash_map: dict[str, str],
    embeddings: np.ndarray,
    top_k_per_channel: int,
    top_k_final: int,
    block_size: int,
) -> dict[str, Any]:
    ordered_ids = [item.asset_id for item in items]
    raw_map = {item.asset_id: item.content_sha256 for item in items}
    by_id = {item.asset_id: item for item in items}
    anchors = sorted([item for item in items if item.is_anchor], key=lambda x: x.image_id)
    query_ids = [a.asset_id for a in anchors]
    distractor_ids = {item.asset_id for item in items if item.is_distractor}

    # Labels are accessed strictly AFTER retrieval completes (zero leakage).
    all_relevant: dict[str, set[str]] = {}
    transformed_only_relevant: dict[str, set[str]] = {}
    for a in anchors:
        all_relevant[a.asset_id] = {
            item.asset_id
            for item in items
            if item.source_group_id == a.source_group_id and item.asset_id != a.asset_id
        }
        transformed_only_relevant[a.asset_id] = {
            item.asset_id
            for item in items
            if (
                item.source_group_id == a.source_group_id
                and item.asset_id != a.asset_id
                and not item.is_exact_or_pixel_variant
            )
        }

    channels: dict[str, dict[str, list[str]]] = {
        "exact_raw_sha256": {},
        "canonical_pixel_sha256": {},
        "dhash_64_s3_v1": {},
        "phash_64_s3_v1": {},
        "dinov2_small_cls": {},
        "hybrid_rrf_k60_v1": {},
    }

    for qid in query_ids:
        q_idx = ordered_ids.index(qid)
        q_vec = np.array(embeddings[q_idx], dtype=np.float32, copy=True)

        # Pure label-blind retrieval calls using existing V3 modules verbatim.
        exact_raw = rank_exact_matches(
            query_asset_id=qid,
            query_digest=raw_map[qid],
            gallery_digests=raw_map,
        )
        exact_px = rank_exact_matches(
            query_asset_id=qid,
            query_digest=canonical_pixel_map[qid],
            gallery_digests=canonical_pixel_map,
        )
        dh_cands = rank_hash_candidates(
            query_asset_id=qid,
            gallery_hashes=dhash_map,
            top_k=top_k_per_channel,
        )
        ph_cands = rank_hash_candidates(
            query_asset_id=qid,
            gallery_hashes=phash_map,
            top_k=top_k_per_channel,
        )
        dv_cands = exact_blocked_cosine_topk(
            query_vector=q_vec,
            gallery_vectors=embeddings,
            gallery_asset_ids=ordered_ids,
            query_asset_id=qid,
            top_k=top_k_per_channel,
            block_size=block_size,
            expected_dim=EXPECTED_EMBEDDING_DIM,
        )
        merged = merge_hybrid_candidates(
            query_asset_id=qid,
            exact_raw_matches=exact_raw,
            canonical_pixel_matches=exact_px,
            phash_candidates=ph_cands,
            dhash_candidates=dh_cands,
            dinov2_candidates=dv_cands,
            top_k_final=top_k_final,
            include_fusion=True,
        )

        channels["exact_raw_sha256"][qid] = [aid for aid, _ in exact_raw]
        channels["canonical_pixel_sha256"][qid] = [aid for aid, _ in exact_px]
        channels["dhash_64_s3_v1"][qid] = [c.asset_id for c in dh_cands]
        channels["phash_64_s3_v1"][qid] = [c.asset_id for c in ph_cands]
        channels["dinov2_small_cls"][qid] = [c.asset_id for c in dv_cands]
        channels["hybrid_rrf_k60_v1"][qid] = [c.asset_id for c in merged]

    per_channel_all: dict[str, Any] = {}
    per_channel_transformed: dict[str, Any] = {}
    for ch_name, ranked_map in channels.items():
        per_channel_all[ch_name] = _score_ranked_list(
            query_ids=query_ids,
            ranked_by_query=ranked_map,
            relevant_by_query=all_relevant,
            distractor_ids=distractor_ids,
        )
        per_channel_transformed[ch_name] = _score_ranked_list(
            query_ids=query_ids,
            ranked_by_query=ranked_map,
            relevant_by_query=transformed_only_relevant,
            distractor_ids=distractor_ids,
        )

    fixture_manifest_digest = sha256_bytes(
        canonical_json_bytes(
            [
                {
                    "asset_id": it.asset_id,
                    "image_id": it.image_id,
                    "source_group_id": it.source_group_id,
                    "transform_type": it.transform_type,
                    "content_sha256": it.content_sha256,
                }
                for it in items
            ]
        )
    )
    return {
        "fixture_manifest_sha256": fixture_manifest_digest,
        "label_scope_all_same_source_group": per_channel_all,
        "label_scope_transformed_only_excluding_exact_and_reencoded": per_channel_transformed,
        "sample_per_source_count": {
            by_id[qid].source_group_id: len(all_relevant[qid]) for qid in query_ids
        },
    }


def run_synthetic_benchmark(
    *,
    worker_python: Path,
    model_dir: Path,
    seed: int = DEFAULT_BENCHMARK_SEED,
    top_k_per_channel: int = 10,
    top_k_final: int = 10,
    block_size: int = 16,
    num_threads: int = 2,
    work_root: Path | None = None,
) -> dict[str, Any]:
    """Run the deterministic offline synthetic retrieval benchmark inside an isolated temp dir."""
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(
        prefix="av_v5_bench_", dir=None if work_root is None else str(work_root)
    ) as td:
        base = Path(td)
        store_root = base / "store"
        worker_out = base / "worker"
        store_root.mkdir(mode=0o700, parents=True, exist_ok=True)
        worker_out.mkdir(mode=0o700, parents=True, exist_ok=True)

        items = generate_synthetic_fixture_set(store_root, seed=seed)

        canonical_pixel_map: dict[str, str] = {}
        phash_map: dict[str, str] = {}
        dhash_map: dict[str, str] = {}
        worker_inputs: list[WorkerAssetInput] = []
        for item in items:
            fpath = store_root / item.object_relpath
            canonical_pixel_map[item.asset_id] = compute_canonical_pixel_sha256(fpath).digest_sha256
            phash_map[item.asset_id] = compute_phash_64(fpath)
            dhash_map[item.asset_id] = compute_dhash_64(fpath)
            worker_inputs.append(
                WorkerAssetInput(
                    asset_id=item.asset_id,
                    object_relpath=item.object_relpath,
                    content_sha256=item.content_sha256,
                    file_size_bytes=item.file_size_bytes,
                )
            )

        worker_res = run_dinov2_worker(
            worker_python=worker_python,
            model_dir=model_dir,
            object_store_root=store_root,
            collection_id="00000000-0000-5000-8000-000000000001",
            generation_id="0" * 64,
            assets=worker_inputs,
            output_dir=worker_out,
            num_threads=num_threads,
            model_revision=PINNED_DINOV2_REVISION,
            expected_model_files=PINNED_MODEL_FILES,
        )
        embeddings = np.load(worker_res.embeddings_path, allow_pickle=False)
        evaluated = _evaluate_fixture_set(
            items=items,
            canonical_pixel_map=canonical_pixel_map,
            phash_map=phash_map,
            dhash_map=dhash_map,
            embeddings=embeddings,
            top_k_per_channel=top_k_per_channel,
            top_k_final=top_k_final,
            block_size=block_size,
        )
        elapsed_s = round(time.perf_counter() - started, 4)

    deterministic_core = {
        "benchmark_protocol_version": BENCHMARK_PROTOCOL_VERSION,
        "fixture_protocol_version": FIXTURE_PROTOCOL_VERSION,
        "seed": seed,
        "label_semantics": LABEL_SEMANTICS_NOTICE,
        "fixture_counts": {
            "total_images": len(items),
            "anchor_queries": sum(1 for x in items if x.is_anchor),
            "source_groups": len({x.source_group_id for x in items if not x.is_distractor and not x.is_unrelated}),
            "distractors": sum(1 for x in items if x.is_distractor),
            "unrelated": sum(1 for x in items if x.is_unrelated),
            "dimensions": f"{IMAGE_SIZE}x{IMAGE_SIZE}",
        },
        "retrieval_config": {
            "canonical_pixel_hash_version": CANONICAL_PIXEL_HASH_VERSION,
            "alpha_composite_policy": ALPHA_COMPOSITE_POLICY,
            "icc_color_policy": ICC_COLOR_POLICY,
            "phash_version": PHASH_VERSION,
            "dhash_version": DHASH_VERSION,
            "dinov2_preprocessing_version": DINOV2_PREPROCESSING_VERSION,
            "dinov2_model_name": "facebook/dinov2-small",
            "dinov2_model_revision": PINNED_DINOV2_REVISION,
            "dinov2_checkpoint_sha256": PINNED_MODEL_FILES["model.safetensors"],
            "vector_dim": EXPECTED_EMBEDDING_DIM,
            "vector_dtype": "float32",
            "device": "cpu",
            "batch_size": 1,
            "top_k_per_channel": top_k_per_channel,
            "top_k_final": top_k_final,
            "block_size": block_size,
            "rank_fusion_version": RANK_FUSION_VERSION,
            "rrf_k": RRF_K,
        },
        "results": evaluated,
        "score_disclosure": (
            "Synthetic benchmark metrics measure retrieval of same-digital-source-image "
            "variants only — NOT physical-unit identity accuracy, calibrated confidence, "
            "or real industrial performance."
        ),
    }
    deterministic_digest = sha256_bytes(canonical_json_bytes(deterministic_core))

    return {
        **deterministic_core,
        "deterministic_output_sha256": deterministic_digest,
        "nondeterministic_telemetry": {
            "run_timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "elapsed_seconds": elapsed_s,
            "worker_peak_rss_bytes": worker_res.result_metadata.get("peak_rss_bytes"),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "python_version": platform.python_version(),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run deterministic V5 synthetic visual retrieval benchmark (offline CPU)"
    )
    parser.add_argument("--worker-python", required=True, type=Path)
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=DEFAULT_BENCHMARK_SEED)
    parser.add_argument("--top-k-per-channel", type=int, default=10)
    parser.add_argument("--top-k-final", type=int, default=10)
    parser.add_argument("--block-size", type=int, default=16)
    parser.add_argument("--num-threads", type=int, default=2)
    parser.add_argument("--output-json", type=Path, default=None)
    args = parser.parse_args(argv)

    result = run_synthetic_benchmark(
        worker_python=args.worker_python,
        model_dir=args.model_dir,
        seed=args.seed,
        top_k_per_channel=args.top_k_per_channel,
        top_k_final=args.top_k_final,
        block_size=args.block_size,
        num_threads=args.num_threads,
    )
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output_json is not None:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(rendered, encoding="utf-8")
    sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
