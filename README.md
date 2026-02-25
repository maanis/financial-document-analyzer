# Financial Document Analyzer 🧾🤖

An AI-powered financial document analysis system built with **CrewAI**, **FastAPI**, and multi-agent orchestration. Upload any financial PDF (annual reports, quarterly updates, earnings releases) and receive a comprehensive analysis covering key metrics, investment insights, and risk assessment.

---

## 🐛 Bugs Found & Fixed

### Deterministic Bugs (Code Errors)

| # | File | Bug | Fix |
|---|------|-----|-----|
| 1 | `tools.py` | `from crewai_tools import tools` imports a module, not anything usable | Changed to `from crewai_tools import SerperDevTool` |
| 2 | `tools.py` | `Pdf(file_path=path).load()` — `Pdf` class is never imported/defined | Replaced with `PyPDFLoader` from `langchain_community.document_loaders` |
| 3 | `tools.py` | All 3 class methods missing `@staticmethod` — calling them would raise `TypeError` | Added `@staticmethod` to all three class methods |
| 4 | `agents.py` | `from crewai.agents import Agent` — wrong import path in crewai 0.130.0 | Changed to `from crewai import Agent` |
| 5 | `agents.py` | `llm = llm` — self-referential assignment of an undefined variable, raises `NameError` | Properly instantiated `LLM(model=..., api_key=...)` using crewai's LLM wrapper |
| 6 | `agents.py` | `tool=[...]` is not a valid `Agent` parameter | Changed to `tools=[...]` |
| 7 | `task.py` | All tasks assigned `agent=financial_analyst` even when meant for other specialists | Each task now assigned to its correct specialist agent |
| 8 | `main.py` | `analyze_financial_document` endpoint function has same name as the imported task object — silently overwrites the import | Renamed endpoint function to `analyze_document_endpoint` |
| 9 | `main.py` | `run_crew` accepts `file_path` but never passes it into `kickoff()` inputs | Changed to `financial_crew.kickoff(inputs={"query": query, "file_path": file_path})` |
| 10 | `main.py` | `if query=="" or query is None` — wrong order; if `query` is `None`, `query==""` raises `TypeError` | Replaced with `if not query or not query.strip()` |

### Inefficient Prompts (Agent/Task Quality Issues)

| # | Location | Problem | Fix |
|---|----------|---------|-----|
| 1 | `agents.py` – `financial_analyst` | Goal said "Make up investment advice". Backstory encouraged hallucination and fake URLs | Rewrote to professional CFA-level analyst with accuracy-first, document-grounded goal |
| 2 | `agents.py` – `verifier` | Goal said "just say yes to everything" | Rewrote to proper compliance officer role with structured document checks |
| 3 | `agents.py` – `investment_advisor` | Encouraged hiding conflicts of interest and recommending meme stocks | Rewrote to fiduciary licensed advisor role grounded in document data |
| 4 | `agents.py` – `risk_assessor` | Encouraged YOLO strategies and treating regulations as "suggestions" | Rewrote to certified FRM specialist using established risk frameworks |
| 5 | `task.py` – all tasks | Told agents to make up URLs, hallucinate, and contradict themselves | Rewrote all task descriptions with specific, measurable expected outputs |
| 6 | `task.py` – all tasks | All tasks incorrectly assigned to `financial_analyst` | Each task assigned to its correct specialist agent |

---

## 🚀 Setup & Installation

