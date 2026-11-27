# -*- coding: utf-8 -*-
"""
RAG Pipeline module:
Smart conversational + grounded RAG coordinator.
Routes casual messages to conversational LLM, scheme questions to full RAG retrieval.
"""
from typing import Dict, Any, List, Optional
import config
from retriever import Retriever
from llm_service import LLMService, classify_intent

class RAGPipeline:
    def __init__(self, retriever: Optional[Retriever] = None, llm_service: Optional[LLMService] = None):
        self.retriever = retriever or Retriever()
        self.llm_service = llm_service or LLMService()

    def query(
        self,
        question: str,
        top_k: int = config.TOP_K,
        scheme_id: Optional[str] = None,
        category: Optional[str] = None,
        chat_history: Optional[List[Dict]] = None,
    ) -> Dict[str, Any]:
        """
        Processes a user question with smart intent routing:
        - Casual/conversational → Gemini direct response (no RAG retrieval)
        - Scheme-related → Full RAG: retrieve → evidence → grounded LLM answer
        """
        question = question.strip()
        if not question:
            return {
                "question": "",
                "answer": "Please provide a valid question.",
                "retrieved_chunks": [],
                "sources": [],
                "official_links": [],
                "evidence_found": False,
                "chunks_count": 0,
                "intent": "empty",
            }

        # ── Intent Classification ──────────────────────────────────────────────
        intent = classify_intent(question)

        if intent == 'casual':
            answer = self.llm_service.handle_conversational(question, chat_history)
            return {
                "question": question,
                "answer": answer,
                "retrieved_chunks": [],
                "sources": [],
                "official_links": [],
                "evidence_found": False,
                "chunks_count": 0,
                "intent": "casual",
            }

        # ── RAG Path: Retrieve → Evidence → LLM ───────────────────────────────
        chunks = self.retriever.retrieve(
            query=question,
            top_k=top_k,
            scheme_id=scheme_id,
            category=category,
        )

        evidence_found = len(chunks) > 0

        # Extract unique sources and official links
        sources = []
        official_links = set()
        seen_source_keys = set()

        for chunk in chunks:
            meta = chunk["metadata"]
            doc_name = meta.get("document_name", "Official Source")
            page = meta.get("page_number", 1)
            scheme_id_val = meta.get("scheme_id", "")
            scheme_name_val = meta.get("scheme_name", "")
            source_url = meta.get("source_url", "")

            source_key = (doc_name, page)
            if source_key not in seen_source_keys:
                seen_source_keys.add(source_key)
                sources.append({
                    "scheme_id": scheme_id_val,
                    "scheme_name": scheme_name_val,
                    "document_name": doc_name,
                    "page_number": page,
                    "similarity": round(chunk.get("similarity", 0.0), 3),
                })
            if source_url and source_url.startswith("http"):
                official_links.add(source_url)

        # Format evidence and generate grounded answer
        formatted_evidence = self.retriever.format_evidence_for_prompt(chunks)
        answer = self.llm_service.generate_response(
            query=question,
            evidence_text=formatted_evidence,
            chat_history=chat_history,
        )

        return {
            "question": question,
            "answer": answer,
            "retrieved_chunks": chunks,
            "sources": sources,
            "official_links": sorted(list(official_links)),
            "evidence_found": evidence_found,
            "chunks_count": len(chunks),
            "intent": "rag",
        }
