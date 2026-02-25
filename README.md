# Financial Document Analyzer 🧾🤖

An AI-powered financial document analysis system using **CrewAI**, **FastAPI**, and multi-agent orchestration. Upload any financial PDF and watch four specialized AI agents analyze it in real time.

---

## 🖥️ Preview

### Upload & Analyze
![Upload Page](../frontend/public/screenshots/upload.png)

### Live Agent Progress
![Agent Progress](../frontend/public/screenshots/progress_start.png)
![Agent Mid Progress](../frontend/public/screenshots/progress_mid.png)

### Jobs Dashboard
![Jobs Page](../frontend/public/screenshots/jobs.png)

### Analysis History
![History Page](../frontend/public/screenshots/history.png)

### Results
![Results Page](../frontend/public/screenshots/results.png)

---

## 📁 Project Structure

```
financial-document-analyzer/
├── backend/
│   ├── main.py           # FastAPI app, endpoints, SSE stream
│   ├── agents.py         # CrewAI agent definitions (Gemini LLM)
│   ├── task.py           # CrewAI task definitions with Markdown formatting
│   ├── tools.py          # @tool-decorated PDF reader for CrewAI
│   ├── database.py       # MongoDB — analyses, jobs, agent events
│   ├── worker.py         # Celery worker — runs crew, writes agent events
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/              # React + TypeScript source
│   ├── public/
│   │   └── screenshots/  # UI screenshots
│   ├── package.json
│   └── vite.config.ts
├── Bugs.md               # All bugs found and fixed
├── API.md                # Full API documentation
└── README.md             # This file
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+
- MongoDB ([local](https://www.mongodb.com/try/download/community) or [Atlas free tier](https://www.mongodb.com/atlas))
- Redis
- Gemini API key — free at [aistudio.google.com](https://aistudio.google.com/app/apikey)

---

## Backend Setup

### 1. Navigate to backend

```bash
cd backend
```

### 2. Create and activate virtual environment

```bash
python -m venv venv

# Mac/Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file inside `backend/`:

```env
# Required: Gemini API Key
GEMINI_API_KEY=your_gemini_api_key_here

# Required: MongoDB
MONGO_URI=mongodb://localhost:27017
MONGO_DB=financial_analyzer

# Optional: Redis for async queue
REDIS_URL=redis://localhost:6379
```

### 5. Start MongoDB

```bash
# Docker
docker run -d -p 27017:27017 mongo

# Or use MongoDB Atlas — just update MONGO_URI in .env
```

### 6. Start Redis

```bash
docker run -d -p 6379:6379 redis
```

### 7. Start the Celery worker

```bash
# --pool=solo is required on Windows
celery -A worker worker --loglevel=info --pool=solo
```

### 8. Start the FastAPI server

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Backend is now running at `http://localhost:8000`
Swagger docs at `http://localhost:8000/docs`

---

## Frontend Setup

### 1. Navigate to frontend

```bash
cd frontend
```

### 2. Install dependencies

```bash
npm install
# or
bun install
```

### 3. Start the dev server

```bash
npm run dev
# or
bun dev
```

Frontend is now running at `http://localhost:5173`

> Make sure the backend is running on port 8000 before using the frontend.

---

## 🏗️ Architecture

```
┌─────────────────┐    HTTP/SSE   ┌──────────────────┐
│ React Frontend  │ ───────────►  │  FastAPI Backend │
│ (Vite + TSX)    │ ◄───────────  │  (main.py)       │
└─────────────────┘               └────────┬─────────┘
                                           │
                      ┌────────────────────┼────────────────────┐
                      │                    │                     │
                ┌─────▼──────┐   ┌─────────▼──────┐   ┌────────▼────┐
                │   Redis    │   │    CrewAI Crew  │   │   MongoDB   │
                │  (broker)  │   │                 │   │  (storage)  │
                └─────┬──────┘   └─────────┬───────┘   └─────────────┘
                      │                    │
                ┌─────▼────────┐   ┌───────▼──────────────────────┐
                │ Celery Worker│   │   Sequential Agent Pipeline   │
                │ (worker.py)  │   │   1. Document Verifier        │
                └──────────────┘   │   2. Financial Analyst        │
                                   │   3. Investment Advisor       │
                                   │   4. Risk Assessor            │
                                   └──────────────────────────────┘
```

## ⭐ Bonus Features

**Async Queue (Celery + Redis)** — Jobs are queued via Celery, processed in the background. Windows-compatible via `--pool=solo`.

**MongoDB Database** — Every analysis, job status, and agent event is persisted. Full history browsable from the UI.

**Real-Time SSE Streaming** — `GET /jobs/{job_id}/stream` pushes live agent events to the frontend via Server-Sent Events. No polling, no websockets — just a clean HTTP stream.

**React Frontend** — Full TypeScript + React frontend with drag-and-drop upload, live agent timeline, jobs dashboard, history, and Markdown-rendered results.

---

## 📄 Additional Docs

- [Bugs.md](./Bugs.md) — All bugs found and fixed with explanations
- [API.md](./API.md) — Complete API reference
