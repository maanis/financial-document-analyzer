"""
worker.py — Celery worker for async financial analysis jobs.
Works on Windows, Linux, and Mac.

Start worker with:
    celery -A worker worker --loglevel=info --pool=solo
"""

import os
import uuid
from dotenv import load_dotenv
load_dotenv()

from celery import Celery
from database import create_job, update_job, get_job, save_analysis, push_agent_event

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

celery_app = Celery(
    "financial_analyzer",
    broker=REDIS_URL,
    backend=REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    worker_pool="solo",  # solo pool = Windows compatible, no forking
)

# Agent metadata — order and display info for the frontend
AGENTS = [
    {"key": "verifier",           "name": "Document Verifier",    "role": "Checking document structure & validity"},
    {"key": "financial_analyst",  "name": "Financial Analyst",    "role": "Extracting key metrics & trends"},
    {"key": "investment_advisor", "name": "Investment Advisor",   "role": "Generating investment insights"},
    {"key": "risk_assessor",      "name": "Risk Assessor",        "role": "Identifying and rating risk factors"},
]


@celery_app.task(name="worker.run_analysis_job", bind=True)
def run_analysis_job(self, query: str, file_path: str, file_id: str, filename: str, job_id: str):
    """
    Celery task that runs the CrewAI crew.
    Writes agent events to MongoDB at each task boundary via task_callback.
    """
    import sys
    import os
    sys.path.insert(0, os.path.dirname(__file__))

    from crewai import Crew, Process
    from agents import financial_analyst, verifier, investment_advisor, risk_assessor
    from task import verification, analyze_financial_document, investment_analysis, risk_assessment

    try:
        update_job(job_id, status="processing")

        task_tracker = {"index": 0}

        def task_callback(task_output):
            idx = task_tracker["index"]
            if idx < len(AGENTS):
                agent_info = AGENTS[idx]
                push_agent_event(
                    job_id=job_id,
                    agent=agent_info["key"],
                    status="completed",
                    message=str(task_output)[:500],
                )
                task_tracker["index"] += 1
                if task_tracker["index"] < len(AGENTS):
                    next_agent = AGENTS[task_tracker["index"]]
                    push_agent_event(
                        job_id=job_id,
                        agent=next_agent["key"],
                        status="started",
                        message=f"{next_agent['name']} is now working...",
                    )

        # Push first "started" event before crew runs
        push_agent_event(
            job_id=job_id,
            agent=AGENTS[0]["key"],
            status="started",
            message=f"{AGENTS[0]['name']} is now working...",
        )

        crew = Crew(
            agents=[verifier, financial_analyst, investment_advisor, risk_assessor],
            tasks=[verification, analyze_financial_document, investment_analysis, risk_assessment],
            process=Process.sequential,
            verbose=True,
            task_callback=task_callback,
        )

        result = crew.kickoff(inputs={"query": query, "file_path": file_path})
        result_str = str(result)

        analysis_id = save_analysis(
            file_id=file_id,
            filename=filename,
            query=query,
            result=result_str,
        )

        update_job(job_id, status="completed", analysis_id=analysis_id)
        return analysis_id

    except Exception as e:
        error_msg = str(e)
        # Provide user-friendly error messages
        if "APIConnectionError" in error_msg or "404" in error_msg:
            user_error = "AI service is currently unavailable. Please try again later."
        elif "rate limit" in error_msg.lower():
            user_error = "AI service rate limit exceeded. Please wait a moment and try again."
        elif "timeout" in error_msg.lower():
            user_error = "Request timed out. Please try again."
        else:
            user_error = "An unexpected error occurred during analysis. Please try again."

        # Mark the current agent as failed
        current_agent_idx = task_tracker["index"]
        if current_agent_idx < len(AGENTS):
            push_agent_event(
                job_id=job_id,
                agent=AGENTS[current_agent_idx]["key"],
                status="error",
                message=user_error,
            )

        update_job(job_id, status="failed", error=user_error)
        return user_error  # Ensure the task does not crash

    finally:
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass


def enqueue_analysis(query: str, file_path: str, file_id: str, filename: str, job_id: str):
    """Enqueue a financial analysis job via Celery."""
    run_analysis_job.apply_async(
        args=[query, file_path, file_id, filename, job_id],
        task_id=job_id,
    )


def get_job_result(job_id: str):
    db_job = get_job(job_id)
    if not db_job:
        return None

    response = {
        "job_id":     job_id,
        "status":     db_job["status"],
        "created_at": db_job["created_at"],
        "updated_at": db_job["updated_at"],
    }

    if db_job["status"] == "completed" and db_job.get("analysis_id"):
        from database import get_analysis
        analysis = get_analysis(db_job["analysis_id"])
        if analysis:
            response["analysis_id"] = db_job["analysis_id"]
            response["result"]      = analysis["result"]
            response["query"]       = analysis["query"]

    if db_job["status"] == "failed" and db_job.get("error"):
        response["error"] = db_job["error"]

    return response