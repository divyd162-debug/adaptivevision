"""Strict typed configuration validation for AdaptiveVision."""

from adaptivevision.config.schema import (
    ConfigValidationError,
    RuntimeConfig,
    load_runtime_config,
)

__all__ = ["ConfigValidationError", "RuntimeConfig", "load_runtime_config"]