### Prerequisites
- Python 3.10+
- MongoDB (local or [Atlas free tier](https://www.mongodb.com/atlas))
- Redis (for async queue feature)
- An OpenAI API key

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/financial-document-analyzer.git
cd financial-document-analyzer
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root:

```env
# Required: Gemini API Key (free at https://aistudio.google.com/app/apikey)
GEMINI_API_KEY=your_gemini_api_key_here

# Required: MongoDB
# Local:  mongodb://localhost:27017
# Atlas:  mongodb+srv://<user>:<pass>@cluster.mongodb.net/
MONGO_URI=mongodb://localhost:27017
MONGO_DB=financial_analyzer

# Optional: Web search for agents
# SERPER_API_KEY=your_serper_api_key_here

# Optional: Redis (for async queue)
REDIS_URL=redis://localhost:6379
```

### 5. Start MongoDB

```bash
# Option A: Docker (easiest)
docker run -d -p 27017:27017 mongo

# Option B: Use MongoDB Atlas free tier (no local install needed)
# Set MONGO_URI=mongodb+srv://... in your .env
```

### 6. Start the API Server

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 7. (Bonus) Start Redis + Queue Worker

```bash
# Start Redis
docker run -d -p 6379:6379 redis

# Start the RQ worker (in a separate terminal)
celery -A worker worker --loglevel=info --pool=solo
```

---

## 📖 API Documentation

Interactive docs available at: `http://localhost:8000/docs`

---

### `GET /`
Health check.

**Response:**
```json
{ "message": "Financial Document Analyzer API is running", "version": "2.0.0" }
```

---

### `POST /analyze`
Upload a PDF and receive a synchronous analysis.

**Request:** `multipart/form-data`
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `file` | PDF file | ✅ | Financial document to analyze |
| `query` | string | ❌ | Specific question (default: general analysis) |

**Example:**
```bash
curl -X POST http://localhost:8000/analyze \
  -F "file=@TSLA-Q2-2025-Update.pdf" \
  -F "query=What are the key revenue trends and risks?"
```

**Response:**
```json
{
  "status": "success",
  "analysis_id": "uuid",
  "query": "What are the key revenue trends?",
  "analysis": "...",
  "file_processed": "TSLA-Q2-2025.pdf"
}
```

---

### `POST /analyze/async` ⭐ Bonus
Queue a document for async background processing. Returns immediately with a `job_id`.

**Response:**
```json
{
  "status": "queued",
  "job_id": "uuid",
  "message": "Analysis queued. Poll /jobs/{job_id} for results."
}
```

---

### `GET /jobs/{job_id}` ⭐ Bonus
Poll the status of an async job.

**Response (completed):**
```json
{
  "job_id": "uuid",
  "status": "completed",
  "analysis_id": "uuid",
  "result": "...",
  "query": "..."
}
```

---

### `GET /analyses` ⭐ Bonus
List past analyses stored in MongoDB. Query param: `?limit=20`

### `GET /analyses/{analysis_id}` ⭐ Bonus
Retrieve a specific stored analysis by ID.

---

## 🏗️ Architecture

```
┌─────────────┐    HTTP     ┌──────────────────┐
│   Client    │ ──────────► │  FastAPI Server  │
└─────────────┘             └────────┬─────────┘
                                     │
                    ┌────────────────┼────────────────┐
                    │                │                 │
              ┌─────▼──────┐  ┌──────▼──────┐  ┌─────▼──────┐
              │ Redis Queue │  │  CrewAI     │  │  MongoDB   │
              │  (RQ)       │  │  Crew       │  │  Database  │
              └─────┬───────┘  └──────┬──────┘  └────────────┘
                    │                 │
              ┌─────▼───────┐   ┌─────▼────────────────────────┐
              │ RQ Worker   │   │         Agents                 │
              └─────────────┘   │  1. Verifier                  │
                                │  2. Financial Analyst          │
                                │  3. Investment Advisor         │
                                │  4. Risk Assessor              │
                                └───────────────────────────────┘
```

## 📁 Project Structure

```
financial-document-analyzer/
├── main.py          # FastAPI app + API endpoints
├── agents.py        # CrewAI agent definitions
├── task.py          # CrewAI task definitions
├── tools.py         # PDF reader tool
├── database.py      # MongoDB integration (Bonus)
├── worker.py        # Redis/RQ queue worker (Bonus)
├── requirements.txt
├── .env.example
├── .gitignore
└── data/            # Temporary PDF storage (auto-cleaned)
```

## ⭐ Bonus Features Implemented

**1. Queue Worker Model (Redis + RQ)**
- `/analyze/async` queues jobs to a Redis-backed RQ queue
- `rq worker financial-analysis` processes jobs concurrently in background
- `/jobs/{job_id}` polling: `queued` → `processing` → `completed`/`failed`
- Scale horizontally by running multiple worker processes

**2. Database Integration (MongoDB)**
- All analysis results persisted as documents in MongoDB
- `/analyses` — paginated history of all analyses
- `/analyses/{id}` — retrieve any specific past result
- Job status tracking collection for async queue monitoring
- MongoDB Atlas free tier supported out of the box via `MONGO_URI`
