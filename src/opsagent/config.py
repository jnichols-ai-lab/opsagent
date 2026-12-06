"""One place that reads the environment. Nothing else calls os.environ."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# config.py lives at <repo>/src/opsagent/config.py
ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    """Immutable settings. Frozen so a stray assignment is an error, not a mystery."""

    search_endpoint: str
    index_name: str
    openai_endpoint: str
    openai_api_version: str
    embed_deployment: str
    embed_dimensions: int
    corpus_manifest: Path = ROOT / "knowledge" / "manifest.yaml"

    @classmethod
    def from_env(cls) -> "Settings":
        def require(name: str) -> str:
            value = os.getenv(name)
            if not value:
                raise RuntimeError(f"{name} is not set. Copy .env.example to .env and fill it in.")
            return value.rstrip("/")

        return cls(
            search_endpoint=require("AZURE_SEARCH_ENDPOINT"),
            index_name=os.getenv("AZURE_SEARCH_INDEX", "opsagent-kb-v1"),
            openai_endpoint=require("AZURE_OPENAI_ENDPOINT"),
            openai_api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-21"),
            embed_deployment=os.getenv("AZURE_EMBED_DEPLOYMENT", "embed"),
            embed_dimensions=int(os.getenv("EMBED_DIMENSIONS", "1536")),
        )


settings = Settings.from_env()