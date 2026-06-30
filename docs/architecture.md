# Architecture

`tldr-rag` is a two-phase pipeline: an offline indexing phase and an online
query phase.

```
pages*/*.md ──▶ parse ──▶ embed ──▶ PostgreSQL + pgvector ──▶ hybrid query ──▶ top-k
                                     (vector + tsvector)                       [--answer]
```

1. **Index (offline):** parse each page, embed its natural-language text and
   upsert it into PostgreSQL.
2. **Query (online):** embed the query, run a hybrid vector + full-text search,
   return the top-k pages, and optionally synthesise a single grounded answer.

## Corpus

The tldr corpus is small by RAG standards (tens of thousands of short pages),
so the whole collection fits comfortably in a single PostgreSQL table and no
chunking is required: one page is one document.

Each page lives at `pages[.<locale>]/<platform>/<command>.md` and follows the
tldr format:

```markdown
# tar

> Archiving utility.
> More information: <https://www.gnu.org/software/tar/manual/tar.html>.

- [c]reate an archive and write it to a [f]ile:

`tar cf {{path/to/target.tar}} {{path/to/file1 path/to/file2 ...}}`
```

The parser extracts the title, the description (excluding the *More information*
line), the source URL, and the example description/command pairs. The locale,
platform and command are derived from the file path.

## Embedding text

Only the natural-language parts of a page are embedded:

```
<command> (<platform>)
<description>
<example description 1>
<example description 2>
...
```

The literal command strings (with `{{placeholders}}`) carry little semantic
signal and are recovered anyway because the full original Markdown is stored
alongside the vector in the same row.

## Embeddings

Embeddings come from a local `sentence-transformers` model. The default,
`BAAI/bge-m3`, produces 1024-dimensional L2-normalised vectors and is
multilingual, which is what makes cross-lingual retrieval possible: a query in
one language lands near pages written in another. Running the model locally
keeps the core of the tool free and offline.

> Note: Claude does not provide an embeddings API; the vectors must come from a
> dedicated embedding model such as the one used here.

## Schema

```sql
CREATE TABLE pages (
    id          BIGSERIAL PRIMARY KEY,
    command     TEXT NOT NULL,
    platform    TEXT NOT NULL,
    locale      TEXT NOT NULL,
    url         TEXT,
    content     TEXT NOT NULL,          -- full original Markdown, returned as-is
    embed_text  TEXT NOT NULL,          -- the text actually embedded
    embedding   vector(1024) NOT NULL,
    tsv         tsvector,
    updated_at  TIMESTAMPTZ DEFAULT now(),
    UNIQUE (command, platform, locale)
);
```

- An **HNSW** index on `embedding` (cosine distance) serves the vector search.
- A **GIN** index on `tsv` serves the full-text search.
- The `UNIQUE (command, platform, locale)` constraint makes indexing an
  idempotent upsert, so re-indexing only updates changed rows.

The `vector(N)` dimension is rewritten at schema-creation time to follow the
configured embedding model, so changing the model and `TLDR_RAG_EMBED_DIM` keeps
the column in sync.

## Hybrid retrieval

Pure vector search is ideal for natural language and cross-lingual queries, but
command names are inherently lexical — someone typing `tar` wants `tar`. The
retriever therefore runs two rankers and fuses them with **Reciprocal Rank
Fusion** (RRF):

```
score = sum over rankers of 1 / (K + rank),  K = 60
```

RRF needs no score normalisation between the rankers and is robust with the
standard constant `K = 60`. Each ranker contributes its top candidates; the
fused score orders the final results. Optional `--platform` and `--locale`
filters are applied inside both rankers, and `common` pages are always included
alongside platform-specific ones.

## Optional answer synthesis

`tldr-rag query --answer` makes a single, stateless call to Claude that is
grounded in the retrieved pages and asked to cite the command(s) it used. It is
deliberately one-shot — there is no conversation state — and is the only part of
the tool that can incur a cost. The retrieval core works fully without it.
