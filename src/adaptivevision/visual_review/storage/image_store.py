"""Immutable copy-only original-image storage with streaming SHA-256 and atomic promote.

Layout under object_store_root (strictly outside Git, inside data_root):
  <collection_id>/originals/<sha256[:2]>/<asset_id><canonical_ext>

Uses 0700 directories, 0600 files, O_NOFOLLOW regular-file checks, same-volume
staging under temp_root, fsync, and os.replace after verifying any existing
destination (never blindly overwriting mismatched content).
"""

from __future__ import annotations

import errno
import hashlib
import os
import re
import stat
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from adaptivevision.visual_review.errors import (
    AssetIntegrityError,
    FileTooLargeError,
    InvalidImageError,
    StorageError,
)

_UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
)
_SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
_CANONICAL_EXT_RE = re.compile(r"^\.(jpg|png|webp)$")
_CHUNK_SIZE = 65536


@dataclass(frozen=True)
class StagedFile:
    path: Path
    content_sha256: str
    file_size_bytes: int


class StagingWriter:
    """Incremental file-backed staging writer enforcing max_file_bytes during streaming."""

    def __init__(self, tmp_path: Path, fd: int, *, max_file_bytes: int) -> None:
        self._tmp_path = tmp_path
        self._handle = os.fdopen(fd, "wb")
        self._digest = hashlib.sha256()
        self._total = 0
        self._max_file_bytes = max_file_bytes
        self._closed = False
        self._committed = False

    def write(self, chunk: bytes) -> None:
        if self._closed:
            raise StorageError("staging writer is already closed")
        if not chunk:
            return
        self._total += len(chunk)
        if self._total > self._max_file_bytes:
            self.abort()
            raise FileTooLargeError("uploaded file exceeds maximum allowed size")
        self._digest.update(chunk)
        self._handle.write(chunk)

    def finish(self) -> StagedFile:
        if self._closed:
            raise StorageError("staging writer is already closed")
        try:
            self._handle.flush()
            os.fsync(self._handle.fileno())
        finally:
            self._handle.close()
            self._closed = True
        if self._total == 0:
            self._unlink_quietly()
            raise InvalidImageError("uploaded image file is empty")
        os.chmod(self._tmp_path, 0o600)
        self._committed = True
        return StagedFile(
            path=self._tmp_path,
            content_sha256=self._digest.hexdigest(),
            file_size_bytes=self._total,
        )

    def abort(self) -> None:
        if not self._closed:
            try:
                self._handle.close()
            except OSError:
                pass
            self._closed = True
        if not self._committed:
            self._unlink_quietly()

    def _unlink_quietly(self) -> None:
        try:
            if not os.path.islink(self._tmp_path):
                self._tmp_path.unlink(missing_ok=True)
        except OSError:
            pass

    def __enter__(self) -> StagingWriter:
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        if exc_type is not None or not self._committed:
            self.abort()


@dataclass(frozen=True)
class StoredObject:
    object_relpath: str
    absolute_path: Path
    content_sha256: str
    file_size_bytes: int
    newly_created: bool


class VerifiedContentHandle:
    """Open O_NOFOLLOW descriptor verified against expected SHA-256 before streaming."""

    def __init__(self, fd: int, *, file_size_bytes: int, content_sha256: str) -> None:
        self._fd: int | None = fd
        self.file_size_bytes = file_size_bytes
        self.content_sha256 = content_sha256

    def iter_chunks(self, chunk_size: int = _CHUNK_SIZE) -> Iterator[bytes]:
        if self._fd is None:
            return
        fd = self._fd
        self._fd = None
        try:
            os.lseek(fd, 0, os.SEEK_SET)
            while True:
                chunk = os.read(fd, chunk_size)
                if not chunk:
                    break
                yield chunk
        finally:
            try:
                os.close(fd)
            except OSError:
                pass

    def close(self) -> None:
        if self._fd is not None:
            fd = self._fd
            self._fd = None
            try:
                os.close(fd)
            except OSError:
                pass


def validate_uuid_str(value: str, *, field_name: str = "id") -> str:
    if not isinstance(value, str) or not _UUID_RE.match(value):
        raise ValueError(f"{field_name} must be a canonical lowercase UUID")
    return value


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


def _open_regular_nofollow(path: Path, *, error_cls: type[Exception]) -> tuple[int, os.stat_result]:
    try:
        lst = os.lstat(path)
    except FileNotFoundError as exc:
        raise error_cls("managed file is missing") from exc
    except OSError as exc:
        raise error_cls("managed file is inaccessible") from exc
    if stat.S_ISLNK(lst.st_mode) or not stat.S_ISREG(lst.st_mode):
        raise error_cls("managed path must be a regular non-symlink file")

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        if exc.errno in (errno.ELOOP, errno.ENOENT):
            raise error_cls("managed file is missing or is a symlink") from exc
        raise error_cls("failed to open managed file") from exc

    fst = os.fstat(fd)
    if not stat.S_ISREG(fst.st_mode):
        os.close(fd)
        raise error_cls("managed path is not a regular file")
    return fd, fst


