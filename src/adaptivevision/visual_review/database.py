"""Standard-library SQLite persistence, PRAGMA hardening, and atomic migrations."""

from __future__ import annotations

import os
import re
import sqlite3
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from adaptivevision.visual_review.config import VisualReviewAppConfig
from adaptivevision.visual_review.errors import DatabaseError

DB_SCHEMA_VERSION = "visual_review_db_v1"
_MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"
_MIGRATION_FILE_RE = re.compile(r"^(\d{4})_[a-z0-9_]+\.sql$")
_BUSY_TIMEOUT_MS = 5000


def ensure_secure_directory(path: Path, *, allowed_root: Path) -> Path:
    """Create a directory inside allowed_root with mode 0700 and reject symlinks."""
    resolved_root = allowed_root.resolve(strict=False)
    if os.path.islink(path):
        raise DatabaseError("database directory must not be a symlink")
    path.mkdir(parents=True, exist_ok=True)
    if os.path.islink(path):
        raise DatabaseError("database directory must not be a symlink")
    resolved = path.resolve(strict=True)
    if not resolved.is_relative_to(resolved_root):
        raise DatabaseError("database directory escaped allowed data_root")
    st = os.lstat(resolved)
    if not stat.S_ISDIR(st.st_mode):
        raise DatabaseError("database directory path is not a directory")
    os.chmod(resolved, 0o700)
    return resolved


def _restrict_db_file_modes(db_path: Path) -> None:
    for suffix in ("", "-wal", "-shm"):
        candidate = Path(f"{db_path}{suffix}")
        try:
            st = os.lstat(candidate)
        except FileNotFoundError:
            continue
        except OSError:
            continue
        if stat.S_ISREG(st.st_mode) and not stat.S_ISLNK(st.st_mode):
            try:
                os.chmod(candidate, 0o600)
            except OSError:
                pass


def open_connection(config: VisualReviewAppConfig) -> sqlite3.Connection:
    """Open a hardened SQLite connection with explicit transaction control."""
    data_root = config.data_root_path
    if os.path.islink(config.data_root):
        raise DatabaseError("data_root must not be a symlink")
    data_root.mkdir(parents=True, exist_ok=True)
    os.chmod(data_root, 0o700)

    db_path = config.database_file_path
    if os.path.islink(config.database_path):
        raise DatabaseError("database path must not be a symlink")
    ensure_secure_directory(db_path.parent, allowed_root=data_root)
    if db_path.exists():
        st = os.lstat(db_path)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
            raise DatabaseError("database path must be a regular file")

    try:
        conn = sqlite3.connect(
            str(db_path),
            timeout=_BUSY_TIMEOUT_MS / 1000.0,
            isolation_level=None,
            check_same_thread=False,
        )
    except sqlite3.Error as exc:
        raise DatabaseError("failed to open application database") from exc

    conn.row_factory = sqlite3.Row
    try:
        conn.execute(f"PRAGMA busy_timeout = {_BUSY_TIMEOUT_MS}")
        conn.execute("PRAGMA foreign_keys = ON")
        fk_enabled = conn.execute("PRAGMA foreign_keys").fetchone()
        if fk_enabled is None or int(fk_enabled[0]) != 1:
            raise DatabaseError("failed to enable SQLite foreign-key enforcement")
        journal_mode = conn.execute("PRAGMA journal_mode = WAL").fetchone()
        if journal_mode is None or str(journal_mode[0]).lower() != "wal":
            raise DatabaseError("failed to enable SQLite WAL journal mode")
        conn.execute("PRAGMA synchronous = FULL")
    except DatabaseError:
        conn.close()
        raise
    except sqlite3.Error as exc:
        conn.close()
        raise DatabaseError("failed to configure SQLite PRAGMAs") from exc

    _restrict_db_file_modes(db_path)
    return conn


@contextmanager
def write_transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Execute a short serialized SQLite write transaction using BEGIN IMMEDIATE."""
    try:
        conn.execute("BEGIN IMMEDIATE")
    except sqlite3.Error as exc:
        raise DatabaseError("failed to begin write transaction") from exc
    try:
        yield conn
    except BaseException:
        if conn.in_transaction:
            try:
                conn.execute("ROLLBACK")
            except sqlite3.Error:
                pass
        raise
    else:
        try:
            conn.execute("COMMIT")
        except sqlite3.Error as exc:
            if conn.in_transaction:
                try:
                    conn.execute("ROLLBACK")
                except sqlite3.Error:
                    pass
            raise DatabaseError("failed to commit write transaction") from exc


def _split_sql_statements(sql_text: str) -> list[str]:
    """Split SQL text honoring BEGIN...END trigger blocks via sqlite3.complete_statement."""
    statements: list[str] = []
    buffer: list[str] = []
    for line in sql_text.splitlines(keepends=True):
        stripped = line.strip()
        if not buffer and (not stripped or stripped.startswith("--")):
            continue
        buffer.append(line)
        candidate = "".join(buffer)
        if sqlite3.complete_statement(candidate):
            cleaned = candidate.strip()
            if cleaned:
                statements.append(cleaned)
            buffer = []
    leftover = "".join(buffer).strip()
    if leftover:
        raise DatabaseError("incomplete SQL statement in migration file")
    return statements


def discover_migrations(migrations_dir: Path | None = None) -> list[tuple[int, Path]]:
    """Return sorted (version, path) migration pairs."""
    directory = migrations_dir or _MIGRATIONS_DIR
    if not directory.is_dir():
        raise DatabaseError("database migrations directory is missing")
    found: dict[int, Path] = {}
    for entry in sorted(directory.iterdir()):
        match = _MIGRATION_FILE_RE.match(entry.name)
        if not match or not entry.is_file():
            continue
        version = int(match.group(1))
        if version <= 0 or version in found:
            raise DatabaseError("invalid or duplicate migration version")
        found[version] = entry
    if not found:
        raise DatabaseError("no database migration files found")
    return sorted(found.items(), key=lambda pair: pair[0])


def run_migrations(
    conn: sqlite3.Connection,
    *,
    migrations_dir: Path | None = None,
) -> int:
    """Apply pending forward-only SQL migrations atomically using PRAGMA user_version."""
    migrations = discover_migrations(migrations_dir)
    latest_version = migrations[-1][0]
    row = conn.execute("PRAGMA user_version").fetchone()
    current_version = int(row[0]) if row is not None else 0

    if current_version > latest_version:
        raise DatabaseError("database schema version is newer than supported")

    for version, path in migrations:
        if version <= current_version:
            continue
        sql_text = path.read_text(encoding="utf-8")
        statements = _split_sql_statements(sql_text)
        try:
            with write_transaction(conn):
                for statement in statements:
                    conn.execute(statement)
                # PRAGMA user_version is transactional in SQLite and cannot use bound params.
                conn.execute(f"PRAGMA user_version = {int(version)}")
        except DatabaseError:
            raise
        except sqlite3.Error as exc:
            raise DatabaseError(f"database migration {version} failed") from exc
        current_version = version

    return current_version


def initialize_database(config: VisualReviewAppConfig) -> int:
    """Open the configured database, apply migrations, restrict modes, and close."""
    conn = open_connection(config)
    try:
        version = run_migrations(conn)
        _restrict_db_file_modes(config.database_file_path)
        return version
    finally:
        conn.close()
