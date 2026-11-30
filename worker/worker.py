import json
import os
import time

import psycopg2
import redis

REQUIRED_FIELDS = ("site", "page", "event_type")


def connect_db():
    # Postgres may still be starting; retry instead of crashing.
    while True:
        try:
            conn = psycopg2.connect(
                host=os.getenv("POSTGRES_HOST", "postgres"),
                dbname=os.environ["POSTGRES_DB"],
                user=os.environ["POSTGRES_USER"],
                password=open(os.environ["POSTGRES_PASSWORD_FILE"]).read().strip(),
            )
            conn.autocommit = True
            return conn
        except psycopg2.OperationalError:
            print("Database not ready, retrying in 3s", flush=True)
            time.sleep(3)


def parse_event(raw):
    """Return a valid event dict, or None if the payload is malformed."""
    try:
        event = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(event, dict) or not all(isinstance(event.get(f), str) for f in REQUIRED_FIELDS):
        return None
    return event


def main():
    r = redis.Redis(host=os.getenv("REDIS_HOST", "redis"), port=6379, decode_responses=True)
    conn = connect_db()
    print("Worker started", flush=True)

    while True:
        item = r.blpop("events", timeout=5)  # wait up to 5s when the queue is empty
        if item is None:
            continue

        event = parse_event(item[1])
        if event is None:
            # Park bad payloads instead of crashing the worker.
            r.rpush("events:dead", item[1])
            print("Skipped malformed event", flush=True)
            continue

        try:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO events (site, page, event_type) VALUES (%s, %s, %s)",
                    (event["site"], event["page"], event["event_type"]),
                )
        except (psycopg2.OperationalError, psycopg2.InterfaceError):
            # Connection dropped: put the event back and reconnect.
            r.lpush("events", item[1])
            conn = connect_db()
            continue

        print(f"Saved: {event['site']}{event['page']}", flush=True)


if __name__ == "__main__":
    main()
