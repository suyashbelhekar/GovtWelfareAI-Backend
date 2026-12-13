# GovtWelfare AI — Maharashtra Government Scheme Eligibility & RAG Assistant

**GovtWelfare AI** is a bilingual (**English & मराठी**) civic-tech web platform that helps Maharashtra citizens discover welfare schemes they qualify for, check document readiness, track potential benefits, and ask natural-language questions grounded in official Government Resolutions (GRs).

---

## Repositories

| Component | Repository | Stack |
|---|---|---|
| **Frontend** | [GovtWelfareAI-Frontend](https://github.com/suyashbelhekar/GovtWelfareAI-Frontend) | HTML5, CSS3 (Dark/Light Mode), Vanilla ES6+ JavaScript |
| **Backend** | [GovtWelfareAI-Backend](https://github.com/suyashbelhekar/GovtWelfareAI-Backend) | FastAPI, Google Gemini (`gemini-2.5-flash`), ChromaDB, Sentence Transformers |

---

## Key Features

1. **Deterministic Scheme Eligibility Finder**
   - Evaluates citizen profiles across **all 20 Maharashtra welfare schemes** simultaneously.
   - Outputs an exact **Match Score (%)**, status (**Likely Eligible**, **Needs Verification**, **Not Eligible**), matched criteria, missing/unmet conditions, and required documents.
2. **Grounded Bilingual AI Assistant (English & मराठी)**
   - Smart intent routing handles casual conversation naturally and routes scheme-specific queries through the RAG pipeline over **2,109 indexed GR document chunks**.
   - Provides human-friendly answers with expandable source citations and official portal links.
3. **Document Readiness Checker**
   - Interactive scheme-by-scheme checklist showing mandatory vs. optional documents, issuing authorities, and readiness progress.
4. **Personal Benefits Dashboard**
   - Summarizes total estimated annual benefits, eligible scheme counts, and a 4-stage application progress tracker.
5. **Browse Schemes & Category Discovery**
   - Search and filter all 20 schemes across 5 core welfare sectors with full modal details (benefits, rules, steps, FAQs, and official portals).
6. **Modern Accessible UI**
   - Supports **Dark & Light Mode** (persisted with `localStorage` and `prefers-color-scheme`), **English / मराठी** switching, and responsive desktop/mobile navigation.

---

## Covered Welfare Categories (20 Schemes)

| Category | Count | Example Schemes |
|---|---|---|
| **Education & Scholarships** | 4 | Rajarshi Chhatrapati Shahu Maharaj EBC, Panjabrao Deshmukh Hostel Allowance, GOI Post-Matric SC, Savitribai Phule Scholarship |
| **Agriculture & Farmers** | 4 | Namo Shetkari Mahasanman Nidhi, Dr. Babasaheb Ambedkar Krushi Swavalamban, Birsa Munda Krishi Kranti, Gopinath Munde Shetkari Apghat |
| **Women & Child Welfare** | 4 | Mukhyamantri Majhi Ladki Bahin Yojana, Majhi Kanya Bhagyashree, Mukhyamantri Annapurna Yojana, Shubhmangal Samuhik Vivah |
| **Senior Citizens & Divyang** | 4 | Mukhyamantri Vayoshri Yojana, Shravanbal Seva Rajya Nivruttivetan, Sanjay Gandhi Niradhar Anudan, Divyang Post-Matric Scholarship |
| **Housing & Social Welfare** | 4 | Ramai Awas Gharkul, Shabari Awas Gharkul, Modi Awas Gharkul, Punyashlok Ahilyadevi Holkar Gharkul |

---

## System Architecture

```text
┌───────────────────────────┐         HTTPS REST API         ┌────────────────────────────────────┐
│  Frontend (Static Web)    │ ─────────────────────────────► │  Backend (FastAPI + Uvicorn)       │
│  • index.html             │   /health, /schemes,           │  • eligibility_engine.py (Rules)   │
│  • styles.css             │   /evaluate-eligibility, /ask  │  • rag_pipeline.py (Intent + RAG)  │
│  • app.js                 │ ◄───────────────────────────── │  • vector_store.py (ChromaDB)      │
│  • assets/images/         │         JSON + Citations       │  • llm_service.py (Gemini 2.5)     │
└───────────────────────────┘                                └────────────────────────────────────┘
```

- **Low-Memory Production Mode**: When deployed on memory-constrained environments (`RENDER=true` or `LOW_MEMORY_MODE=true`), the backend uses lazy initialization and ChromaDB BM25/keyword retrieval with Marathi alias boosting (~146 MB RAM) instead of loading PyTorch into memory.

---

## Backend API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Service status, vector store count (`2,109` chunks), and active model info |
| `POST` | `/evaluate-eligibility` | Deterministic rule evaluation for all 20 schemes against a citizen profile |
| `POST` | `/ask` | Conversational & GR-grounded RAG question answering in English and मराठी |
| `GET` | `/schemes` | Catalog of all 20 Maharashtra welfare schemes (filterable by `category` / `level`) |
| `GET` | `/schemes/{scheme_id}` | Detailed benefits, eligibility rules, document checklist, steps, and FAQs |
| `GET` | `/categories` | Summary of available scheme categories |
| `GET` | `/api/docs` | Interactive Swagger UI API documentation |

---

## Local Development Setup

### 1. Backend Setup
```bash
git clone https://github.com/suyashbelhekar/GovtWelfareAI-Backend.git
cd GovtWelfareAI-Backend
pip install -r requirements.txt
```

Create a `.env` file in the backend root:
```env
GEMINI_API_KEY=your_google_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
EMBEDDING_MODEL=paraphrase-multilingual-MiniLM-L12-v2
CHROMA_DIR=./chroma_db
```

Start the FastAPI server:
```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Frontend Setup
```bash
git clone https://github.com/suyashbelhekar/GovtWelfareAI-Frontend.git
cd GovtWelfareAI-Frontend
```

Serve the static files locally (e.g. with Python or VS Code Live Server):
```bash
python -m http.server 3000
```

> **Note:** On `localhost` / `127.0.0.1`, `app.js` uses relative API paths by default. To point a local frontend to a remote backend, run this in the browser console:
> ```javascript
> localStorage.setItem('API_BASE', 'https://govtwelfareai-backend.onrender.com');
> location.reload();
> ```

---

## Deployment Guide

### Backend (Render)
1. Create a new **Web Service** (or **Blueprint** using `render.yaml`) connected to `suyashbelhekar/GovtWelfareAI-Backend`.
2. **Build Command:** `pip install -r requirements.txt`
3. **Start Command:** `uvicorn backend.main:app --host 0.0.0.0 --port $PORT --workers 1`
4. **Environment Variables:**
   - `GEMINI_API_KEY` *(required)*
   - `GEMINI_MODEL=gemini-2.5-flash`
   - `LOW_MEMORY_MODE=true` *(auto-enabled on Render via `RENDER=true`)*
   - `CHROMA_DIR=./chroma_db`
   - `PYTHONPATH=.`

### Frontend (Vercel)
1. Import `suyashbelhekar/GovtWelfareAI-Frontend` in Vercel.
2. **Framework Preset:** `Other`
3. **Root Directory:** `./`
4. Deploy — `vercel.json` handles static routing and security headers automatically.

---

## Disclaimer
Eligibility screening is based on official Maharashtra Government Resolution (GR) criteria for informational guidance. Citizens should verify final requirements and submit applications on the respective official government portals (MahaDBT, Aaple Sarkar, etc.).
