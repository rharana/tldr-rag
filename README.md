# tldr-rag

Semantic and cross-lingual retrieval over [tldr-pages](https://github.com/tldr-pages/tldr).

`tldr-rag` parses the community help pages from the `tldr-pages/tldr` content
repository, embeds them with a local multilingual model, stores them in
**PostgreSQL + pgvector**, and answers natural-language queries — including
queries written in a different language than the indexed page. It is a small,
self-contained command-line tool: retrieval is the product, and answer
synthesis with an LLM is an optional, one-shot flag rather than a chatbot.

## Highlights

- **Local and free core.** Ingestion, embedding, storage and retrieval run
  entirely on your machine with no paid service.
- **Cross-lingual.** A query in one language retrieves pages indexed in another
  (for example a Spanish query returning English pages).
- **Hybrid search.** Vector similarity and PostgreSQL full-text search are fused
  with Reciprocal Rank Fusion, so both natural-language intent and exact command
  names are matched.
- **Derived, never destructive.** It consumes the content repository as input
  and produces a vector index; it never modifies the pages.

## Requirements

- Python 3.10+
- PostgreSQL 14+ with the [`pgvector`](https://github.com/pgvector/pgvector)
  extension (a ready-to-use service is provided in `docker-compose.yml`)
- A local clone of [`tldr-pages/tldr`](https://github.com/tldr-pages/tldr)

## Quickstart

```sh
# 1. Start PostgreSQL + pgvector
docker compose up -d

# 2. Create a virtual environment and install the tool
python -m venv .venv && . .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e .

# 3. Configure the connection (see .env.example)
export DATABASE_URL=postgresql://tldr:tldr@localhost:5433/tldr_rag

# 4. Create the schema and index a tldr-pages checkout
tldr-rag init
tldr-rag index --tldr-path /path/to/tldr

# 5. Query
tldr-rag query "compress a folder into a gz archive"
```

The first run downloads the embedding model (`BAAI/bge-m3`, ~2 GB) from Hugging
Face; afterwards everything runs locally and offline.

## Usage

```sh
# Retrieval only (100% local) — top-k relevant pages
tldr-rag query "list files" --platform linux --locale en --k 5

# Cross-lingual: a Spanish query over the English pages
tldr-rag query "ejecutar un archivo java"

# Machine-readable output for scripting
tldr-rag query "compress a folder" --json

# Optional one-shot answer synthesis with Claude (needs ANTHROPIC_API_KEY)
pip install -e ".[answer]"
tldr-rag query "compress a folder into a gz archive" --answer
```

The full command reference lives in [docs/usage.md](docs/usage.md).

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `postgresql:///tldr_rag` | PostgreSQL DSN |
| `TLDR_RAG_EMBED_MODEL` | `BAAI/bge-m3` | sentence-transformers model |
| `TLDR_RAG_EMBED_DIM` | `1024` | embedding dimension (matches the model) |
| `TLDR_RAG_ANSWER_MODEL` | `claude-haiku-4-5` | Claude model for `--answer` |
| `ANTHROPIC_API_KEY` | — | only required for `--answer` |

## Documentation

- [docs/usage.md](docs/usage.md) — installation and command reference
- [docs/architecture.md](docs/architecture.md) — design, schema and retrieval model
- [CONTRIBUTING.md](CONTRIBUTING.md) — development setup and conventions

## License

[MIT](LICENSE). The tldr pages themselves are licensed CC-BY-SA by the
tldr-pages project; each retrieved result carries its source URL.
