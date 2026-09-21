CREATE TABLE IF NOT EXISTS events (
    id         SERIAL PRIMARY KEY,
    site       TEXT NOT NULL,
    page       TEXT NOT NULL,
    event_type TEXT NOT NULL DEFAULT 'pageview',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
