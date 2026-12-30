"""Hybrid retrieval with resolvable citations.

    # the two demo queries
    uv run python -m opsagent.knowledge.retrieve --query "SN-4471-B firmware rollback" --k 5
    uv run python -m opsagent.knowledge.retrieve \
        --query "the printer keeps jamming after we changed the paper supplier" --json

The citation contract in this file is reused verbatim by the `search_kb` tool in
Week 3. Change it here and you change the tool's response shape.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Literal

from azure.search.documents.models import VectorizedQuery
from pydantic import BaseModel

from opsagent.config import settings
from opsagent.foundry.client import embed_texts
from opsagent.knowledge.index_schema import SEMANTIC_CONFIG
from opsagent.knowledge.ingest import search_client

Mode = Literal["text", "vector", "hybrid"]
SELECT = [
    "chunk_id", "article_id", "title", "heading_path", "content", "content_hash",
    "url", "last_modified", "classification",
]
CANDIDATES = 50  # how many each leg hands to the ranker; the ranker's ceiling


class Citation(BaseModel):
    """The response contract. Every field is either the answer or the proof."""

    chunk_id: str
    article_id: str
    title: str
    heading_path: str
    content: str
    content_hash: str  # sha256 of the text that was embedded; the version of the chunk
    url: str
    last_modified: str
    score: float
    reranker_score: float | None = None


class RetrievalResponse(BaseModel):
    query: str
    mode: Mode
    semantic: bool
    # The date and time of this query, UTC. It is on the response, not on each
    # Citation: every hit from one query has the same retrieval date.
    retrieved_at: str
    latency_ms: int
    results: list[Citation]


def retrieve(query: str, k: int = 8, *, mode: Mode = "hybrid", semantic: bool = True) -> RetrievalResponse:
    started = time.perf_counter()
    retrieved_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    client = search_client()

    vector_queries = None
    if mode in ("vector", "hybrid"):
        # The query is embedded with the same model as the corpus. Embedding the
        # query with a different model is the single most common reason a hybrid
        # index "returns nonsense" while each half tests fine.
        query_vector = embed_texts([query])[0]
        vector_queries = [
            VectorizedQuery(vector=query_vector, k_nearest_neighbors=CANDIDATES, fields="content_vector")
        ]

    arguments: dict = {
        "search_text": query if mode in ("text", "hybrid") else None,
        "vector_queries": vector_queries,
        "top": k,
        "select": SELECT,
    }
    if semantic:
        arguments["query_type"] = "semantic"
        arguments["semantic_configuration_name"] = SEMANTIC_CONFIG
        if mode == "vector":
            # queryType=semantic alone cannot rank a vector-only query: there is no
            # text query for the ranker to score results against, so it silently
            # returns no @search.rerankerScore. `semanticQuery` is the plain-text
            # query given to the ranker on top of a vector-only retrieval, and is
            # the documented way to semantically rank vector results.
            arguments["semantic_query"] = query

    hits = list(client.search(**arguments))
    latency_ms = int((time.perf_counter() - started) * 1000)

    results = [
        Citation(
            chunk_id=hit["chunk_id"],
            article_id=hit["article_id"],
            title=hit["title"],
            heading_path=hit["heading_path"],
            content=hit["content"],
            content_hash=hit["content_hash"],
            url=hit["url"],
            last_modified=hit["last_modified"],
            score=hit.get("@search.score", 0.0),
            # The wire name is camelCase (`@search.rerankerScore`) — the misspelled
            # snake_case key silently returns None even when the ranker ran.
            reranker_score=hit.get("@search.rerankerScore"),
        )
        for hit in hits
    ]
    return RetrievalResponse(
        query=query, mode=mode, semantic=semantic, retrieved_at=retrieved_at,
        latency_ms=latency_ms, results=results,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", required=True)
    parser.add_argument("--k", type=int, default=8)
    parser.add_argument("--mode", choices=["text", "vector", "hybrid"], default="hybrid")
    parser.add_argument("--no-semantic", action="store_true", help="skip the semantic reranker")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args()

    response = retrieve(args.query, args.k, mode=args.mode, semantic=not args.no_semantic)

    if args.json:
        print(response.model_dump_json(indent=2))
        return 0

    print(f"{len(response.results)} results in {response.latency_ms} ms "
          f"(mode={response.mode}, semantic={response.semantic})")
    print(f"retrieved_at {response.retrieved_at}\n")
    for rank, hit in enumerate(response.results, 1):
        rerank = f"{hit.reranker_score:.2f}" if hit.reranker_score is not None else "  - "
        print(f"{rank}. [{hit.score:.4f} | rerank {rerank}] {hit.article_id}")
        print(f"   {hit.heading_path}")
        print(f"   {hit.url}  (modified {hit.last_modified[:10]}, hash {hit.content_hash[:12]})")
        print(f"   {hit.content[:160].replace(chr(10), ' ')}...\n")
    if response.semantic and all(h.reranker_score is None for h in response.results):
        print("NOTE: query_type=semantic was requested but no reranker scores came back.")
        print("      Check `semanticSearch` on the search service (needs 'free' or 'standard'),")
        print("      and that the request carried text: with --mode vector the ranker needs")
        print("      `semantic_query`, not just query_type=semantic.")
    return 0


if __name__ == "__main__":
    sys.exit(main())