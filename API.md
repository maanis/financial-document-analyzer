# API Documentation

**Base URL:** `http://localhost:8000`

Interactive Swagger UI: `http://localhost:8000/docs`

---

## Endpoints Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Serves the frontend UI |
| `POST` | `/analyze` | Synchronous document analysis |
| `POST` | `/analyze/async` | Async document analysis via Celery queue |
| `GET` | `/jobs/{job_id}/stream` | SSE stream of real-time agent progress |
| `GET` | `/jobs/{job_id}` | Poll job status |
| `GET` | `/analyses` | List all past analyses |
| `GET` | `/analyses/{analysis_id}` | Get a specific analysis by ID |

---

## `POST /analyze`

Synchronous analysis. Waits for all 4 agents to complete before returning. Use for simple scripts or testing.

### Request

`multipart/form-data`

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `file` | PDF file | ✅ | — | Financial document to analyze |
| `query` | string | ❌ | `"Analyze this financial document for investment insights"` | Specific question or focus area |

### Example

```bash
curl -X POST http://localhost:8000/analyze \
  -F "file=@TSLA-Q2-2025-Update.pdf" \
  -F "query=What are the key revenue trends and investment risks?"
```

### Response `200 OK`

```json
{
  "status": "success",
  "job_id": "5c6c62bf-94dd-4486-be14-7c1f1dd0c8c7",
  "analysis_id": "ad32f608-1234-5678-abcd-ef0123456789",
  "query": "What are the key revenue trends and investment risks?",
  "analysis": "# Financial Analysis Report\n\n## Executive Summary\n...",
  "file_processed": "TSLA-Q2-2025-Update.pdf"
}
```

### Errors

| Code | Reason |
|------|--------|
| `400` | File is not a PDF |
| `500` | Internal processing error |

---

## `POST /analyze/async`

Queues the job via Celery and returns immediately with a `job_id`. Use this endpoint from the frontend — pair with the SSE stream for real-time progress.

### Request

Same as `POST /analyze`.

### Example

```bash
curl -X POST http://localhost:8000/analyze/async \
  -F "file=@TSLA-Q2-2025-Update.pdf" \
  -F "query=Summarize the risk factors"
```

### Response `200 OK`

```json
{
  "status": "queued",
  "job_id": "5c6c62bf-94dd-4486-be14-7c1f1dd0c8c7"
}
```

---

## `GET /jobs/{job_id}/stream`

**Server-Sent Events (SSE)** endpoint. Opens a persistent HTTP connection and pushes agent progress events to the client in real time as each agent starts and completes.

Connect using the native browser `EventSource` API:

```javascript
const es = new EventSource(`http://localhost:8000/jobs/${jobId}/stream`);

