"""Semantic search API endpoint using FAISS."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.database import get_db
from app.services.vector_service import vector_service
from app.schemas.analytics import SearchQuery, SearchResult

router = APIRouter(prefix="/api/search", tags=["Search"])


@router.post("", response_model=List[SearchResult])
async def semantic_search(query: SearchQuery):
    """
    Perform semantic search across stored bills.
    Supports natural language queries like:
    - "When did I buy Basmati rice last?"
    - "Show all electricity bills above 2000 rupees"
    - "How much did I spend on milk in January?"
    """
    results = await vector_service.search(query.query, query.limit)

    return [
        SearchResult(
            bill_id=r["bill_id"],
            store_name=r.get("store_name"),
            bill_date=r.get("bill_date"),
            total_amount=float(r.get("total_amount", 0)),
            relevance_score=round(r.get("relevance_score", 0), 4),
            matched_text=r.get("items_summary", ""),
        )
        for r in results
    ]


@router.get("/stats")
async def search_stats():
    """Get vector index statistics."""
    return vector_service.get_index_stats()
