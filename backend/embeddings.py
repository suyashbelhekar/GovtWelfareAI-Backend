# -*- coding: utf-8 -*-
"""
Embeddings module:
Wraps Sentence Transformers for multilingual embeddings (English and Marathi).
Includes batch encoding, caching, and cosine similarity helper.
"""
from typing import List, Union
import numpy as np
from sentence_transformers import SentenceTransformer
import config

class EmbeddingService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(EmbeddingService, cls).__new__(cls)
            cls._instance._init_model()
        return cls._instance

    def _init_model(self):
        print(f"[EmbeddingService] Initializing Sentence Transformer: {config.EMBEDDING_MODEL_NAME}...")
        self.model = SentenceTransformer(config.EMBEDDING_MODEL_NAME)
        # Use get_embedding_dimension or fallback to get_sentence_embedding_dimension
        if hasattr(self.model, "get_embedding_dimension"):
            self.embedding_dimension = self.model.get_embedding_dimension()
        else:
            self.embedding_dimension = self.model.get_sentence_embedding_dimension()
        print(f"[EmbeddingService] Model loaded. Dimension: {self.embedding_dimension}")

    def embed_query(self, query: str) -> List[float]:
        """
        Embeds a single text query into a vector representation.
        """
        query = query.strip()
        if not query:
            return [0.0] * self.embedding_dimension
        emb = self.model.encode(query, convert_to_numpy=True, normalize_embeddings=True)
        return emb.tolist()

    def embed_documents(self, documents: List[str], batch_size: int = 32) -> List[List[float]]:
        """
        Generates normalized embeddings for a list of document chunks.
        """
        if not documents:
            return []
        print(f"[EmbeddingService] Encoding {len(documents)} text chunks (batch size {batch_size})...")
        embeddings = self.model.encode(
            documents,
            batch_size=batch_size,
            show_progress_bar=True,
            convert_to_numpy=True,
            normalize_embeddings=True
        )
        return embeddings.tolist()
