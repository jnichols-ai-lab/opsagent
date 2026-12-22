"""The index definition. Fields exist because a citation or a filter needs them."""
from __future__ import annotations

from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration,
    HnswParameters,
    SearchField,
    SearchFieldDataType as D,
    SearchIndex,
    SearchableField,
    SemanticConfiguration,
    SemanticField,
    SemanticPrioritizedFields,
    SemanticSearch,
    SimpleField,
    VectorSearch,
    VectorSearchProfile,
)

from opsagent.config import settings
from opsagent.foundry.client import credential

VECTOR_PROFILE = "kb-hnsw"
HNSW_ALGORITHM = "kb-hnsw-algo"
SEMANTIC_CONFIG = "kb-semantic"


def index_client() -> SearchIndexClient:
    return SearchIndexClient(endpoint=settings.search_endpoint, credential=credential())


def build_index(name: str, dimensions: int) -> SearchIndex:
    fields = [
        # The key. Every document has one; re-uploading the same id replaces it.
        SimpleField(name="chunk_id", type=D.String, key=True, filterable=True),

        # Provenance: the four fields that make a citation resolvable.
        SimpleField(name="article_id", type=D.String, filterable=True, facetable=True),
        SearchableField(name="title", type=D.String),
        SearchableField(name="heading_path", type=D.String),
        SimpleField(name="url", type=D.String),
        SimpleField(name="last_modified", type=D.DateTimeOffset, filterable=True, sortable=True),

        # The content itself.
        SearchableField(name="content", type=D.String),

        # Hashes: idempotency, and the audit ledger's unit in Week 4.
        SimpleField(name="content_hash", type=D.String, filterable=True),
        SimpleField(name="article_hash", type=D.String, filterable=True),

        # Governance: the field that makes permission trimming possible later.
        SimpleField(name="classification", type=D.String, filterable=True, facetable=True),

        SimpleField(name="token_count", type=D.Int32, filterable=True, sortable=True),

        # The vector. Dimensions and profile name must match the deployment.
        SearchField(
            name="content_vector",
            type=D.Collection(D.Single),
            searchable=True,
            vector_search_dimensions=dimensions,
            vector_search_profile_name=VECTOR_PROFILE,
        ),
    ]

    vector_search = VectorSearch(
        algorithms=[
            HnswAlgorithmConfiguration(
                name=HNSW_ALGORITHM,
                # m=4 and efConstruction=400 are Microsoft's own defaults for
                # small indexes: they use less memory than the defaults you would
                # guess, which matters on a 50 MB free tier.
                parameters=HnswParameters(m=4, ef_construction=400, ef_search=500, metric="cosine"),
            )
        ],
        profiles=[VectorSearchProfile(name=VECTOR_PROFILE, algorithm_configuration_name=HNSW_ALGORITHM)],
    )

    semantic_search = SemanticSearch(
        default_configuration_name=SEMANTIC_CONFIG,
        configurations=[
            SemanticConfiguration(
                name=SEMANTIC_CONFIG,
                prioritized_fields=SemanticPrioritizedFields(
                    title_field=SemanticField(field_name="title"),
                    content_fields=[SemanticField(field_name="content")],
                    keywords_fields=[SemanticField(field_name="heading_path")],
                ),
            )
        ],
    )

    return SearchIndex(
        name=name, fields=fields, vector_search=vector_search, semantic_search=semantic_search
    )


def ensure_index(name: str | None = None, dimensions: int | None = None) -> SearchIndex:
    client = index_client()
    index = build_index(name or settings.index_name, dimensions or settings.embed_dimensions)
    return client.create_or_update_index(index)


if __name__ == "__main__":
    created = ensure_index()
    print(f"index {created.name} ready with {len(created.fields)} fields")