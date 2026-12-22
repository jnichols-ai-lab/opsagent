"""What is in the index: counts, storage headroom, freshness."""
from __future__ import annotations

from collections import Counter

from opsagent.config import settings
from opsagent.knowledge.ingest import search_client
from opsagent.knowledge.index_schema import index_client

MB = 1024 * 1024


def main() -> int:
    client = search_client()
    index_stats = index_client().get_index_statistics(settings.index_name)
    service = index_client().get_service_statistics()

    # One pass. client.search() returns an ItemPaged, which is a single-use
    # iterator: a second loop over the same object reads nothing. So article ids
    # and the per-area chunk count are collected together in one loop.
    articles: set[str] = set()
    by_area: Counter = Counter()
    for row in client.search(search_text="*", select=["article_id", "classification"], top=1000):
        articles.add(row["article_id"])
        by_area[row["classification"]] += 1

    storage = index_stats.storage_size or 0
    quota = service.counters.storage_size_counter.quota or 0

    print(f"index            {settings.index_name}")
    print(f"chunks           {index_stats.document_count}")
    print(f"articles         {len(articles)}")
    print(f"chunks by area   {dict(sorted(by_area.items()))}")
    print(f"storage          {storage / MB:.2f} MB of {quota / MB:.0f} MB "
          f"({100 * storage / quota if quota else 0:.1f}% used)")
    print(f"vector storage   {(index_stats.vector_index_size or 0) / MB:.2f} MB")

    # Rows are chunks, and every chunk of an article carries the same date, so
    # plain top=3 prints one article three times. Keep the first chunk per
    # distinct article.
    stale = client.search(
        search_text="*",
        select=["article_id", "last_modified"],
        order_by=["last_modified asc"],
        top=1000,
    )
    print("\noldest articles (the audit question nobody asks):")
    seen: set[str] = set()
    for row in stale:
        if row["article_id"] in seen:
            continue
        seen.add(row["article_id"])
        print(f"  {row['last_modified'][:10]}  {row['article_id']}")
        if len(seen) == 3:
            break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
