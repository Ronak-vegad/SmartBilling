"""FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.api import bills, categories, stores, analytics, search

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    logger.info("🚀 Starting Smart Bill Analyzer...")

    # Create database tables
    await init_db()
    logger.info("✅ Database initialized")

    # Seed default categories
    from app.database import AsyncSessionLocal
    from app.api.categories import DEFAULT_CATEGORIES
    from app.models.category import Category
    from sqlalchemy import select, func

    async with AsyncSessionLocal() as session:
        for cat_data in DEFAULT_CATEGORIES:
            existing = await session.execute(
                select(Category).where(func.lower(Category.name) == cat_data["name"].lower())
            )
            if not existing.scalar_one_or_none():
                session.add(Category(
                    name=cat_data["name"],
                    icon=cat_data["icon"],
                    color=cat_data["color"],
                    is_default=True,
                ))
        await session.commit()
    logger.info("✅ Default categories seeded")

    yield

    logger.info("👋 Shutting down Smart Bill Analyzer")


app = FastAPI(
    title="Smart Bill Analyzer",
    description="AI Powered Expense Intelligence System — OCR + LLM bill analysis",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(bills.router)
app.include_router(categories.router)
app.include_router(stores.router)
app.include_router(analytics.router)
app.include_router(search.router)


@app.get("/")
async def root():
    return {
        "app": "Smart Bill Analyzer",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/api/health")
async def health_check():
    from app.services.llm_service import llm_service
    from app.services.vector_service import vector_service

    ollama_ok = await llm_service.check_health()
    faiss_stats = vector_service.get_index_stats()

    return {
        "status": "healthy",
        "ollama": "connected" if ollama_ok else "disconnected",
        "faiss": faiss_stats,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.app_host, port=settings.app_port, reload=True)
