# -*- coding: utf-8 -*-
"""
Embeddings module:
Wraps Sentence Transformers for multilingual embeddings (English and Marathi).
Includes lazy initialization, low-memory guard, and batch encoding.
"""
import os
import gc
from typing import List, Union, Optional
import numpy as np
import config

# Memory constraints
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MALLOC_ARENA_MAX"] = "2"


class EmbeddingService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(EmbeddingService, cls).__new__(cls)
            cls._instance.model = None
            cls._instance.embedding_dimension = 384
        return cls._instance

    def _ensure_model(self):
        """
        Lazily loads the SentenceTransformer model on first usage.
        Does not load if config.LOW_MEMORY_MODE is True.
        """
        if getattr(config, "LOW_MEMORY_MODE", False):
            return

        if self.model is None:
            print(f"[EmbeddingService] Lazily loading Sentence Transformer: {config.EMBEDDING_MODEL_NAME}...")
            try:
                import torch
                torch.set_num_threads(1)
                torch.set_grad_enabled(False)
            except ImportError:
                pass

            try:
                from sentence_transformers import SentenceTransformer
                self.model = SentenceTransformer(config.EMBEDDING_MODEL_NAME, device="cpu")
                if hasattr(self.model, "get_embedding_dimension"):
                    self.embedding_dimension = self.model.get_embedding_dimension()
                else:
                    self.embedding_dimension = self.model.get_sentence_embedding_dimension()
                print(f"[EmbeddingService] Model loaded. Dimension: {self.embedding_dimension}")
                gc.collect()
            except Exception as e:
                print(f"[EmbeddingService] Warning: Could not load embedding model ({e}). Using low-memory mode.")
                self.model = None

    def embed_query(self, query: str) -> List[float]:
        """
        Embeds a single text query into a vector representation.
        Returns a zero vector if running in LOW_MEMORY_MODE or if model fails.
        """
        query = query.strip()
        if not query:
            return [0.0] * self.embedding_dimension

        self._ensure_model()
        if self.model is None:
            return [0.0] * self.embedding_dimension

        emb = self.model.encode(query, convert_to_numpy=True, normalize_embeddings=True)
        return emb.tolist()

    def embed_documents(self, documents: List[str], batch_size: int = 32) -> List[List[float]]:
        """
        Generates normalized embeddings for a list of document chunks.
        """
        if not documents:
            return []

        self._ensure_model()
        if self.model is None:
            return [[0.0] * self.embedding_dimension for _ in documents]

        print(f"[EmbeddingService] Encoding {len(documents)} text chunks (batch size {batch_size})...")
        embeddings = self.model.encode(
            documents,
            batch_size=batch_size,
            show_progress_bar=True,
            convert_to_numpy=True,
            normalize_embeddings=True
        )
        gc.collect()
        return embeddings.tolist()
