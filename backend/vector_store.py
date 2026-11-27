# -*- coding: utf-8 -*-
"""
Vector Store module:
Manages persistent ChromaDB vector collection.
Supports upsert, similarity search, metadata filtering, deduplication, and database rebuilding.
"""
import shutil
from pathlib import Path
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings

import config
from embeddings import EmbeddingService

class VectorStore:
    def __init__(self, persist_directory: Path = config.CHROMA_DIR, collection_name: str = config.COLLECTION_NAME):
        self.persist_directory = Path(persist_directory)
        self.collection_name = collection_name
        self.embedding_service = EmbeddingService()
        self._init_db()

    def _init_db(self):
        """
        Initializes persistent ChromaDB client and gets or creates the target collection.
        """
        self.persist_directory.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory),
            settings=Settings(anonymized_telemetry=False)
        )
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "Maharashtra Government Scheme Eligibility RAG Knowledge Base"}
        )
        print(f"[VectorStore] Connected to ChromaDB at {self.persist_directory}. Current count: {self.collection.count()}")

    def add_chunks(self, chunks: List[Dict[str, Any]], batch_size: int = 64) -> int:
        """
        Adds or updates chunks in the ChromaDB collection using batch processing and deduplication.
        """
        if not chunks:
            return 0

        total = len(chunks)
        print(f"[VectorStore] Ingesting {total} chunks into collection '{self.collection_name}'...")

        texts = [c["text"] for c in chunks]
        embeddings = self.embedding_service.embed_documents(texts, batch_size=batch_size)

        added_count = 0
        for i in range(0, total, batch_size):
            batch_chunks = chunks[i:i + batch_size]
            batch_embeddings = embeddings[i:i + batch_size]

            ids = [c["chunk_id"] for c in batch_chunks]
            documents = [c["text"] for c in batch_chunks]
            metadatas = []
            for c in batch_chunks:
                # Ensure all metadata values are primitive types accepted by ChromaDB
                meta = {
                    "scheme_id": str(c.get("scheme_id", "")),
                    "scheme_name": str(c.get("scheme_name", "")),
                    "document_name": str(c.get("document_name", "")),
                    "document_type": str(c.get("document_type", "")),
                    "source_url": str(c.get("source_url", "")),
                    "page_number": int(c.get("page_number", 1)),
                    "government_level": str(c.get("government_level", "State")),
                    "category": str(c.get("category", "")),
                    "source_type": str(c.get("source_type", "")),
                    "language": str(c.get("language", "mr/en"))
                }
                metadatas.append(meta)

            self.collection.upsert(
                ids=ids,
                documents=documents,
                embeddings=batch_embeddings,
                metadatas=metadatas
            )
            added_count += len(batch_chunks)

        print(f"[VectorStore] Successfully upserted {added_count} chunks. Total in collection: {self.collection.count()}")
        return added_count

    def search(self, query: str, top_k: int = config.TOP_K, filter_dict: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Performs similarity search for a query with optional metadata filtering.
        Returns a list of dictionaries with chunk text, metadata, distance, and similarity score.
        """
        query_embedding = self.embedding_service.embed_query(query)

        query_params: Dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": top_k,
            "include": ["documents", "metadatas", "distances"]
        }
        if filter_dict:
            query_params["where"] = filter_dict

        results = self.collection.query(**query_params)

        formatted_results = []
        if results and "documents" in results and results["documents"]:
            docs = results["documents"][0]
            metas = results["metadatas"][0] if "metadatas" in results else [{}] * len(docs)
            dists = results["distances"][0] if "distances" in results else [0.0] * len(docs)
            ids = results["ids"][0] if "ids" in results else [""] * len(docs)

            for doc_id, doc, meta, dist in zip(ids, docs, metas, dists):
                # Chroma cosine distance is in [0, 2], where 0 is identical
                # Convert distance to similarity score in [0, 1]: sim = 1 - (dist / 2)
                sim_score = max(0.0, min(1.0, 1.0 - (dist / 2.0)))
                formatted_results.append({
                    "chunk_id": doc_id,
                    "text": doc,
                    "metadata": meta,
                    "distance": dist,
                    "similarity": sim_score
                })

        return formatted_results

    def count(self) -> int:
        return self.collection.count()

    def rebuild_database(self):
        """
        Deletes the existing collection and wipes the persistent directory for a clean re-indexing.
        """
        print(f"[VectorStore] Rebuilding database: Deleting collection '{self.collection_name}'...")
        try:
            self.client.delete_collection(name=self.collection_name)
        except Exception as e:
            print(f"[VectorStore] Note during collection delete: {e}")

        # Re-initialize collection
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "Maharashtra Government Scheme Eligibility RAG Knowledge Base"}
        )
        print(f"[VectorStore] Clean collection '{self.collection_name}' created. Count: {self.collection.count()}")
