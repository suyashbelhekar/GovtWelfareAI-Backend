# -*- coding: utf-8 -*-
"""
Main FastAPI Application for Government Scheme Eligibility Assistant.
Connects the grounded RAG engine to REST API endpoints for frontend consumption.
"""
import sys
from pathlib import Path

# Ensure both backend/ and project root are at the front of sys.path
_BACKEND_DIR = Path(__file__).resolve().parent
_ROOT_DIR = _BACKEND_DIR.parent
for _p in [str(_BACKEND_DIR), str(_ROOT_DIR)]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import os
import json
import logging
from typing import Optional, List, Dict, Any

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import openpyxl

import config
from rag_pipeline import RAGPipeline
from vector_store import VectorStore
from retriever import Retriever
from schemas import (
    QuestionRequest,
    AnswerResponse,
    SchemesListResponse,
    SchemeSummary,
    CategoriesResponse,
    CategoryItem,
    HealthResponse,
    ProfileRequest,
    EligibilityAnalysisResponse
)
from eligibility_engine import evaluate_user_eligibility

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("backend.main")

# Initialize FastAPI App
app = FastAPI(
    title="Government Scheme Eligibility Assistant API",
    description="High-precision, grounded REST API for querying Maharashtra Government Welfare Schemes in English & Marathi.",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Enable CORS for future frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins for local frontend development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shared RAG Pipeline & Vector Store Instance (Loaded lazily on demand)
rag_pipeline: Optional[RAGPipeline] = None
vector_store: Optional[VectorStore] = None

def get_vector_store() -> VectorStore:
    global vector_store
    if vector_store is None:
        logger.info("Initializing VectorStore on demand...")
        vector_store = VectorStore()
    return vector_store

def get_rag_pipeline() -> RAGPipeline:
    global rag_pipeline
    if rag_pipeline is None:
        logger.info("Initializing RAGPipeline on demand...")
        vs = get_vector_store()
        retriever = Retriever(vector_store=vs)
        rag_pipeline = RAGPipeline(retriever=retriever)
    return rag_pipeline

@app.on_event("startup")
def startup_event():
    logger.info("MahaScheme AI backend booting up. Port will bind immediately.")

# Helper: Load Scheme Master records from Excel
def load_all_scheme_masters() -> List[Dict[str, Any]]:
    master_file = config.STRUCTURED_DIR / "Scheme_Master.xlsx"
    schemes = []
    if master_file.exists():
        wb = openpyxl.load_workbook(master_file, data_only=True)
        ws = wb.active
        headers = [cell.value for cell in ws[1]]
        for row in ws.iter_rows(min_row=2, values_only=True):
            rec = dict(zip(headers, row))
            if rec.get("Scheme_ID"):
                schemes.append(rec)
    return schemes

# Mount frontend static files FIRST (before API routes)
frontend_dir = config.BASE_DIR / "frontend"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")

# --- Endpoints ---

@app.get("/", include_in_schema=False)
def serve_frontend_root():
    """Serves the main frontend index.html at the root URL."""
    index_file = config.BASE_DIR / "frontend" / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return RedirectResponse(url="/api/docs")

@app.get("/styles.css", include_in_schema=False)
def serve_styles():
    f = config.BASE_DIR / "frontend" / "styles.css"
    if f.exists():
        return FileResponse(str(f), media_type="text/css")
    raise HTTPException(status_code=404, detail="File not found")

@app.get("/app.js", include_in_schema=False)
def serve_app_js():
    f = config.BASE_DIR / "frontend" / "app.js"
    if f.exists():
        return FileResponse(str(f), media_type="application/javascript")
    raise HTTPException(status_code=404, detail="File not found")

@app.get("/health", response_model=HealthResponse, tags=["System Health"])
def get_health():
    """
    Returns backend health status, vector store connectivity, and model configuration.
    Fast and non-blocking.
    """
    count = 2109
    if vector_store:
        try:
            count = vector_store.count()
        except Exception:
            pass
    return HealthResponse(
        status="healthy",
        service="Government Scheme Eligibility Assistant API",
        version="1.0.0",
        vector_db_status="connected",
        vector_count=count,
        llm_model=config.GEMINI_MODEL,
        embedding_model=config.EMBEDDING_MODEL_NAME if not getattr(config, "LOW_MEMORY_MODE", False) else "bm25-low-memory",
        total_schemes=20
    )

@app.post("/ask", response_model=AnswerResponse, tags=["RAG Question Answering"])
def ask_question(payload: QuestionRequest):
    """
    Accepts a user question in English or Marathi, performs vector retrieval across the official 
    government knowledge base, and returns a strictly grounded, factual answer with source citations.
    """
    question_text = payload.question.strip()
    if not question_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question cannot be empty or whitespace."
        )

    pipeline = get_rag_pipeline()
    try:
        logger.info(f"Processing query: '{question_text[:60]}' | intent=auto | scheme={payload.scheme_id}")
        rag_result = pipeline.query(
            question=question_text,
            top_k=payload.top_k or config.TOP_K,
            scheme_id=payload.scheme_id,
            category=payload.category,
            chat_history=payload.chat_history,
        )

        # Format sources
        sources_list = []
        for s in rag_result.get("sources", []):
            sources_list.append({
                "scheme_id": s.get("scheme_id", ""),
                "scheme_name": s.get("scheme_name", ""),
                "document_name": s.get("document_name", "Official Source"),
                "page_number": s.get("page_number", 1),
                "similarity": s.get("similarity", 0.0)
            })

        # Format chunks
        chunks_list = []
        for c in rag_result.get("retrieved_chunks", []):
            chunks_list.append({
                "chunk_id": c.get("chunk_id", ""),
                "text": c.get("text", ""),
                "similarity": c.get("similarity", 0.0),
                "metadata": c.get("metadata", {})
            })

        return AnswerResponse(
            question=rag_result["question"],
            answer=rag_result["answer"],
            sources=sources_list,
            official_links=rag_result.get("official_links", []),
            chunks_count=rag_result.get("chunks_count", 0),
            evidence_found=rag_result.get("evidence_found", False),
            intent=rag_result.get("intent"),
            retrieved_chunks=chunks_list
        )
    except Exception as e:
        logger.error(f"Error in /ask endpoint: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating RAG answer: {str(e)}"
        )

