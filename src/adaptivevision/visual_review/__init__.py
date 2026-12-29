"""AdaptiveVision Visual Retrieval & Review backend (V2 foundation).

Isolated from the paused PatchCore research track (S0-S14). Provides strict
application configuration, SQLite persistence with forward-only migrations,
safe image validation, immutable copy-only original-image storage, and the
loopback-only FastAPI ingestion API.
"""

__all__ = ["__version__"]
__version__ = "0.2.0"
