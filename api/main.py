import os

import psycopg2
import redis
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="DataPulse API")

# Host names ke defaults Docker Compose ke service names hain
r = redis.Redis(host=os.getenv("REDIS_HOST", "redis"), port=6379, decode_responses=True)


def get_db():
    # Password ka default NAHI hai, aur yeh jaan boojh kar hai:
    # agar env mein na mile to app KeyError de kar band ho jaye
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "postgres"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=open(os.environ["POSTGRES_PASSWORD_FILE"]).read().strip(),
    )


class Event(BaseModel):
    site: str
    page: str
    event_type: str = "pageview"


@app.get("/health")
def health():
    try:
        r.ping()
        get_db().close()
    except Exception:
        raise HTTPException(status_code=503, detail="dependency down")
    return {"status": "ok"}


@app.post("/events", status_code=202)
def ingest(event: Event):
    r.rpush("events", event.model_dump_json())
    return {"queued": True}


@app.get("/stats")
def stats():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM events")
            total = cur.fetchone()[0]
    finally:
        conn.close()
    return {"total_events": total}
