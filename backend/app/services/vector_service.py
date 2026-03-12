"""FAISS vector search service for semantic bill search."""

import faiss
import numpy as np
import json
import os
import logging
from typing import List, Optional
from app.config import settings
from app.services.llm_service import llm_service

logger = logging.getLogger(__name__)


class VectorService:
    """Handles FAISS index management and semantic search over bills."""

    def __init__(self):
        self.index_path = os.path.join(settings.faiss_index_path, "bills.index")
        self.metadata_path = os.path.join(settings.faiss_index_path, "bills_metadata.json")
        self.dimension = 768  # nomic-embed-text dimension
        self.index: Optional[faiss.IndexFlatIP] = None
        self.metadata: List[dict] = []
        self._load_or_create_index()

    def _load_or_create_index(self):
        """Load existing FAISS index or create a new one."""
        os.makedirs(settings.faiss_index_path, exist_ok=True)

        if os.path.exists(self.index_path) and os.path.exists(self.metadata_path):
            try:
                self.index = faiss.read_index(self.index_path)
                with open(self.metadata_path, "r") as f:
                    self.metadata = json.load(f)
                logger.info(f"Loaded FAISS index with {self.index.ntotal} vectors")
            except Exception as e:
                logger.warning(f"Failed to load FAISS index: {e}. Creating new one.")
                self._create_new_index()
        else:
            self._create_new_index()

    def _create_new_index(self):
        """Create a new FAISS index."""
        self.index = faiss.IndexFlatIP(self.dimension)
        self.metadata = []
        logger.info("Created new FAISS index")

    def _save_index(self):
        """Persist FAISS index and metadata to disk."""
        try:
            faiss.write_index(self.index, self.index_path)
            with open(self.metadata_path, "w") as f:
                json.dump(self.metadata, f)
            logger.info(f"Saved FAISS index with {self.index.ntotal} vectors")
        except Exception as e:
            logger.error(f"Failed to save FAISS index: {e}")

    async def add_bill(self, bill_id: int, bill_text: str, metadata: dict):
        """
        Add a bill to the vector index.
        bill_text: concatenated text representation of the bill for embedding.
        metadata: dict with bill_id, store_name, date, total_amount, etc.
        """
        try:
            embedding = await llm_service.generate_embedding(bill_text)
            if not embedding:
                logger.warning(f"Empty embedding for bill {bill_id}, skipping")
                return

            # Normalize embedding for cosine similarity via inner product
            vec = np.array([embedding], dtype=np.float32)
            faiss.normalize_L2(vec)

            # Handle dimension mismatch on first real embedding
            if self.index.ntotal == 0 and len(embedding) != self.dimension:
                self.dimension = len(embedding)
                self.index = faiss.IndexFlatIP(self.dimension)
                logger.info(f"Adjusted FAISS dimension to {self.dimension}")

            self.index.add(vec)
            self.metadata.append({
                "bill_id": bill_id,
                **metadata
            })
            self._save_index()

            logger.info(f"Added bill {bill_id} to vector index")

        except Exception as e:
            logger.error(f"Failed to add bill {bill_id} to vector index: {e}")

    async def search(self, query: str, limit: int = 10) -> List[dict]:
        """
        Semantic search across stored bills.
        Returns list of matching bills with relevance scores.
        """
        if self.index.ntotal == 0:
            return []

        try:
            embedding = await llm_service.generate_embedding(query)
            if not embedding:
                return []

            vec = np.array([embedding], dtype=np.float32)
            faiss.normalize_L2(vec)

            k = min(limit, self.index.ntotal)
            scores, indices = self.index.search(vec, k)

            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx >= 0 and idx < len(self.metadata):
                    result = {
                        **self.metadata[idx],
                        "relevance_score": float(score)
                    }
                    results.append(result)

            return results

        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            return []

    async def remove_bill(self, bill_id: int):
        """
        Remove a bill from the vector index.
        Since FAISS IndexFlatIP doesn't support removal,
        we rebuild the index without the target bill.
        """
        try:
            if not self.metadata:
                return

            # Find indices to keep
            keep_indices = [
                i for i, m in enumerate(self.metadata) if m["bill_id"] != bill_id
            ]

            if len(keep_indices) == len(self.metadata):
                return  # Bill not in index

            if not keep_indices:
                self._create_new_index()
                self._save_index()
                return

            # Reconstruct vectors for kept entries
            all_vectors = np.array([
                self.index.reconstruct(i) for i in keep_indices
            ], dtype=np.float32)

            new_metadata = [self.metadata[i] for i in keep_indices]

            # Rebuild index
            self.index = faiss.IndexFlatIP(self.dimension)
            self.index.add(all_vectors)
            self.metadata = new_metadata
            self._save_index()

            logger.info(f"Removed bill {bill_id} from vector index")

        except Exception as e:
            logger.error(f"Failed to remove bill {bill_id} from vector index: {e}")

    def get_index_stats(self) -> dict:
        """Get statistics about the current index."""
        return {
            "total_vectors": self.index.ntotal if self.index else 0,
            "dimension": self.dimension,
            "metadata_count": len(self.metadata)
        }


vector_service = VectorService()
