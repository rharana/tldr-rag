"""Runtime configuration.

Every setting can be overridden through an environment variable:

- ``DATABASE_URL`` — PostgreSQL connection string (DSN).
- ``TLDR_RAG_EMBED_MODEL`` — ``sentence-transformers`` model used for embeddings.
- ``TLDR_RAG_EMBED_DIM`` — output dimension of the embedding model; it must match
  the ``vector(N)`` column created from ``schema.sql``.
- ``TLDR_RAG_ANSWER_MODEL`` — Claude model used by the optional ``--answer`` flag.
"""

from __future__ import annotations

import os

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql:///tldr_rag")
EMBED_MODEL = os.environ.get("TLDR_RAG_EMBED_MODEL", "BAAI/bge-m3")
EMBED_DIM = int(os.environ.get("TLDR_RAG_EMBED_DIM", "1024"))
ANSWER_MODEL = os.environ.get("TLDR_RAG_ANSWER_MODEL", "claude-haiku-4-5")
