"""Ingest the corpus into Azure AI Search. Idempotent by article hash."""
from __future__ import annotations

import argparse
import sys

import yaml
from azure.search.documents import SearchClient

from opsagent.config import ROOT, settings
from opsagent.foundry.client import credential, embed_texts
from opsagent.knowledge.chunking import Chunk, parse_article, parse_article_fixed
from opsagent.knowledge.index_schema import ensure_index, index_client

UPLOAD_BATCH = 50
SELECT_STATE = ["chunk_id", "article_id", "article_hash"]


def search_client(index_name: str | None = None) -> SearchClient:
    return SearchClient(
        endpoint=settings.search_endpoint,
        index_name=index_name or settings.index_name,
        credential=credential(),
    )


def load_manifest() -> list[dict]:
    path = ROOT / "knowledge" / "manifest.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))["articles"]


def as_datetime(value: str) -> str | None:
    """'2026-09-10' -> '2026-09-10T00:00:00Z'. The service rejects a bare date.

    Quotes are stripped as well as whitespace: a date that reached the document
    quoted ('"2026-09-10"') fails the same way a bare one does, and the error names
    neither the field's source nor the file it came from.
    """
    if not value:
        return None
    value = str(value).strip().strip("\"'")
    return f"{value}T00:00:00Z" if len(value) == 10 else value


def to_document(chunk: Chunk, vector: list[float]) -> dict:
    """One index document: the chunk, its provenance, and its vector."""
    return {
        "chunk_id": chunk.chunk_id,
        "article_id": chunk.article_id,
        "title": chunk.title,
        "heading_path": chunk.heading_path,
        "content": chunk.content,
        "url": chunk.url,
        "last_modified": as_datetime(chunk.last_modified),
        "content_hash": chunk.content_hash,
        "article_hash": chunk.article_hash,
        "classification": chunk.classification,
        "token_count": chunk.token_count,
        "content_vector": vector,
    }


def index_state(client: SearchClient) -> tuple[dict[str, str], dict[str, list[str]]]:
    """What the index already holds: article_id -> article_hash, and its chunk ids.

    One page holds 1,000 documents and this corpus is a few hundred chunks, so
    one page is the whole index. If your corpus grows past 1,000 chunks, page it
    with `for page in results.by_page():` rather than raising `top`.
    """
    hashes: dict[str, str] = {}
    chunk_ids: dict[str, list[str]] = {}
    results = client.search(search_text="*", select=SELECT_STATE, top=1000)
    for row in results:
        hashes[row["article_id"]] = row["article_hash"]
        chunk_ids.setdefault(row["article_id"], []).append(row["chunk_id"])
    return hashes, chunk_ids


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recreate", action="store_true", help="delete the index first (chunking experiments)")
    parser.add_argument("--strategy", choices=["section", "fixed"], default="section")
    parser.add_argument("--index", default=settings.index_name)
    args = parser.parse_args()

    if args.recreate:
        index_client().delete_index(settings.index_name)
        print(f"deleted index {settings.index_name}")

    ensure_index(name=args.index)
    client = search_client(args.index)
    hashes, chunk_ids = index_state(client)
    manifest = load_manifest()

    added = changed = unchanged = 0
    uploaded = deleted = embedded_tokens = 0

    for article in manifest:
        path = ROOT / article["path"]
        if not path.exists():
            print(f"MISSING: {article['id']} -> {article['path']} (run scripts/fetch_corpus.py)")
            return 1

        parse = parse_article if args.strategy == "section" else parse_article_fixed
        _, chunks = parse(path, article["area"])
        if not chunks:
            print(f"WARNING: {article['id']} produced no chunks; skipped")
            continue

        # The manifest says which files are in the corpus; the file says what it is.
        # If they disagree, the manifest is stale - stop rather than index a ghost.
        if chunks[0].article_id != article["id"]:
            print(f"ID MISMATCH: manifest says {article['id']}, file computes {chunks[0].article_id}")
            return 1

        article_id = chunks[0].article_id
        article_hash = chunks[0].article_hash

        if hashes.get(article_id) == article_hash:
            unchanged += 1
            continue

        is_new = article_id not in hashes
        vectors = embed_texts([chunk.embed_text for chunk in chunks])
        embedded_tokens += sum(chunk.token_count for chunk in chunks)
        documents = [to_document(chunk, vector) for chunk, vector in zip(chunks, vectors, strict=True)]

        for start in range(0, len(documents), UPLOAD_BATCH):
            batch = documents[start : start + UPLOAD_BATCH]
            results = client.upload_documents(documents=batch)
            failures = [r for r in results if not r.succeeded]
            if failures:
                for failure in failures:
                    print(f"UPLOAD FAILED {failure.key}: {failure.error_message}")
                return 1
            uploaded += len(batch)

        # Delete orphans only after the new chunks are searchable. An article that
        # shrank from 6 chunks to 4 must not leave -004 and -005 behind: they would
        # keep answering questions about text that no longer exists.
        stale = [cid for cid in chunk_ids.get(article_id, []) if cid not in {c.chunk_id for c in chunks}]
        if stale:
            client.delete_documents(documents=[{"chunk_id": cid} for cid in stale])
            deleted += len(stale)

        if is_new:
            added += 1
        else:
            changed += 1
        print(f"  {'+' if is_new else '~'} {article_id} ({len(chunks)} chunks)")

    print(
        f"\n{len(manifest)} articles: {added} new, {changed} changed, {unchanged} unchanged\n"
        f"chunks: {uploaded} uploaded, {deleted} deleted | tokens embedded: {embedded_tokens}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())