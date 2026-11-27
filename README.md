# MahaScheme AI — Backend (GovtWelfareAI)

FastAPI REST API & Grounded Multilingual RAG Engine for **Maharashtra Government Welfare Schemes**.

Deployed on **Render** with ChromaDB vector search (2,109 indexed chunks), Google Gemini LLM, and Sentence Transformers embeddings.

## 🚀 Repositories
- **Backend (Render)**: [GovtWelfareAI-Backend](https://github.com/suyashbelhekar/GovtWelfareAI-Backend)
- **Frontend (Vercel)**: [GovtWelfareAI-Frontend](https://github.com/suyashbelhekar/GovtWelfareAI-Frontend)

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Service health, vector count (2,109 chunks), and models |
| `POST` | `/evaluate-eligibility` | Rule-based evaluation with match score %, criteria breakdown & docs |
| `POST` | `/ask` | Grounded RAG query answering in English & मराठी |
| `GET` | `/schemes` | Catalog list of all 20 welfare schemes |
| `GET` | `/schemes/{scheme_id}` | Full guidelines, documents checklist, and benefits |
| `GET` | `/categories` | Scheme categories summary |
| `GET` | `/api/docs` | Interactive Swagger UI documentation |

---

## 🛠️ Deployment on Render

### Method A: Blueprints (render.yaml)
1. Go to [dashboard.render.com](https://dashboard.render.com).
2. Click **New +** → **Blueprint**.
3. Connect repository: `suyashbelhekar/GovtWelfareAI-Backend`.
4. Render will automatically detect `render.yaml`.
5. Enter your `GEMINI_API_KEY` when prompted.
6. Click **Apply**.

### Method B: Manual Web Service
1. Click **New +** → **Web Service**.
2. Connect `suyashbelhekar/GovtWelfareAI-Backend`.
3. Set configuration:
   - **Runtime**: Python
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
4. Add Environment Variables:
   - `GEMINI_API_KEY`: *(your Google Gemini API key)*
   - `GEMINI_MODEL`: `gemini-2.5-flash`
   - `EMBEDDING_MODEL`: `paraphrase-multilingual-MiniLM-L12-v2`
   - `CHROMA_DIR`: `./chroma_db`
   - `HOST`: `0.0.0.0`
5. Click **Create Web Service**.

---

## 💻 Local Development
```bash
# Clone
git clone https://github.com/suyashbelhekar/GovtWelfareAI-Backend.git
cd GovtWelfareAI-Backend

# Install dependencies
pip install -r requirements.txt

# Run server
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
