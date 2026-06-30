CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS pages (
    id          BIGSERIAL PRIMARY KEY,
    command     TEXT NOT NULL,
    platform    TEXT NOT NULL,
    locale      TEXT NOT NULL,
    url         TEXT,
    content     TEXT NOT NULL,
    embed_text  TEXT NOT NULL,
    embedding   vector(1024) NOT NULL,
    tsv         tsvector,
    updated_at  TIMESTAMPTZ DEFAULT now(),
    UNIQUE (command, platform, locale)
);

CREATE INDEX IF NOT EXISTS pages_embedding_idx ON pages
    USING hnsw (embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS pages_tsv_idx ON pages USING gin (tsv);

CREATE INDEX IF NOT EXISTS pages_platform_locale_idx ON pages (platform, locale);
