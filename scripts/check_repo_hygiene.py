#!/usr/bin/env python3
"""Cross-platform repository hygiene and optional SHA256SUMS.txt verifier (stdlib only)."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

FORBIDDEN_EXTENSIONS = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".gif",
        ".tif",
        ".tiff",
        ".bmp",
        ".npy",
        ".npz",
        ".pt",
        ".pth",
        ".safetensors",
        ".bin",
        ".h5",
        ".hdf5",
        ".pkl",
        ".joblib",
        ".sqlite",
        ".sqlite3",
        ".db",
        ".wal",
        ".shm",
        ".zip",
        ".tar",
        ".gz",
        ".tgz",
        ".pdf",
        ".jsonl",
    }
)

# Narrow, immutable historical records preserved unmodified by governance policy.
HISTORICAL_HOME_PATH_ALLOWLIST = frozenset(
    {
        "docs/prompts/01_INITIAL_GITHUB_PUBLICATION_PROMPT.md",
    }
)
HISTORICAL_TRAILING_WS_ALLOWLIST = frozenset(
    {
        "docs/01_PROJECT_CHARTER.md",
    }
)

HOME_PATH_RE = re.compile(r"(/Users/|/home/|~/|divyadesai)")
SECRET_RE = re.compile(
    r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|"
    r"sk-[A-Za-z0-9]{20,}|BEGIN (RSA|OPENSSH|EC|PRIVATE) KEY)"
)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def _list_repo_files(repo_root: Path) -> list[str]:
    out = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=str(repo_root),
        text=True,
    )
    return sorted(f for f in out.splitlines() if f and f != "SHA256SUMS.txt")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_checksums(repo_root: Path, expected_files: list[str]) -> list[str]:
    issues: list[str] = []
    manifest = repo_root / "SHA256SUMS.txt"
    if not manifest.is_file():
        return ["MISSING_MANIFEST: SHA256SUMS.txt"]

    seen: set[str] = set()
    for lineno, line in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
        if not line:
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2 or len(parts[0]) != 64:
            issues.append(f"BAD_CHECKSUM_LINE: SHA256SUMS.txt:{lineno}")
            continue
        expected_hash, rel = parts
        seen.add(rel)
        target = repo_root / rel
        if not target.is_file():
            issues.append(f"MISSING_CHECKSUM_TARGET: {rel}")
            continue
        actual_hash = _sha256_file(target)
        if actual_hash != expected_hash:
            issues.append(f"CHECKSUM_MISMATCH: {rel}")

    expected_set = set(expected_files)
    missing_from_manifest = sorted(expected_set - seen)
    extra_in_manifest = sorted(seen - expected_set)
    for rel in missing_from_manifest:
        issues.append(f"UNTRACKED_IN_MANIFEST: {rel}")
    for rel in extra_in_manifest:
        issues.append(f"EXTRA_IN_MANIFEST: {rel}")
    return issues


def check_repo(repo_root: Path, *, check_checksums: bool) -> list[str]:
    issues: list[str] = []
    files = _list_repo_files(repo_root)

    for rel in files:
        p = repo_root / rel
        if p.suffix.lower() in FORBIDDEN_EXTENSIONS:
            issues.append(f"FORBIDDEN_EXTENSION: {rel}")
            continue
        raw = p.read_bytes()
        if b"\r\n" in raw:
            issues.append(f"CRLF: {rel}")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            issues.append(f"NON_UTF8: {rel}")
            continue

        # Avoid self-flagging this checker's own regex literal line.
        is_self = rel == "scripts/check_repo_hygiene.py"
        for idx, line in enumerate(text.splitlines(), 1):
            if rel not in HISTORICAL_TRAILING_WS_ALLOWLIST and line != line.rstrip(" \t"):
                issues.append(f"TRAILING_WS: {rel}:{idx}")
            if not is_self and rel not in HISTORICAL_HOME_PATH_ALLOWLIST and HOME_PATH_RE.search(line):
                issues.append(f"HOME_PATH: {rel}:{idx}")
            if not is_self and SECRET_RE.search(line):
                issues.append(f"SECRET: {rel}:{idx}")
            for match in EMAIL_RE.findall(line):
                if match != "user@127.0.0.1" and not match.endswith(".example"):
                    issues.append(f"EMAIL: {rel}:{idx}: {match}")

        if rel.endswith(".md"):
            for target in LINK_RE.findall(text):
                cleaned = target.strip().split("#", 1)[0]
                if not cleaned or cleaned.startswith(("http://", "https://", "mailto:", "file://")):
                    continue
                resolved = (p.parent / cleaned).resolve()
                if not resolved.exists():
                    issues.append(f"BROKEN_LINK: {rel} -> {target}")

    lock_path = repo_root / "apps" / "visual_review_web" / "package-lock.json"
    if lock_path.is_file():
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        for pkg_name, meta in lock.get("packages", {}).items():
            resolved_url = meta.get("resolved")
            if resolved_url and not resolved_url.startswith("https://registry.npmjs.org/"):
                issues.append(f"BAD_NPM_REGISTRY: {pkg_name} -> {resolved_url}")
            if meta.get("link"):
                issues.append(f"NPM_LINK_ENTRY: {pkg_name}")

    if check_checksums:
        issues.extend(verify_checksums(repo_root, files))

    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verify-checksums",
        action="store_true",
        help="Verify root SHA256SUMS.txt matches all non-ignored tracked/new files.",
    )
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    issues = check_repo(repo_root, check_checksums=args.verify_checksums)
    files_count = len(_list_repo_files(repo_root))
    if issues:
        for item in issues:
            print(f"FAIL: {item}", file=sys.stderr)
        print(f"HYGIENE_FAILED count={len(issues)} files={files_count}", file=sys.stderr)
        return 1
    mode = "hygiene+checksums" if args.verify_checksums else "hygiene"
    print(f"HYGIENE_OK mode={mode} files={files_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
