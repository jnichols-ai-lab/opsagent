"""Foundry / Azure OpenAI access. Keyless: Entra ID, refreshed automatically."""
from __future__ import annotations

import time
from functools import lru_cache

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import AzureOpenAI

from opsagent.config import settings

# Azure OpenAI accepts tokens scoped to Cognitive Services, not to the project.
_SCOPE = "https://cognitiveservices.azure.com/.default"


@lru_cache(maxsize=1)
def credential() -> DefaultAzureCredential:
    """One credential object for the process.

    DefaultAzureCredential tries, in order: environment variables, workload
    identity, managed identity, then the Azure CLI login. That last one is what
    makes this work on a laptop after `az login`.
    """
    return DefaultAzureCredential()


@lru_cache(maxsize=1)
def openai_client() -> AzureOpenAI:
    """An OpenAI-compatible client pointed at the Foundry account."""
    token_provider = get_bearer_token_provider(credential(), _SCOPE)
    return AzureOpenAI(
        azure_endpoint=settings.openai_endpoint,
        api_version=settings.openai_api_version,
        azure_ad_token_provider=token_provider,
    )


def embed_texts(texts: list[str], *, batch_size: int = 16, retries: int = 5) -> list[list[float]]:
    """Embed a list of strings, preserving order.

    Batched because one request per chunk is slow and one request for the whole
    corpus is a single point of failure. Retried with exponential backoff because
    the embedding deployment has a tokens-per-minute quota and a 429 is a normal
    operating condition, not a bug.
    """
    client = openai_client()
    vectors: list[list[float]] = []

    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        for attempt in range(retries):
            try:
                response = client.embeddings.create(
                    model=settings.embed_deployment,
                    input=batch,
                    dimensions=settings.embed_dimensions,
                )
                break
            except Exception:
                if attempt == retries - 1:
                    raise
                time.sleep(2**attempt)  # 1s, 2s, 4s, 8s
        # The API returns items with an `index`; sort so order is guaranteed
        # even if the response is not in request order.
        ordered = sorted(response.data, key=lambda item: item.index)
        vectors.extend(item.embedding for item in ordered)

    if len(vectors) != len(texts):
        raise RuntimeError(f"expected {len(texts)} vectors, got {len(vectors)}")
    return vectors