es.onmessage = (event) => {
  const payload = JSON.parse(event.data);
  console.log(payload.type, payload);
};
```

### Event Types

#### `agents_meta`
Sent once immediately on connection. Contains metadata for all 4 agents so the frontend can render all cards upfront.

```json
{
  "type": "agents_meta",
  "agents": [
    { "key": "verifier",           "name": "Document Verifier",    "role": "Checking document structure & validity" },
    { "key": "financial_analyst",  "name": "Financial Analyst",    "role": "Extracting key metrics & trends" },
    { "key": "investment_advisor", "name": "Investment Advisor",   "role": "Generating investment insights" },
    { "key": "risk_assessor",      "name": "Risk Assessor",        "role": "Identifying and rating risk factors" }
  ]
}
```

#### `agent_event`
Fired when an agent starts or completes its task.

```json
{
  "type": "agent_event",
  "agent": "financial_analyst",
  "status": "started",
  "message": "Financial Analyst is now working...",
  "timestamp": "2026-02-25T17:14:32.123456"
}
```

```json
{
  "type": "agent_event",
  "agent": "financial_analyst",
  "status": "completed",
  "message": "# Financial Analysis Report\n\n## Executive Summary\n...",
  "timestamp": "2026-02-25T17:16:10.654321"
}
```

**`status` values:**

| Value | Meaning |
|-------|---------|
| `started` | Agent has begun its task |
| `completed` | Agent has finished successfully |
| `error` | Agent encountered an error |

#### `job_done`
Fired when the entire crew finishes (success or failure). Close the EventSource after receiving this.

```json
{
  "type": "job_done",
  "status": "completed",
  "analysis_id": "ad32f608-1234-5678-abcd-ef0123456789"
}
```

```json
{
  "type": "job_done",
  "status": "failed",
  "error": "Error message here"
}
```

### Full SSE Integration Example

```javascript
async function startAnalysis(file, query) {
  // 1. Submit job
  const form = new FormData();
  form.append('file', file);
  form.append('query', query);

  const res = await fetch('http://localhost:8000/analyze/async', {
    method: 'POST',
    body: form,
  });
  const { job_id } = await res.json();

  // 2. Open SSE stream
  const es = new EventSource(`http://localhost:8000/jobs/${job_id}/stream`);

  es.onmessage = (event) => {
    const payload = JSON.parse(event.data);

    if (payload.type === 'agents_meta') {
      renderAgentCards(payload.agents);
    }

    if (payload.type === 'agent_event') {
      updateAgentCard(payload.agent, payload.status, payload.message);
    }

    if (payload.type === 'job_done') {
      es.close();
      if (payload.status === 'completed') {
        loadResult(payload.analysis_id);
      }
    }
  };
}
```

---

## `GET /jobs/{job_id}`

Poll a job's status manually. Useful as a fallback if SSE is unavailable.

### Response

**Queued / Processing:**
```json
{
  "job_id": "5c6c62bf-94dd-4486-be14-7c1f1dd0c8c7",
  "status": "processing",
  "created_at": "2026-02-25T17:14:00.000000",
  "updated_at": "2026-02-25T17:14:32.000000"
}
```

**Completed:**
```json
{
  "job_id": "5c6c62bf-94dd-4486-be14-7c1f1dd0c8c7",
  "status": "completed",
  "analysis_id": "ad32f608-1234-5678-abcd-ef0123456789",
  "result": "# Financial Analysis Report\n\n...",
  "query": "Summarize the risk factors",
  "created_at": "2026-02-25T17:14:00.000000",
  "updated_at": "2026-02-25T17:16:10.000000"
}
```

**Failed:**
```json
{
  "job_id": "5c6c62bf-94dd-4486-be14-7c1f1dd0c8c7",
  "status": "failed",
  "error": "Error processing document: ...",
  "created_at": "2026-02-25T17:14:00.000000",
  "updated_at": "2026-02-25T17:14:45.000000"
}
```

**`status` values:**

| Value | Meaning |
|-------|---------|
| `queued` | Job is waiting in the Celery queue |
| `processing` | Crew is actively running |
| `completed` | All agents finished, result available |
| `failed` | An error occurred during processing |

---

## `GET /analyses`

List all past analyses stored in MongoDB, sorted by most recent first.

### Query Parameters

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `limit` | integer | `20` | Max number of results to return |

### Example

```bash
curl http://localhost:8000/analyses?limit=50
```

### Response `200 OK`

```json
{
  "analyses": [
    {
      "id": "ad32f608-1234-5678-abcd-ef0123456789",
      "file_id": "ca94620c-9cf1-457f-8c42-c4ca66261f6e",
      "filename": "TSLA-Q2-2025-Update.pdf",
      "query": "What are the key revenue trends?",
      "result": "# Financial Analysis Report\n\n...",
      "created_at": "2026-02-25T17:16:10.654321"
    }
  ]
}
```

---

## `GET /analyses/{analysis_id}`

Retrieve a single analysis by its ID.

### Example

```bash
curl http://localhost:8000/analyses/ad32f608-1234-5678-abcd-ef0123456789
```

### Response `200 OK`

```json
{
  "id": "ad32f608-1234-5678-abcd-ef0123456789",
  "file_id": "ca94620c-9cf1-457f-8c42-c4ca66261f6e",
  "filename": "TSLA-Q2-2025-Update.pdf",
  "query": "What are the key revenue trends?",
  "result": "# Financial Analysis Report\n\n## Executive Summary\n...",
  "created_at": "2026-02-25T17:16:10.654321"
}
```

### Errors

| Code | Reason |
|------|--------|
| `404` | Analysis ID not found |

---

## Notes

**CORS** — If your frontend runs on a different port (e.g., `localhost:5173`), add CORS middleware to `main.py`:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**Result format** — All `result` fields are Markdown-formatted strings. Use `react-markdown` or `marked.js` to render them properly in the frontend.
