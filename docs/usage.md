# Usage

## Installation

### 1. PostgreSQL + pgvector

The repository ships a ready-to-use service:

```sh
docker compose up -d
```

This starts PostgreSQL 16 with the `pgvector` extension on `localhost:5433`,
with database `tldr_rag` and user/password `tldr`/`tldr`. To use an existing
PostgreSQL instance instead, install the `pgvector` extension there and point
`DATABASE_URL` at it.

### 2. The tool

```sh
python -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e .              # add ".[answer]" for the optional --answer flag
```

### 3. Configuration

Copy `.env.example` to `.env` and adjust, or export the variables directly:

```sh
export DATABASE_URL=postgresql://tldr:tldr@localhost:5433/tldr_rag
```

## Commands

### `tldr-rag init`

Create the extension, table and indexes. Idempotent — safe to run repeatedly.

```sh
tldr-rag init
```

### `tldr-rag index`

Parse, embed and store the pages from a `tldr-pages/tldr` checkout.

```sh
tldr-rag index --tldr-path /path/to/tldr
tldr-rag index --tldr-path /path/to/tldr --locale en es --platform common linux
```

| Option | Description |
|---|---|
| `--tldr-path` | Path to a `tldr-pages/tldr` checkout (required) |
| `--locale` | Limit to one or more locales (e.g. `en es`) |
| `--platform` | Limit to one or more platforms (e.g. `common linux`) |

Indexing is incremental at the row level: pages are upserted by
`(command, platform, locale)`, so re-running `index` after a `git pull` updates
only what changed.

### `tldr-rag query`

Search the index and print the top results.

```sh
tldr-rag query "compress a folder into a gz archive"
tldr-rag query "list files" --platform linux --locale en --k 5
tldr-rag query "compress a folder" --json
tldr-rag query "compress a folder into a gz archive" --answer
```

| Option | Description |
|---|---|
| `--k` | Number of results (default 5) |
| `--platform` | Filter by platform |
| `--locale` | Filter by locale |
| `--json` | Machine-readable output |
| `--answer` | One-shot answer synthesis with Claude (needs `ANTHROPIC_API_KEY`) |

Common pages are always included alongside platform-specific results when a
`--platform` filter is given.
