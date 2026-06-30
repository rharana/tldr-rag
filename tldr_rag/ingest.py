"""Ingestion pipeline: walk a tldr-pages checkout, parse, embed and upsert."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from pathlib import Path

from . import db
from .embeddings import Embedder
from .parser import parse_page


def iter_page_files(
    root: Path,
    locales: Iterable[str] | None = None,
    platforms: Iterable[str] | None = None,
) -> Iterator[Path]:
    """Yield page Markdown files under ``root`` (a tldr-pages checkout).

    ``pages.en`` is skipped because it is a symlink to ``pages`` and would
    otherwise yield duplicate English rows. When given, ``locales`` and
    ``platforms`` restrict the walk to those directories.
    """
    root = Path(root)
    locales = set(locales) if locales else None
    platforms = set(platforms) if platforms else None

    for pages_dir in sorted(root.glob("pages*")):
        if not pages_dir.is_dir():
            continue
        if pages_dir.name == "pages.en":
            continue
        locale = "en" if pages_dir.name == "pages" else pages_dir.name[len("pages.") :]
        if locales and locale not in locales:
            continue
        for md in sorted(pages_dir.glob("*/*.md")):
            if platforms and md.parent.name not in platforms:
                continue
            yield md


def ingest(
    conn,
    root: Path,
    embedder: Embedder,
    locales: Iterable[str] | None = None,
    platforms: Iterable[str] | None = None,
    batch_size: int = 128,
    progress=lambda n: None,
) -> int:
    """Parse, embed and upsert pages in batches; return the number written."""
    total = 0
    batch = []
    for md in iter_page_files(root, locales, platforms):
        batch.append(parse_page(md, root))
        if len(batch) >= batch_size:
            total += _flush(conn, batch, embedder)
            progress(total)
            batch = []
    if batch:
        total += _flush(conn, batch, embedder)
        progress(total)
    return total


def _flush(conn, pages, embedder: Embedder) -> int:
    embeddings = embedder.encode([p.embed_text for p in pages])
    return db.upsert_pages(conn, zip(pages, embeddings))
