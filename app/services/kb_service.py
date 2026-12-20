from typing import Any, Optional
from uuid import UUID

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.knowledge import KBChunk, KBDocument
from app.core.config import settings

query_embeddings = GoogleGenerativeAIEmbeddings(
    model=settings.EMBEDDING_MODEL,
    task_type="RETRIEVAL_QUERY",
)


async def search_kb(
    db: AsyncSession,
    query: str,
    source_type: Optional[str] = None,
    category: Optional[str] = None,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    print("query ::", query)
    """Hybrid (pgvector cosine similarity + PostgreSQL full-text) search over published KB chunks."""
    query_vec = await query_embeddings.aembed_query(
        query,
        output_dimensionality=settings.EMBEDDING_DIMENSIONS,
    )

    vector_distance = KBChunk.embedding.cosine_distance(query_vec)
    vector_score = 1.0 - vector_distance
    ts_query = func.plainto_tsquery("english", query)

    keyword_score = func.coalesce(func.ts_rank_cd(KBChunk.search_vector, ts_query), 0.0)
    hybrid_score = (0.7 * vector_score) + (0.3 * keyword_score)

    stmt = (
        select(
            KBChunk.id.label("chunk_id"),
            KBChunk.document_id,
            KBChunk.chunk_index,
            KBChunk.content,
            KBDocument.title,
            KBDocument.slug,
            KBDocument.source_type,
            KBDocument.category,
            KBDocument.url,
            vector_score.label("vector_score"),
            keyword_score.label("keyword_score"),
            hybrid_score.label("score"),
        )
        .join(KBDocument, KBChunk.document_id == KBDocument.id)
        .where(
            KBDocument.status == "published",
            KBChunk.embedding.is_not(None),
        )
    )

    if source_type:
        stmt = stmt.where(KBDocument.source_type == source_type)
    if category:
        stmt = stmt.where(KBDocument.category == category)

    stmt = stmt.order_by(desc(hybrid_score)).limit(top_k)
    rows = (await db.execute(stmt)).mappings().all()
    for row in rows:
        print(
            f"title={row['title']} | score={float(row['score']):.4f} "
            f"| vector={float(row['vector_score']):.4f} | keyword={float(row['keyword_score']):.4f}"
        )
    return [
        {
            "chunk_id": str(row["chunk_id"]),
            "document_id": str(row["document_id"]),
            "chunk_index": row["chunk_index"],
            "title": row["title"],
            "slug": row["slug"],
            "source_type": row["source_type"],
            "category": row["category"],
            "url": row["url"],
            "content": row["content"],
            "score": round(float(row["score"]), 4),
        }
        for row in rows
    ]


async def get_kb_document(
    db: AsyncSession,
    document_id: UUID,
) -> Optional[dict[str, Any]]:
    """Fetch a single published KB document by ID."""
    stmt = select(KBDocument).where(
        KBDocument.id == document_id,
        KBDocument.status == "published",
    )
    doc = (await db.execute(stmt)).scalar_one_or_none()
    if doc is None:
        return None

    return {
        "id": str(doc.id),
        "title": doc.title,
        "slug": doc.slug,
        "source_type": doc.source_type,
        "category": doc.category,
        "content": doc.content,
        "url": doc.url,
        "version": doc.version,
        "updated_at": doc.updated_at.isoformat(),
    }
