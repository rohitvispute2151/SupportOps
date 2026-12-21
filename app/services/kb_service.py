import asyncio
import re
from typing import Any, Optional
from uuid import UUID

from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import async_session_factory
from app.core.retry import retry_with_backoff
from app.models.knowledge import KBChunk, KBDocument

query_embeddings = GoogleGenerativeAIEmbeddings(
    model=settings.EMBEDDING_MODEL,
    task_type="RETRIEVAL_QUERY",
)

rewrite_model = ChatGoogleGenerativeAI(
    model=settings.DEFAULT_CHAT_MODEL, temperature=0.0
)

REWRITE_PROMPT = (
    "Look at the customer support search query and reason about its underlying semantic intent.\n"
    "Rewrite it into a clear, concise knowledge-base search query that preserves important "
    "product names, billing terms, and error codes.\n"
    "Return ONLY the improved query text.\n"
    "\n ------- \n"
    "{question}"
    "\n ------- \n"
    "Improved search query:"
)


async def rewrite_query(query: str) -> str:
    """Rewrite a user query into an improved search query for hybrid KB retrieval."""
    prompt = REWRITE_PROMPT.format(question=query)
    try:
        response = await retry_with_backoff(
            lambda: rewrite_model.ainvoke([HumanMessage(content=prompt)]),
            max_attempts=settings.LLM_RETRY_ATTEMPTS,
            base_delay=settings.LLM_RETRY_BASE_DELAY,
            operation_name="rewrite_query",
        )
        content = response.content
        if isinstance(content, list):
            text = " ".join(
                block.get("text", "")
                for block in content
                if isinstance(block, dict) and block.get("type") == "text"
            ).strip()
        else:
            text = str(content).strip()
        return text or query
    except Exception:
        return query


async def search_kb(
    db: AsyncSession,
    query: str,
    source_type: Optional[str] = None,
    category: Optional[str] = None,
    top_k: int = settings.TOP_K,
) -> list[dict[str, Any]]:
    """Parallel hybrid (pgvector cosine similarity + PostgreSQL full-text) search over published KB chunks."""
    candidate_k = max(top_k * 3, 15)

    def _apply_filters(stmt):
        if source_type:
            stmt = stmt.where(KBDocument.source_type == source_type)
        if category:
            stmt = stmt.where(KBDocument.category == category)
        return stmt

    async def _vector_search() -> list[dict[str, Any]]:
        query_vec = await retry_with_backoff(
            lambda: query_embeddings.aembed_query(
                query,
                output_dimensionality=settings.EMBEDDING_DIMENSIONS,
            ),
            max_attempts=settings.LLM_RETRY_ATTEMPTS,
            base_delay=settings.LLM_RETRY_BASE_DELAY,
            operation_name="embed_query",
        )
        vector_score = (1.0 - KBChunk.embedding.cosine_distance(query_vec)).label(
            "vector_score"
        )
        stmt = (
            _apply_filters(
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
                    vector_score,
                )
                .join(KBDocument, KBChunk.document_id == KBDocument.id)
                .where(
                    KBDocument.status == "published",
                    KBChunk.embedding.is_not(None),
                )
            )
            .order_by(desc(vector_score))
            .limit(candidate_k)
        )

        rows = (await db.execute(stmt)).mappings().all()
        return [dict(r) for r in rows]

    async def _keyword_search() -> list[dict[str, Any]]:
        terms = re.findall(r"[a-zA-Z0-9]+", query)
        if not terms:
            return []

        ts_query = func.websearch_to_tsquery("english", " OR ".join(terms))
        keyword_score = func.coalesce(
            func.ts_rank_cd(KBChunk.search_vector, ts_query), 0.0
        ).label("keyword_score")

        stmt = (
            _apply_filters(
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
                    keyword_score,
                )
                .join(KBDocument, KBChunk.document_id == KBDocument.id)
                .where(
                    KBDocument.status == "published",
                    KBChunk.search_vector.is_not(None),
                    KBChunk.search_vector.op("@@")(ts_query),
                )
            )
            .order_by(desc(keyword_score))
            .limit(candidate_k)
        )

        # Use a separate session so keyword search runs concurrently with embedding + vector search
        async with async_session_factory() as kw_db:
            rows = (await kw_db.execute(stmt)).mappings().all()
            return [dict(r) for r in rows]

    vector_rows, keyword_rows = await asyncio.gather(
        _vector_search(),
        _keyword_search(),
    )

    rrf_k = 60
    merged: dict[UUID, dict[str, Any]] = {}

    for rank, row in enumerate(vector_rows, start=1):
        cid = row["chunk_id"]
        merged[cid] = {
            **row,
            "vector_score": float(row["vector_score"]),
            "keyword_score": 0.0,
            "rrf_score": 1.0 / (rrf_k + rank),
        }

    for rank, row in enumerate(keyword_rows, start=1):
        cid = row["chunk_id"]
        kw_score = float(row["keyword_score"])
        rrf_contrib = 1.0 / (rrf_k + rank)
        if cid in merged:
            merged[cid]["keyword_score"] = kw_score
            merged[cid]["rrf_score"] += rrf_contrib
        else:
            merged[cid] = {
                **row,
                "vector_score": 0.0,
                "keyword_score": kw_score,
                "rrf_score": rrf_contrib,
            }

    ranked = sorted(
        merged.values(),
        key=lambda r: r["rrf_score"],
        reverse=True,
    )[:top_k]

    results: list[dict[str, Any]] = []
    for row in ranked:
        score = row["rrf_score"]
        print(
            f"title={row['title']} | rrf={score:.6f} "
            f"| vector={row['vector_score']:.4f} | keyword={row['keyword_score']:.4f}"
        )
        results.append(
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
                "score": round(score, 6),
            }
        )
    return results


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