def sha256_file_stream(
    path: Path,
    *,
    chunk_size: int = _CHUNK_SIZE,
    error_cls: type[Exception] = StorageError,
) -> tuple[str, int]:
    """Compute (sha256_hex, size_bytes) incrementally without reading full file into RAM."""
    fd, _ = _open_regular_nofollow(path, error_cls=error_cls)
    digest = hashlib.sha256()
    total = 0
    try:
        while True:
            chunk = os.read(fd, chunk_size)
            if not chunk:
                break
            digest.update(chunk)
            total += len(chunk)
    except OSError as exc:
        raise error_cls("failed while reading managed file") from exc
    finally:
        os.close(fd)
    return digest.hexdigest(), total


class ImmutableImageStore:
    """Copy-only, path-contained, atomic image store under external data_root."""

    def __init__(
        self,
        *,
        data_root: Path,
        object_store_root: Path,
        temp_root: Path,
    ) -> None:
        self.data_root = data_root.resolve(strict=False)
        self.object_store_root = object_store_root.resolve(strict=False)
        self.temp_root = temp_root.resolve(strict=False)
        if not self.object_store_root.is_relative_to(self.data_root):
            raise StorageError("object_store_root must reside inside data_root")
        if not self.temp_root.is_relative_to(self.data_root):
            raise StorageError("temp_root must reside inside data_root")

    def _ensure_secure_dir(self, directory: Path, *, boundary: Path) -> Path:
        if os.path.islink(directory):
            raise StorageError("storage directory must not be a symlink")
        # Walk relative components below boundary when creating to reject symlink escapes.
        try:
            rel_parts = directory.relative_to(boundary).parts
        except ValueError as exc:
            raise StorageError("storage directory escaped approved boundary") from exc

        current = boundary
        if os.path.islink(current):
            raise StorageError("storage root must not be a symlink")
        current.mkdir(parents=True, exist_ok=True)
        os.chmod(current, 0o700)
        for part in rel_parts:
            current = current / part
            if os.path.islink(current):
                raise StorageError("storage path component must not be a symlink")
            current.mkdir(exist_ok=True)
            st = os.lstat(current)
            if not stat.S_ISDIR(st.st_mode):
                raise StorageError("storage path component is not a directory")
            os.chmod(current, 0o700)
        return current

    def _resolve_contained_relpath(self, object_relpath: str) -> Path:
        if (
            not isinstance(object_relpath, str)
            or not object_relpath
            or "\x00" in object_relpath
            or "\\" in object_relpath
            or object_relpath.startswith("/")
        ):
            raise AssetIntegrityError("invalid object storage key")
        rel = Path(object_relpath)
        if rel.is_absolute() or ".." in rel.parts:
            raise AssetIntegrityError("object storage key failed containment check")

        current = self.object_store_root
        if os.path.islink(current):
            raise AssetIntegrityError("object store root must not be a symlink")
        for part in rel.parts:
            if not part or part in {".", ".."}:
                raise AssetIntegrityError("object storage key contains unsafe component")
            current = current / part
            if os.path.islink(current):
                raise AssetIntegrityError("object storage path must not contain symlinks")

        resolved = current.resolve(strict=False)
        if not resolved.is_relative_to(self.object_store_root) or resolved == self.object_store_root:
            raise AssetIntegrityError("object storage path escaped object_store_root")
        return resolved

    def open_staging_writer(self, *, max_file_bytes: int) -> StagingWriter:
        """Open a mode-0600 incremental staging writer inside temp_root."""
        if max_file_bytes <= 0:
            raise StorageError("max_file_bytes must be positive")
        self._ensure_secure_dir(self.data_root, boundary=self.data_root)
        self._ensure_secure_dir(self.temp_root, boundary=self.data_root)
        fd, raw_tmp = tempfile.mkstemp(prefix=".ingest.", suffix=".tmp", dir=self.temp_root)
        try:
            return StagingWriter(Path(raw_tmp), fd, max_file_bytes=max_file_bytes)
        except BaseException:
            try:
                os.close(fd)
            except OSError:
                pass
            Path(raw_tmp).unlink(missing_ok=True)
            raise

    def stream_to_staging(
        self,
        chunks: Iterator[bytes],
        *,
        max_file_bytes: int,
    ) -> StagedFile:
        """Stream bytes into temp_root (mode 0600), enforcing byte limit incrementally."""
        with self.open_staging_writer(max_file_bytes=max_file_bytes) as writer:
            for chunk in chunks:
                writer.write(chunk)
            return writer.finish()

    def copy_source_to_staging(self, source_path: Path, *, max_file_bytes: int) -> StagedFile:
        """Stream an existing local regular file into staging without mutating the source."""
        fd, _ = _open_regular_nofollow(source_path, error_cls=InvalidImageError)

        def _iter_source() -> Iterator[bytes]:
            try:
                while True:
                    chunk = os.read(fd, _CHUNK_SIZE)
                    if not chunk:
                        break
                    yield chunk
            finally:
                os.close(fd)

        return self.stream_to_staging(_iter_source(), max_file_bytes=max_file_bytes)

    def discard_staging(self, staged: StagedFile | None) -> None:
        if staged is None:
            return
        try:
            if not os.path.islink(staged.path):
                staged.path.unlink(missing_ok=True)
        except OSError:
            pass

    def promote_immutable(
        self,
        staged: StagedFile,
        *,
        collection_id: str,
        asset_id: str,
        canonical_ext: str,
    ) -> StoredObject:
        """Verify staged file and promote atomically to immutable storage via os.replace."""
        try:
            validate_uuid_str(collection_id, field_name="collection_id")
            validate_uuid_str(asset_id, field_name="asset_id")
        except ValueError as exc:
            raise StorageError("invalid identifier for storage placement") from exc
        if not _SHA256_HEX_RE.match(staged.content_sha256):
            raise StorageError("invalid SHA-256 digest for staged file")
        if not _CANONICAL_EXT_RE.match(canonical_ext):
            raise StorageError("invalid canonical extension")

        # Verify staged file checksum & regular-file status before promotion.
        actual_sha, actual_size = sha256_file_stream(staged.path, error_cls=StorageError)
        if actual_sha != staged.content_sha256 or actual_size != staged.file_size_bytes:
            raise StorageError("staged file integrity check failed before promotion")

        self._ensure_secure_dir(self.data_root, boundary=self.data_root)
        self._ensure_secure_dir(self.object_store_root, boundary=self.data_root)

        prefix = staged.content_sha256[:2]
        object_relpath = f"{collection_id}/originals/{prefix}/{asset_id}{canonical_ext}"
        dest_dir = self._ensure_secure_dir(
            self.object_store_root / collection_id / "originals" / prefix,
            boundary=self.object_store_root,
        )
        dest_path = dest_dir / f"{asset_id}{canonical_ext}"

        if not dest_path.resolve(strict=False).is_relative_to(self.object_store_root):
            raise StorageError("destination escaped object_store_root")

        # Inspect any pre-existing destination instead of blindly overwriting.
        try:
            existing_st = os.lstat(dest_path)
        except FileNotFoundError:
            existing_st = None
        except OSError as exc:
            raise StorageError("failed to stat destination object path") from exc

        if existing_st is not None:
            if stat.S_ISLNK(existing_st.st_mode) or not stat.S_ISREG(existing_st.st_mode):
                raise StorageError("destination object path is not a regular file")
            existing_sha, existing_size = sha256_file_stream(dest_path, error_cls=StorageError)
            if existing_sha != staged.content_sha256 or existing_size != staged.file_size_bytes:
                raise StorageError("destination collision with mismatched content")
            # Preserve pre-existing identical object and remove temporary staging file.
            self.discard_staging(staged)
            return StoredObject(
                object_relpath=object_relpath,
                absolute_path=dest_path,
                content_sha256=actual_sha,
                file_size_bytes=actual_size,
                newly_created=False,
            )

        try:
            os.chmod(staged.path, 0o600)
            os.replace(staged.path, dest_path)
            _fsync_dir_best_effort(dest_dir)
        except OSError as exc:
            raise StorageError("failed to atomically promote image object") from exc

        return StoredObject(
            object_relpath=object_relpath,
            absolute_path=dest_path,
            content_sha256=actual_sha,
            file_size_bytes=actual_size,
            newly_created=True,
        )

    def cleanup_new_object(self, stored: StoredObject | None) -> None:
        """Delete a newly promoted object when its DB commit fails (never touch pre-existing)."""
        if stored is None or not stored.newly_created:
            return
        try:
            target = self._resolve_contained_relpath(stored.object_relpath)
            lst = os.lstat(target)
            if stat.S_ISREG(lst.st_mode) and not stat.S_ISLNK(lst.st_mode):
                target.unlink(missing_ok=True)
                _fsync_dir_best_effort(target.parent)
        except (AssetIntegrityError, OSError):
            pass

    def open_verified_content(
        self,
        object_relpath: str,
        *,
        expected_sha256: str,
        expected_size: int,
    ) -> VerifiedContentHandle:
        """Open and fully verify an immutable object's SHA-256 on one O_NOFOLLOW fd."""
        if not _SHA256_HEX_RE.match(expected_sha256) or expected_size <= 0:
            raise AssetIntegrityError("invalid expected asset integrity metadata")

        target = self._resolve_contained_relpath(object_relpath)
        fd, _ = _open_regular_nofollow(target, error_cls=AssetIntegrityError)
        digest = hashlib.sha256()
        total = 0
        try:
            while True:
                chunk = os.read(fd, _CHUNK_SIZE)
                if not chunk:
                    break
                digest.update(chunk)
                total += len(chunk)
        except OSError as exc:
            os.close(fd)
            raise AssetIntegrityError("failed to read stored asset content") from exc

        if total != expected_size or digest.hexdigest() != expected_sha256:
            os.close(fd)
            raise AssetIntegrityError("stored asset checksum verification failed")

        return VerifiedContentHandle(
            fd,
            file_size_bytes=total,
            content_sha256=expected_sha256,
        )
