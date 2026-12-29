"""Deterministic, immutable, atomically published index generations (V3).

Large FP32 descriptor arrays stay strictly outside SQLite under:
  <object_store_root>/<collection_id>/indexes/<generation_id>/
    dinov2_embeddings.npy
    row_map.json
    fingerprints.json
    manifest.json
    checksums.sha256

Never overwrites an existing generation. Activates in SQLite via a short
BEGIN IMMEDIATE transaction only after every checksum, shape, norm, and manifest
invariant passes. Failed builds preserve the previous active generation.
"""

from __future__ import annotations

import os
import shutil
import stat
import tempfile
import uuid
from collections.abc import Callable, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from adaptivevision.provenance.hashing import (
    canonical_json_bytes,
    parse_strict_json_bytes,
    sha256_bytes,
)
from adaptivevision.visual_review import __version__ as CODE_VERSION
from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.database import open_connection, write_transaction
from adaptivevision.visual_review.errors import (
    CollectionNotFoundError,
    IndexCorruptError,
    IndexMissingError,
    StorageError,
)
from adaptivevision.visual_review.repositories import (
    AssetRecord,
    CollectionRepository,
    ImportEventRepository,
    IndexGenerationRecord,
    IndexMemberRecord,
    IndexRepository,
)
from adaptivevision.visual_review.retrieval.dinov2_client import (
    DINOV2_PREPROCESSING_VERSION,
    PINNED_DINOV2_REVISION,
    PINNED_MODEL_FILES,
    WorkerAssetInput,
    WorkerRunOutput,
    run_dinov2_worker,
)
from adaptivevision.visual_review.retrieval.exact_search import (
    EXPECTED_EMBEDDING_DIM,
    validate_embedding_matrix,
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
)
from adaptivevision.visual_review.retrieval.hybrid import RANK_FUSION_VERSION
from adaptivevision.visual_review.storage import (
    ImmutableImageStore,
    sha256_file_stream,
    validate_uuid_str,
)

