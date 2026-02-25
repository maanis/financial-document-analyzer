from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import os
import uuid
import asyncio
import json
from datetime import datetime
from pathlib import Path

from crewai import Crew, Process
from agents import financial_analyst, verifier, investment_advisor, risk_assessor
from task import verification, analyze_financial_document, investment_analysis, risk_assessment
from database import init_db, save_analysis, get_analysis, list_analyses, get_agent_events, push_agent_event, create_job, update_job
from worker import enqueue_analysis, get_job_result, AGENTS

app = FastAPI(title="Financial Document Analyzer", version="2.0.0")

# Add CORS middleware to allow all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    init_db()


def run_crew_sync(query: str, file_path: str, job_id: str = None) -> str:
    """Run crew synchronously with optional agent event tracking."""
    task_tracker = {"index": 0}

    def task_callback(task_output):
        if not job_id:
            return
        idx = task_tracker["index"]
        if idx < len(AGENTS):
            agent_info = AGENTS[idx]
            push_agent_event(job_id, agent_info["key"], "completed", str(task_output)[:500])
            task_tracker["index"] += 1
            if task_tracker["index"] < len(AGENTS):
                next_agent = AGENTS[task_tracker["index"]]
                push_agent_event(job_id, next_agent["key"], "started", f"{next_agent['name']} is now working...")

    if job_id:
        push_agent_event(job_id, AGENTS[0]["key"], "started", f"{AGENTS[0]['name']} is now working...")

    crew = Crew(
        agents=[verifier, financial_analyst, investment_advisor, risk_assessor],
        tasks=[verification, analyze_financial_document, investment_analysis, risk_assessment],
        process=Process.sequential,
        verbose=True,
        task_callback=task_callback,
    )
    return str(crew.kickoff(inputs={"query": query, "file_path": file_path}))


# ── Frontend ──────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    html_path = Path("frontend.html")
    if html_path.exists():
        return HTMLResponse(content=html_path.read_text())
    return HTMLResponse("<h1>Frontend not found</h1>")


# ── Sync Analyze ──────────────────────────────────────────────────────────────

@app.post("/analyze")
async def analyze_document_endpoint(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights"),
):
    file_id   = str(uuid.uuid4())
    job_id    = str(uuid.uuid4())
    file_path = f"data/financial_document_{file_id}.pdf"

    try:
        os.makedirs("data", exist_ok=True)

        if not file.filename.endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF files are supported.")

        with open(file_path, "wb") as f:
            f.write(await file.read())

        if not query or not query.strip():
            query = "Analyze this financial document for investment insights"
        else:
            query = query.strip()

        create_job(job_id, filename=file.filename, query=query)
        update_job(job_id, status="processing")

        result = run_crew_sync(query=query, file_path=file_path, job_id=job_id)

        analysis_id = save_analysis(
            file_id=file_id, filename=file.filename, query=query, result=result
        )
        update_job(job_id, status="completed", analysis_id=analysis_id)

        return {
            "status": "success", "job_id": job_id,
            "analysis_id": analysis_id, "query": query,
            "analysis": result, "file_processed": file.filename,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass


# ── Async Analyze (Celery) ────────────────────────────────────────────────────

@app.post("/analyze/async")
async def analyze_document_async(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights"),
):
    file_id   = str(uuid.uuid4())
    job_id    = str(uuid.uuid4())
    file_path = f"data/financial_document_{file_id}.pdf"

    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    os.makedirs("data", exist_ok=True)
    with open(file_path, "wb") as f:
        f.write(await file.read())

    if not query or not query.strip():
        query = "Analyze this financial document for investment insights"
    else:
        query = query.strip()

    create_job(job_id, filename=file.filename, query=query)
    enqueue_analysis(
        query=query, file_path=file_path,
        file_id=file_id, filename=file.filename, job_id=job_id
    )

    return {"status": "queued", "job_id": job_id}


# ── SSE Stream ────────────────────────────────────────────────────────────────

@app.get("/jobs/{job_id}/stream")
async def stream_job_events(job_id: str):
    """SSE endpoint — polls MongoDB every second and pushes agent events to client."""
    from database import get_job

    async def event_generator():
        last_timestamp = None

        # Send agent metadata first so frontend knows all agents upfront
        yield f"data: {json.dumps({'type': 'agents_meta', 'agents': AGENTS})}\n\n"

        while True:
            events = get_agent_events(job_id, after_timestamp=last_timestamp)
            for event in events:
                last_timestamp = datetime.fromisoformat(event["timestamp"])
                payload = {
                    "type":      "agent_event",
                    "agent":     event["agent"],
                    "status":    event["status"],
                    "message":   event["message"],
                    "timestamp": event["timestamp"],
                }
                yield f"data: {json.dumps(payload)}\n\n"

            job = get_job(job_id)
            if job and job["status"] in {"completed", "failed"}:
                final = {"type": "job_done", "status": job["status"]}
                if job.get("analysis_id"):
                    final["analysis_id"] = job["analysis_id"]
                if job.get("error"):
                    final["error"] = job["error"]
                yield f"data: {json.dumps(final)}\n\n"
                break

            await asyncio.sleep(1)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control":               "no-cache",
            "X-Accel-Buffering":           "no",
            "Access-Control-Allow-Origin": "*",
        },
    )


# ── Job & History endpoints ───────────────────────────────────────────────────

@app.get("/jobs/{job_id}")
async def get_job_status(job_id: str):
    result = get_job_result(job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return result


@app.get("/analyses")
async def list_all_analyses(limit: int = 20):
    return {"analyses": list_analyses(limit=limit)}


@app.get("/analyses/{analysis_id}")
async def get_analysis_by_id(analysis_id: str):
    record = get_analysis(analysis_id)
    if not record:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return record


@app.get("/jobs")
async def list_all_jobs(limit: int = 20):
    """Fetch all jobs with their statuses."""
    from database import list_jobs

    jobs = list_jobs(limit=limit)
    if not jobs:
        return {"jobs": []}

    formatted_jobs = []
    for job in jobs:
        formatted_jobs.append({
            "job_id": job["job_id"],
            "filename": job["filename"],
            "status": job["status"],
            "created_at": job["created_at"],
            "updated_at": job["updated_at"],
            "analysis_id": job.get("analysis_id"),
            "error": job.get("error"),
        })

    return JSONResponse(content={"jobs": formatted_jobs}, headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0", "Pragma": "no-cache"})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)