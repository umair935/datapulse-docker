import json
import os
import time

import psycopg2
import redis


def connect_db():
    # DB abhi tayyar na ho to crash hone ke bajaye dobara koshish karo
    while True:
        try:
            return psycopg2.connect(
                host=os.getenv("POSTGRES_HOST", "postgres"),
                dbname=os.environ["POSTGRES_DB"],
                user=os.environ["POSTGRES_USER"],
                password=open(os.environ["POSTGRES_PASSWORD_FILE"]).read().strip(),
            )
        except psycopg2.OperationalError:
            print("DB abhi ready nahi, 3 second baad dobara...", flush=True)
            time.sleep(3)


def main():
    r = redis.Redis(host=os.getenv("REDIS_HOST", "redis"), port=6379, decode_responses=True)
    conn = connect_db()
    conn.autocommit = True
    print("Worker start ho gaya", flush=True)

    while True:
        item = r.blpop("events", timeout=5)  # queue khali ho to 5 sec intezar
        if item is None:
            continue
        event = json.loads(item[1])
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO events (site, page, event_type) VALUES (%s, %s, %s)",
                (event["site"], event["page"], event["event_type"]),
            )
        print(f"Saved: {event['site']}{event['page']}", flush=True)


if __name__ == "__main__":
    main()
