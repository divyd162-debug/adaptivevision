#!/usr/bin/env bash
# Deterministic local pre-release verification for AdaptiveVision Visual Retrieval & Review.
#
# Default mode runs all CI-compatible checks (zero model-weight usage):
#   1. S1 dependency check + regression suite (.venv)
#   2. V2-V7 model-independent backend check + suite (.runtime/visual-review-venv)
#   3. Frontend typecheck, Vitest/RTL, and production Vite build
#   4. Playwright model-free E2E smoke test (real FastAPI + SQLite + built SPA)
#   5. Repository hygiene, relative Markdown links, git diff --check, and SHA256SUMS.txt
#
# Pass --with-model-e2e to additionally run local offline DINOv2-small integration checks:
#   - tests/visual_review/test_dinov2_worker.py
#   - npm run test:e2e (full model-backed Playwright workflow)
#
# Never modifies dependencies, system settings, DATA_ROOT, or user files.
set -euo pipefail

WITH_MODEL_E2E=0
for arg in "$@"; do
  case "$arg" in
    --with-model-e2e)
      WITH_MODEL_E2E=1
      ;;
    -h|--help)
      sed -n '2,15p' "$0"
      exit 0
      ;;
    *)
      echo "Unknown option: $arg (supported: --with-model-e2e, --help)" >&2
      exit 2
      ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "$REPO_ROOT"

S1_PY="${REPO_ROOT}/.venv/bin/python"
APP_PY="${REPO_ROOT}/.runtime/visual-review-venv/bin/python"
WEB_DIR="${REPO_ROOT}/apps/visual_review_web"

TMP_WORK="$(mktemp -d "${TMPDIR:-/tmp}/av_verify_XXXXXX")"
cleanup() {
  rm -rf "$TMP_WORK"
}
trap cleanup EXIT

declare -a SUMMARY=()

record_stage() {
  local label="$1"
  local status="$2"
  SUMMARY+=("$(printf '%-48s %s' "$label" "$status")")
}

print_summary() {
  echo ""
  echo "=== Verification Summary ==="
  local line
  for line in "${SUMMARY[@]}"; do
    echo "  $line"
  done
}

on_error() {
  local rc=$?
  echo "" >&2
  echo "VERIFICATION FAILED (exit code $rc)" >&2
  print_summary >&2
  exit "$rc"
}
trap on_error ERR

require_file() {
  local path="$1"
  local label="$2"
  if [[ ! -x "$path" ]]; then
    echo "Missing required executable: $label" >&2
    record_stage "$label" "[FAIL - missing]"
    exit 1
  fi
}

require_file "$S1_PY" "S1 venv python"
require_file "$APP_PY" "App venv python"

echo "=== [1/5] S1 dependency check & regression suite ==="
PYTHONDONTWRITEBYTECODE=1 "$S1_PY" -m pip check
PYTHONDONTWRITEBYTECODE=1 "$S1_PY" -m pytest -p no:cacheprovider -q \
  tests/test_config.py tests/test_atomic_cache.py
record_stage "1. S1 pip check & pytest" "[PASS]"

echo "=== [2/5] V2-V7 model-independent backend check & suite ==="
PYTHONDONTWRITEBYTECODE=1 "$APP_PY" -m pip check
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 "$APP_PY" -m pytest -p no:cacheprovider -q \
  tests/visual_review --ignore=tests/visual_review/test_dinov2_worker.py
record_stage "2. V2-V7 backend (model-independent)" "[PASS]"

echo "=== [3/5] Frontend typecheck, Vitest/RTL & production build ==="
(
  cd "$WEB_DIR"
  npm run typecheck
  npm test
  npm run build
)
record_stage "3. Frontend typecheck/test/build" "[PASS]"

echo "=== [4/5] Playwright model-free E2E smoke test ==="
(
  cd "$WEB_DIR"
  AV_E2E_PYTHON="$APP_PY" AV_E2E_NO_MODEL=1 npm run test:e2e:ci
)
record_stage "4. Playwright E2E (model-free CI smoke)" "[PASS]"

if [[ "$WITH_MODEL_E2E" -eq 1 ]]; then
  echo "=== [4b] Local offline DINOv2 worker test & full model-backed E2E ==="
  PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 "$APP_PY" -m pytest -p no:cacheprovider -q \
    tests/visual_review/test_dinov2_worker.py
  record_stage "4b-i. Local DINOv2 worker smoke test" "[PASS]"
  (
    cd "$WEB_DIR"
    npm run test:e2e
  )
  record_stage "4b-ii. Playwright E2E (full model-backed)" "[PASS]"
else
  record_stage "4b-i. Local DINOv2 worker smoke test" "[NOT RUN - pass --with-model-e2e]"
  record_stage "4b-ii. Playwright E2E (full model-backed)" "[NOT RUN - pass --with-model-e2e]"
fi

echo "=== [5/5] Repository hygiene, git diff --check & SHA256SUMS.txt ==="
git diff --check
python3 scripts/check_repo_hygiene.py --verify-checksums
record_stage "5. Hygiene, links, diff & SHA256SUMS" "[PASS]"

print_summary