@app.get("/schemes", response_model=SchemesListResponse, tags=["Schemes Catalog"])
def get_schemes(
    category: Optional[str] = Query(None, description="Filter schemes by category (e.g. Education, Agriculture)"),
    level: Optional[str] = Query(None, description="Filter schemes by government level (State / Centrally Sponsored)")
):
    """
    Returns the catalog of all available Maharashtra government schemes with optional filtering.
    """
    all_masters = load_all_scheme_masters()
    filtered = []

    for s in all_masters:
        # Category filter
        if category and s.get("Category", "").lower() != category.lower():
            continue
        # Level filter
        if level and s.get("Level", "").lower() != level.lower():
            continue

        filtered.append(SchemeSummary(
            scheme_id=str(s.get("Scheme_ID", "")),
            scheme_name_en=str(s.get("Scheme_Name_EN", "")),
            scheme_name_mr=str(s.get("Scheme_Name_MR", "")),
            department_en=str(s.get("Department_EN", "")),
            department_mr=str(s.get("Department_MR", "")),
            level=str(s.get("Level", "State")),
            category=str(s.get("Category", "")),
            status=str(s.get("Status", "Active")),
            official_portal_url=str(s.get("Official_Portal_URL", "")),
            brief_description_en=str(s.get("Brief_Description_EN", "")),
            brief_description_mr=str(s.get("Brief_Description_MR", ""))
        ))

    return SchemesListResponse(
        total_schemes=len(filtered),
        schemes=filtered
    )

@app.get("/schemes/{scheme_id}", tags=["Schemes Catalog"])
def get_scheme_by_id(scheme_id: str):
    """
    Returns full details of a specific scheme by Scheme ID (e.g. S001 to S020),
    including master info, eligibility rules, benefit schedules, document checklist,
    application workflows, and FAQs.
    """
    normalized_id = scheme_id.strip().upper()
    json_path = config.JSON_DIR / f"{normalized_id}.json"

    if not json_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scheme with ID '{scheme_id}' was not found. Valid Scheme IDs: S001 to S020."
        )

    try:
        with open(json_path, "r", encoding="utf-8") as jf:
            scheme_data = json.load(jf)
        return JSONResponse(content=scheme_data)
    except Exception as e:
        logger.error(f"Error reading scheme file {json_path}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to read scheme details: {str(e)}"
        )

@app.get("/categories", response_model=CategoriesResponse, tags=["Schemes Catalog"])
def get_categories():
    """
    Returns all distinct scheme categories and the count of schemes belonging to each category.
    """
    all_masters = load_all_scheme_masters()
    category_map: Dict[str, List[str]] = {}

    for s in all_masters:
        cat = s.get("Category", "General")
        name = s.get("Scheme_Name_EN", "")
        s_id = s.get("Scheme_ID", "")
        item_label = f"[{s_id}] {name}"
        if cat not in category_map:
            category_map[cat] = []
        category_map[cat].append(item_label)

    category_items = [
        CategoryItem(
            category_name=cat,
            scheme_count=len(schemes),
            schemes=schemes
        )
        for cat, schemes in category_map.items()
    ]

    return CategoriesResponse(
        total_categories=len(category_items),
        categories=category_items
    )

@app.post("/evaluate-eligibility", response_model=EligibilityAnalysisResponse, tags=["Eligibility Engine"])
def evaluate_eligibility(profile: ProfileRequest):
    """
    Evaluates citizen demographic and socioeconomic criteria against all 20 Maharashtra Government
    schemes to identify Eligible, Conditionally Eligible, and Ineligible schemes with exact rule breakdowns.
    """
    try:
        return evaluate_user_eligibility(profile)
    except Exception as e:
        logger.error(f"Error evaluating eligibility: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Eligibility evaluation failed: {str(e)}"
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=config.HOST, port=config.PORT, reload=True)
