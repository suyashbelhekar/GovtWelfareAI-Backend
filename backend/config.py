# -*- coding: utf-8 -*-
"""
Single unified configuration for MahaScheme AI.
All Python modules now live in backend/. This file is always at backend/config.py,
so BASE_DIR is unconditionally the parent directory (project root).
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# backend/config.py is always inside backend/, so parent is always the project root
BASE_DIR = Path(__file__).resolve().parent.parent   # …/EgibilityCheckAI

# Put both project root and backend/ on sys.path so all sibling imports resolve
for _p in [str(BASE_DIR), str(BASE_DIR / "backend")]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Load .env from project root
load_dotenv(dotenv_path=BASE_DIR / ".env")

# ── API Keys & Models ─────────────────────────────────────────────────────────
GEMINI_API_KEY       = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL         = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")
_default_low_mem     = "true" if os.getenv("RENDER", "").lower() == "true" else "false"
LOW_MEMORY_MODE      = os.getenv("LOW_MEMORY_MODE", _default_low_mem).lower() in ("true", "1", "yes")

# ── Dataset Directories ───────────────────────────────────────────────────────
# Prefer the database/ junction if it exists, fall back to root-level directory
if (BASE_DIR / "database" / "Government_Scheme_RAG_Dataset").exists():
    DATASET_DIR = BASE_DIR / "database" / "Government_Scheme_RAG_Dataset"
else:
    DATASET_DIR = BASE_DIR / "Government_Scheme_RAG_Dataset"

OFFICIAL_DOCS_DIR = DATASET_DIR / "Official_Documents"
STRUCTURED_DIR    = DATASET_DIR / "Structured_Datasets"
JSON_DIR          = DATASET_DIR / "Scheme_Data_JSON"
RESEARCH_WORKBOOK = DATASET_DIR / "Maharashtra_Scheme_Research.xlsx"
COLLECTION_LOG    = DATASET_DIR / "Document_Collection_Log.xlsx"

# ── Vector Store ──────────────────────────────────────────────────────────────
if (BASE_DIR / "database" / "chroma_db").exists():
    CHROMA_DIR = BASE_DIR / "database" / "chroma_db"
else:
    CHROMA_DIR = BASE_DIR / os.getenv("CHROMA_DIR", "chroma_db")

COLLECTION_NAME = "maharashtra_government_schemes"

# ── Chunking & Retrieval ──────────────────────────────────────────────────────
CHUNK_SIZE           = int(os.getenv("CHUNK_SIZE",           "500"))
CHUNK_OVERLAP        = int(os.getenv("CHUNK_OVERLAP",        "80"))
TOP_K                = int(os.getenv("TOP_K",                "5"))
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD","0.25"))

# ── Server ────────────────────────────────────────────────────────────────────
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