EmbeddingExtractorFn = Callable[
    [str, str, Sequence[WorkerAssetInput], Path], WorkerRunOutput
]


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _atomic_write_file(dest: Path, data: bytes) -> None:
    fd, raw_tmp = tempfile.mkstemp(prefix=".idx.", suffix=".tmp", dir=dest.parent)
    tmp_path = Path(raw_tmp)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp_path, 0o600)
        os.replace(tmp_path, dest)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def _fsync_dir_best_effort(directory: Path) -> None:
    try:
        dir_fd = os.open(directory, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(dir_fd)
    except OSError:
        pass
    finally:
        os.close(dir_fd)


def compute_source_manifest_digest(ordered_assets: Sequence[tuple[str, str]]) -> str:
    """Deterministic digest over sorted (asset_id, content_sha256) pairs."""
    pairs = [[aid, sha] for aid, sha in ordered_assets]
    return sha256_bytes(canonical_json_bytes({"assets": pairs}))


def compute_generation_id(
    *,
    collection_id: str,
    ordered_assets: Sequence[tuple[str, str]],
    source_manifest_digest: str,
    model_revision: str,
    checkpoint_sha256: str,
    processor_digest: str,
    code_version: str = CODE_VERSION,
) -> str:
    """Deterministic content-based generation ID (excludes timestamps)."""
    identity_payload = {
        "schema_version": "index_generation_id_v1",
        "collection_id": collection_id,
        "assets": [[aid, sha] for aid, sha in ordered_assets],
        "source_manifest_digest": source_manifest_digest,
        "canonical_pixel_hash_version": CANONICAL_PIXEL_HASH_VERSION,
        "alpha_composite_policy": ALPHA_COMPOSITE_POLICY,
        "icc_color_policy": ICC_COLOR_POLICY,
        "phash_version": PHASH_VERSION,
        "dhash_version": DHASH_VERSION,
        "dinov2_model_revision": model_revision,
        "dinov2_checkpoint_sha256": checkpoint_sha256,
        "processor_digest": processor_digest,
        "vector_dim": EXPECTED_EMBEDDING_DIM,
        "vector_dtype": "float32",
        "l2_normalized": True,
        "rank_fusion_version": RANK_FUSION_VERSION,
        "code_version": code_version,
    }
    return sha256_bytes(canonical_json_bytes(identity_payload))


def _parse_checksums_file(path: Path) -> dict[str, str]:
    entries: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2 or len(parts[0]) != 64:
            raise IndexCorruptError("invalid checksums.sha256 entry")
        digest, fname = parts
        if "/" in fname or "\\" in fname or ".." in fname or not fname:
            raise IndexCorruptError("unsafe filename in checksums.sha256")
        entries[fname] = digest
    return entries


def verify_generation_directory(
    gen_dir: Path,
    *,
    expected_generation_id: str | None = None,
    expected_manifest_sha256: str | None = None,
) -> dict[str, Any]:
    """Verify every required file, checksum, manifest consistency, and .npy shape/norm."""
    required = {"dinov2_embeddings.npy", "row_map.json", "fingerprints.json", "manifest.json", "checksums.sha256"}
    if os.path.islink(gen_dir) or not gen_dir.is_dir():
        raise IndexCorruptError("index generation directory is missing or invalid")
    for fname in required:
        fpath = gen_dir / fname
        try:
            st = os.lstat(fpath)
        except OSError as exc:
            raise IndexCorruptError("index generation member file is missing") from exc
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
            raise IndexCorruptError("index generation member must be a regular file")

    manifest_path = gen_dir / "manifest.json"
    manifest_sha, _ = sha256_file_stream(manifest_path, error_cls=IndexCorruptError)
    if expected_manifest_sha256 is not None and manifest_sha != expected_manifest_sha256:
        raise IndexCorruptError("index manifest checksum mismatch")

    try:
        manifest = parse_strict_json_bytes(manifest_path.read_bytes())
    except ValueError as exc:
        raise IndexCorruptError("index manifest JSON is corrupt") from exc
    if not isinstance(manifest, dict) or manifest.get("schema_version") != "index_manifest_v1":
        raise IndexCorruptError("index manifest schema mismatch")
    if expected_generation_id is not None and manifest.get("generation_id") != expected_generation_id:
        raise IndexCorruptError("index generation ID mismatch")

    checksums = _parse_checksums_file(gen_dir / "checksums.sha256")
    expected_hashed_files = {"dinov2_embeddings.npy", "row_map.json", "fingerprints.json", "manifest.json"}
    if set(checksums.keys()) != expected_hashed_files:
        raise IndexCorruptError("checksums.sha256 file set mismatch")
    for fname, exp_sha in sorted(checksums.items()):
        actual_sha, _ = sha256_file_stream(gen_dir / fname, error_cls=IndexCorruptError)
        if actual_sha != exp_sha:
            raise IndexCorruptError("index payload checksum verification failed")

    # Verify manifest asset count & embeddings shape/dtype/finiteness/norm.
    emb_path = gen_dir / "dinov2_embeddings.npy"
    try:
        vectors = np.load(emb_path, mmap_mode="r", allow_pickle=False)
        validate_embedding_matrix(np.asarray(vectors), expected_dim=int(manifest["vector_dim"]))
        if vectors.shape[0] != int(manifest["asset_count"]):
            raise ValueError("row count mismatch")
    except Exception as exc:
        raise IndexCorruptError("index embeddings failed validation") from exc

    row_map = parse_strict_json_bytes((gen_dir / "row_map.json").read_bytes())
    if not isinstance(row_map, dict) or len(row_map.get("rows", [])) != int(manifest["asset_count"]):
        raise IndexCorruptError("index row_map.json mismatch")

    return manifest


class IndexBuilder:
    def __init__(
        self,
        config: VisualReviewAppConfig,
        *,
        worker_python: Path | None = None,
        model_dir: Path | None = None,
        embedding_extractor: EmbeddingExtractorFn | None = None,
        model_revision: str = PINNED_DINOV2_REVISION,
        expected_model_files: dict[str, str] | None = None,
        num_threads: int = 2,
    ) -> None:
        self._config = config
        self._worker_python = worker_python
        self._model_dir = model_dir
        self._embedding_extractor = embedding_extractor
        self._model_revision = model_revision
        self._expected_model_files = dict(expected_model_files or PINNED_MODEL_FILES)
        self._num_threads = num_threads
        self._store = ImmutableImageStore(
            data_root=config.data_root_path,
            object_store_root=config.object_store_path,
            temp_root=config.temp_root_path,
        )

    def _snapshot_assets(self, collection_id: str) -> list[AssetRecord]:
        try:
            validate_uuid_str(collection_id, field_name="collection_id")
        except ValueError as exc:
            raise CollectionNotFoundError("collection not found") from exc

        conn = open_connection(self._config)
        try:
            if CollectionRepository(conn).get(collection_id) is None:
                raise CollectionNotFoundError("collection not found")
            rows = conn.execute(
                """
                SELECT * FROM assets
                WHERE collection_id = ?
                ORDER BY asset_id ASC
                """,
                (collection_id,),
            ).fetchall()
        finally:
            conn.close()

        if not rows:
            raise IndexMissingError("collection contains no assets to index")
        return [
            AssetRecord(
                asset_id=str(r["asset_id"]),
                collection_id=str(r["collection_id"]),
                content_sha256=str(r["content_sha256"]),
                object_relpath=str(r["object_relpath"]),
                original_filename=str(r["original_filename"]),
                detected_format=str(r["detected_format"]),
                width=int(r["width"]),
                height=int(r["height"]),
                file_size_bytes=int(r["file_size_bytes"]),
                exif_orientation=(
                    None if r["exif_orientation"] is None else int(r["exif_orientation"])
                ),
                created_at=str(r["created_at"]),
            )
            for r in rows
        ]

    def build_and_activate(self, collection_id: str) -> IndexGenerationRecord:
        assets = self._snapshot_assets(collection_id)
        ordered_pairs = [(a.asset_id, a.content_sha256) for a in assets]
        source_digest = compute_source_manifest_digest(ordered_pairs)
        checkpoint_sha = self._expected_model_files["model.safetensors"]
        processor_digest = self._expected_model_files["preprocessor_config.json"]

        generation_id = compute_generation_id(
            collection_id=collection_id,
            ordered_assets=ordered_pairs,
            source_manifest_digest=source_digest,
            model_revision=self._model_revision,
            checkpoint_sha256=checkpoint_sha,
            processor_digest=processor_digest,
        )
        gen_relpath = f"{collection_id}/indexes/{generation_id}"
        indexes_root = self._config.object_store_path / collection_id / "indexes"
        self._store._ensure_secure_dir(self._config.data_root_path, boundary=self._config.data_root_path)
        self._store._ensure_secure_dir(self._config.object_store_path, boundary=self._config.data_root_path)
        self._store._ensure_secure_dir(indexes_root, boundary=self._config.object_store_path)

        final_gen_dir = indexes_root / generation_id

        # If this exact deterministic generation already exists on disk, verify byte-for-byte and reuse.
        if final_gen_dir.exists() or os.path.islink(final_gen_dir):
            manifest = verify_generation_directory(
                final_gen_dir, expected_generation_id=generation_id
            )
            manifest_sha, _ = sha256_file_stream(
                final_gen_dir / "manifest.json", error_cls=IndexCorruptError
            )
            fp_data = parse_strict_json_bytes((final_gen_dir / "fingerprints.json").read_bytes())
            return self._activate_in_db(
                collection_id=collection_id,
                generation_id=generation_id,
                gen_relpath=gen_relpath,
                manifest_sha=manifest_sha,
                source_digest=source_digest,
                asset_count=len(assets),
                checkpoint_sha=checkpoint_sha,
                processor_digest=processor_digest,
                created_at=str(manifest.get("created_at", _utc_now_iso())),
                assets=assets,
                fp_rows=fp_data["rows"],
            )

        # Build strictly inside a unique temporary directory on the same filesystem.
        tmp_gen_dir = Path(
            tempfile.mkdtemp(prefix=f".tmp.{generation_id[:12]}.", dir=indexes_root)
        )
        os.chmod(tmp_gen_dir, 0o700)
        worker_tmp_dir = tmp_gen_dir / "_worker"
        try:
            # 1. Verify originals & compute deterministic fingerprints per asset.
            fp_rows: list[dict[str, str]] = []
            worker_inputs: list[WorkerAssetInput] = []
            for a in assets:
                handle = self._store.open_verified_content(
                    a.object_relpath,
                    expected_sha256=a.content_sha256,
                    expected_size=a.file_size_bytes,
                )
                handle.close()
                img_path = self._config.object_store_path / a.object_relpath
                px_fp = compute_canonical_pixel_sha256(img_path)
                dhash_hex = compute_dhash_64(img_path)
                phash_hex = compute_phash_64(img_path)
                fp_rows.append(
                    {
                        "asset_id": a.asset_id,
                        "content_sha256": a.content_sha256,
                        "canonical_pixel_sha256": px_fp.digest_sha256,
                        "phash_hex": phash_hex,
                        "dhash_hex": dhash_hex,
                    }
                )
                worker_inputs.append(
                    WorkerAssetInput(
                        asset_id=a.asset_id,
                        object_relpath=a.object_relpath,
                        content_sha256=a.content_sha256,
                        file_size_bytes=a.file_size_bytes,
                    )
                )

            # 2. Extract normalized FP32 DINOv2-small embeddings (real worker or test double).
            worker_tmp_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
            if self._embedding_extractor is not None:
                worker_out = self._embedding_extractor(
                    collection_id, generation_id, worker_inputs, worker_tmp_dir
                )
            else:
                if self._worker_python is None or self._model_dir is None:
                    raise StorageError("worker_python and model_dir are required for index build")
                worker_out = run_dinov2_worker(
                    worker_python=self._worker_python,
                    model_dir=self._model_dir,
                    object_store_root=self._config.object_store_path,
                    collection_id=collection_id,
                    generation_id=generation_id,
                    assets=worker_inputs,
                    output_dir=worker_tmp_dir,
                    num_threads=self._num_threads,
                    model_revision=self._model_revision,
                    expected_model_files=self._expected_model_files,
                )

            # Move verified embeddings payload into final temp generation dir.
            emb_dest = tmp_gen_dir / "dinov2_embeddings.npy"
            os.chmod(worker_out.embeddings_path, 0o600)
            os.replace(worker_out.embeddings_path, emb_dest)
            shutil.rmtree(worker_tmp_dir, ignore_errors=True)

            # 3. Write deterministic JSON payloads & checksums.
            row_map_bytes = canonical_json_bytes({"rows": worker_out.row_map})
            _atomic_write_file(tmp_gen_dir / "row_map.json", row_map_bytes)

            fp_bytes = canonical_json_bytes({"rows": fp_rows})
            _atomic_write_file(tmp_gen_dir / "fingerprints.json", fp_bytes)

            emb_sha, emb_size = sha256_file_stream(emb_dest, error_cls=IndexCorruptError)
            rm_sha, _ = sha256_file_stream(tmp_gen_dir / "row_map.json", error_cls=IndexCorruptError)
            fp_sha, _ = sha256_file_stream(tmp_gen_dir / "fingerprints.json", error_cls=IndexCorruptError)

            created_at = _utc_now_iso()
            manifest_payload = {
                "schema_version": "index_manifest_v1",
                "generation_id": generation_id,
                "collection_id": collection_id,
                "source_manifest_digest": source_digest,
                "asset_count": len(assets),
                "vector_dim": EXPECTED_EMBEDDING_DIM,
                "vector_dtype": "float32",
                "l2_normalized": True,
                "canonical_pixel_hash_version": CANONICAL_PIXEL_HASH_VERSION,
                "alpha_composite_policy": ALPHA_COMPOSITE_POLICY,
                "icc_color_policy": ICC_COLOR_POLICY,
                "phash_version": PHASH_VERSION,
                "dhash_version": DHASH_VERSION,
                "dinov2_model_revision": self._model_revision,
                "dinov2_checkpoint_sha256": checkpoint_sha,
                "processor_digest": processor_digest,
                "preprocessing_version": DINOV2_PREPROCESSING_VERSION,
                "rank_fusion_version": RANK_FUSION_VERSION,
                "code_version": CODE_VERSION,
                "embeddings_file": "dinov2_embeddings.npy",
                "embeddings_sha256": emb_sha,
                "embeddings_size_bytes": emb_size,
                "row_map_sha256": rm_sha,
                "fingerprints_sha256": fp_sha,
                "created_at": created_at,
            }
            manifest_bytes = canonical_json_bytes(manifest_payload)
            _atomic_write_file(tmp_gen_dir / "manifest.json", manifest_bytes)
            manifest_sha, _ = sha256_file_stream(
                tmp_gen_dir / "manifest.json", error_cls=IndexCorruptError
            )

            checksum_lines = [
                f"{emb_sha}  dinov2_embeddings.npy",
                f"{fp_sha}  fingerprints.json",
                f"{manifest_sha}  manifest.json",
                f"{rm_sha}  row_map.json",
            ]
            _atomic_write_file(
                tmp_gen_dir / "checksums.sha256",
                ("\n".join(checksum_lines) + "\n").encode("utf-8"),
            )

            # 4. Full verification prior to atomic promotion.
            verify_generation_directory(
                tmp_gen_dir,
                expected_generation_id=generation_id,
                expected_manifest_sha256=manifest_sha,
            )

            # 5. Atomic promote (os.rename on non-existing dir; never overwrite existing generation).
            if final_gen_dir.exists() or os.path.islink(final_gen_dir):
                raise StorageError("refusing to overwrite existing immutable index generation")
            os.rename(tmp_gen_dir, final_gen_dir)
            _fsync_dir_best_effort(indexes_root)

            # 6. Activate strictly after publication & full verification.
            return self._activate_in_db(
                collection_id=collection_id,
                generation_id=generation_id,
                gen_relpath=gen_relpath,
                manifest_sha=manifest_sha,
                source_digest=source_digest,
                asset_count=len(assets),
                checkpoint_sha=checkpoint_sha,
                processor_digest=processor_digest,
                created_at=created_at,
                assets=assets,
                fp_rows=fp_rows,
            )
        except BaseException:
            if tmp_gen_dir.exists():
                shutil.rmtree(tmp_gen_dir, ignore_errors=True)
            raise

    def _activate_in_db(
        self,
        *,
        collection_id: str,
        generation_id: str,
        gen_relpath: str,
        manifest_sha: str,
        source_digest: str,
        asset_count: int,
        checkpoint_sha: str,
        processor_digest: str,
        created_at: str,
        assets: Sequence[AssetRecord],
        fp_rows: Sequence[dict[str, str]],
    ) -> IndexGenerationRecord:
        record = IndexGenerationRecord(
            generation_id=generation_id,
            collection_id=collection_id,
            generation_relpath=gen_relpath,
            manifest_sha256=manifest_sha,
            source_manifest_digest=source_digest,
            asset_count=asset_count,
            vector_dim=EXPECTED_EMBEDDING_DIM,
            vector_dtype="float32",
            canonical_pixel_hash_version=CANONICAL_PIXEL_HASH_VERSION,
            alpha_composite_policy=ALPHA_COMPOSITE_POLICY,
            icc_color_policy=ICC_COLOR_POLICY,
            phash_version=PHASH_VERSION,
            dhash_version=DHASH_VERSION,
            dinov2_model_revision=self._model_revision,
            dinov2_checkpoint_sha256=checkpoint_sha,
            processor_digest=processor_digest,
            rank_fusion_version=RANK_FUSION_VERSION,
            code_version=CODE_VERSION,
            created_at=created_at,
        )
        members = [
            IndexMemberRecord(
                generation_id=generation_id,
                row_index=idx,
                asset_id=row["asset_id"],
                content_sha256=row["content_sha256"],
                canonical_pixel_sha256=row["canonical_pixel_sha256"],
                phash_hex=row["phash_hex"],
                dhash_hex=row["dhash_hex"],
            )
            for idx, row in enumerate(fp_rows)
        ]
        if [m.asset_id for m in members] != [a.asset_id for a in assets]:
            raise IndexCorruptError("index member ordering mismatch")

        activated_at = _utc_now_iso()
        conn = open_connection(self._config)
        try:
            with write_transaction(conn):
                repo = IndexRepository(conn)
                existing = repo.get_generation(generation_id)
                if existing is not None:
                    if existing.manifest_sha256 != manifest_sha:
                        raise IndexCorruptError("existing generation manifest digest mismatch")
                    record = existing
                else:
                    repo.insert_generation(record)
                    repo.insert_members(members)
                repo.set_active_generation(
                    collection_id=collection_id,
                    generation_id=generation_id,
                    activated_at=activated_at,
                )
                ImportEventRepository(conn).append(
                    event_id=str(uuid.uuid4()),
                    collection_id=collection_id,
                    asset_id=None,
                    event_type="index_generation_activated",
                    created_at=activated_at,
                    metadata={
                        "asset_count": asset_count,
                        "generation_id": generation_id,
                        "manifest_sha256": manifest_sha,
                        "reused_existing": existing is not None,
                    },
                )
        finally:
            conn.close()
        return record
