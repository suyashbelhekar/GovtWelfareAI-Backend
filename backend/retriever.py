# -*- coding: utf-8 -*-
"""
Retriever module:
Queries the VectorStore, applies similarity filtering, and structures retrieved evidence.
Supports cross-lingual queries (English and Marathi).
"""
from typing import List, Dict, Any, Optional
import config
from vector_store import VectorStore

class Retriever:
    def __init__(self, vector_store: Optional[VectorStore] = None, similarity_threshold: float = config.SIMILARITY_THRESHOLD):
        self.vector_store = vector_store or VectorStore()
        self.similarity_threshold = similarity_threshold

    def retrieve(
        self,
        query: str,
        top_k: int = config.TOP_K,
        scheme_id: Optional[str] = None,
        category: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieves relevant document chunks for the user's query.
        Filters out low-confidence results below similarity_threshold.
        """
        query = query.strip()
        if not query:
            return []

        filter_dict = {}
        if scheme_id:
            filter_dict["scheme_id"] = scheme_id.upper()
        if category:
            filter_dict["category"] = category

        # Query vector store
        raw_results = self.vector_store.search(
            query=query,
            top_k=top_k * 2 if (scheme_id or category) else top_k,
            filter_dict=filter_dict if filter_dict else None
        )

        # Apply relevance threshold filter
        filtered_results = []
        for res in raw_results:
            if res["similarity"] >= self.similarity_threshold:
                filtered_results.append(res)
            else:
                # Debug logging for discarded low-relevance matches
                # print(f"[Retriever] Discarding low score chunk ({res['similarity']:.3f}): {res['chunk_id']}")
                pass

        # Return top_k results
        return filtered_results[:top_k]

    def format_evidence_for_prompt(self, chunks: List[Dict[str, Any]]) -> str:
        """
        Formats retrieved chunks into clear, numbered evidence blocks for the LLM prompt.
        """
        if not chunks:
            return "No relevant official documents found."

        evidence_blocks = []
        for i, chunk in enumerate(chunks, 1):
            meta = chunk["metadata"]
            doc_name = meta.get("document_name", "Official Source")
            page = meta.get("page_number", "N/A")
            scheme_id = meta.get("scheme_id", "")
            scheme_name = meta.get("scheme_name", "")
            source_url = meta.get("source_url", "")
            sim = chunk.get("similarity", 0.0)

            header = f"--- EVIDENCE BLOCK {i} [Score: {sim:.2f}] ---"
            source_info = f"Scheme: {scheme_id} - {scheme_name} | Document: {doc_name} (Page {page})"
            if source_url:
                source_info += f" | URL: {source_url}"

            block = f"{header}\n{source_info}\nContent:\n{chunk['text'].strip()}\n"
            evidence_blocks.append(block)

        return "\n".join(evidence_blocks)
