"""
database.py — MongoDB-backed storage for analysis results, job tracking, and agent events.
"""

import os
import uuid
from datetime import datetime
from typing import Optional

from pymongo import MongoClient, DESCENDING
from pymongo.collection import Collection

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB  = os.getenv("MONGO_DB", "financial_analyzer")

_client: Optional[MongoClient] = None


def get_db():
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI)
    return _client[MONGO_DB]


def get_analyses_col() -> Collection:
    return get_db()["analyses"]


def get_jobs_col() -> Collection:
    return get_db()["jobs"]


def get_events_col() -> Collection:
    return get_db()["agent_events"]


def init_db():
    """Create indexes on startup."""
    get_analyses_col().create_index([("created_at", DESCENDING)])
    get_jobs_col().create_index("job_id", unique=True)
    get_jobs_col().create_index([("created_at", DESCENDING)])
    get_events_col().create_index("job_id")
    get_events_col().create_index([("job_id", 1), ("timestamp", 1)])
    print(f"✅ MongoDB connected: {MONGO_URI} / db={MONGO_DB}")


# ── Analysis CRUD ─────────────────────────────────────────────────────────────

def save_analysis(file_id: str, filename: str, query: str, result: str) -> str:
    analysis_id = str(uuid.uuid4())
    now = datetime.utcnow()
    get_analyses_col().insert_one({
        "_id":        analysis_id,
        "file_id":    file_id,
        "filename":   filename,
        "query":      query,
        "result":     result,
        "created_at": now,
    })
    return analysis_id


def get_analysis(analysis_id: str) -> Optional[dict]:
    doc = get_analyses_col().find_one({"_id": analysis_id})
    return _serialize(doc) if doc else None


def list_analyses(limit: int = 20) -> list:
    cursor = get_analyses_col().find().sort("created_at", DESCENDING).limit(limit)
    return [_serialize(doc) for doc in cursor]


# ── Job tracking ──────────────────────────────────────────────────────────────

def create_job(job_id: str, filename: str, query: str):
    now = datetime.utcnow()
    get_jobs_col().insert_one({
        "job_id":      job_id,
        "status":      "queued",
        "filename":    filename,
        "query":       query,
        "analysis_id": None,
        "error":       None,
        "created_at":  now,
        "updated_at":  now,
    })


def update_job(job_id: str, status: str, analysis_id: str = None, error: str = None):
    now = datetime.utcnow()
    get_jobs_col().update_one(
        {"job_id": job_id},
        {"$set": {
            "status":      status,
            "analysis_id": analysis_id,
            "error":       error,
            "updated_at":  now,
        }}
    )


def get_job(job_id: str) -> Optional[dict]:
    doc = get_jobs_col().find_one({"job_id": job_id})
    return _serialize(doc) if doc else None


def list_jobs(limit: int = 20) -> list:
    """Fetch a list of jobs from the database, sorted by creation date."""
    cursor = get_jobs_col().find().sort("created_at", DESCENDING).limit(limit)
    return [_serialize(doc) for doc in cursor]


# ── Agent Events (for SSE streaming) ─────────────────────────────────────────

def push_agent_event(job_id: str, agent: str, status: str, message: str):
    """Write an agent progress event to MongoDB."""
    get_events_col().insert_one({
        "job_id":    job_id,
        "agent":     agent,
        "status":    status,   # "started" | "completed" | "error"
        "message":   message,
        "timestamp": datetime.utcnow(),
    })


def get_agent_events(job_id: str, after_timestamp: datetime = None) -> list:
    """Fetch agent events for a job, optionally only those after a given timestamp."""
    query = {"job_id": job_id}
    if after_timestamp:
        query["timestamp"] = {"$gt": after_timestamp}
    cursor = get_events_col().find(query).sort("timestamp", 1)
    return [_serialize(doc) for doc in cursor]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _serialize(doc: dict) -> dict:
    doc = dict(doc)
    if "_id" in doc:
        doc["id"] = str(doc.pop("_id"))
    for key, val in doc.items():
        if isinstance(val, datetime):
            doc[key] = val.isoformat()
    return doc