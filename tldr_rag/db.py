"""PostgreSQL and pgvector access layer."""

from __future__ import annotations

import re
from importlib import resources

import psycopg
from pgvector.psycopg import register_vector

from . import config

_UPSERT_SQL = """
INSERT INTO pages
    (command, platform, locale, url, content, embed_text, embedding, tsv, updated_at)
VALUES
    (%(command)s, %(platform)s, %(locale)s, %(url)s, %(content)s, %(embed_text)s,
     %(embedding)s, to_tsvector('simple', %(embed_text)s), now())
ON CONFLICT (command, platform, locale) DO UPDATE SET
    url        = EXCLUDED.url,
    content    = EXCLUDED.content,
    embed_text = EXCLUDED.embed_text,
    embedding  = EXCLUDED.embedding,
    tsv        = EXCLUDED.tsv,
    updated_at = now();
"""


def schema_sql() -> str:
    """Return the schema DDL with the vector dimension set to ``EMBED_DIM``.

    The ``vector(N)`` column declared in ``schema.sql`` is rewritten so the
    stored dimension always follows the configured embedding model.
    """
    raw = resources.files("tldr_rag").joinpath("schema.sql").read_text(encoding="utf-8")
    return re.sub(r"vector\(\d+\)", f"vector({config.EMBED_DIM})", raw)


def init_schema(dsn: str | None = None) -> None:
    """Create the extension, table and indexes (idempotent)."""
    with psycopg.connect(dsn or config.DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute(schema_sql())
        conn.commit()


def connect(dsn: str | None = None, register: bool = True) -> psycopg.Connection:
    """Open a connection and register the pgvector type adapters."""
    conn = psycopg.connect(dsn or config.DATABASE_URL)
    if register:
        register_vector(conn)
    return conn


def upsert_pages(conn: psycopg.Connection, pages_with_embeddings) -> int:
    """Upsert ``(Page, embedding)`` pairs; return the number of rows written."""
    rows = [
        {
            "command": page.command,
            "platform": page.platform,
            "locale": page.locale,
            "url": page.url,
            "content": page.raw,
            "embed_text": page.embed_text,
            "embedding": emb,
        }
        for page, emb in pages_with_embeddings
    ]
    if not rows:
        return 0
    with conn.cursor() as cur:
        cur.executemany(_UPSERT_SQL, rows)
    conn.commit()
    return len(rows)


def delete_page(conn: psycopg.Connection, command: str, platform: str, locale: str) -> None:
    """Delete a single page identified by ``(command, platform, locale)``."""
    with conn.cursor() as cur:
        cur.execute(
            "DELETE FROM pages WHERE command=%s AND platform=%s AND locale=%s",
            (command, platform, locale),
        )
    conn.commit()
