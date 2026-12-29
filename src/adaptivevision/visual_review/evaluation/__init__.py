"""Deterministic synthetic evaluation fixtures and retrieval benchmark (V5)."""

from adaptivevision.visual_review.evaluation.benchmark import (
    BENCHMARK_PROTOCOL_VERSION,
    DEFAULT_BENCHMARK_SEED,
    run_synthetic_benchmark,
)
from adaptivevision.visual_review.evaluation.synthetic_fixtures import (
    FIXTURE_PROTOCOL_VERSION,
    LABEL_SEMANTICS_NOTICE,
    SyntheticFixtureItem,
    generate_synthetic_fixture_set,
)

__all__ = [
    "BENCHMARK_PROTOCOL_VERSION",
    "DEFAULT_BENCHMARK_SEED",
    "FIXTURE_PROTOCOL_VERSION",
    "LABEL_SEMANTICS_NOTICE",
    "SyntheticFixtureItem",
    "generate_synthetic_fixture_set",
    "run_synthetic_benchmark",
]
