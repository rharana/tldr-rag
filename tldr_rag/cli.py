"""Command-line interface: `tldr-rag {init,index,query}`."""

from __future__ import annotations

import argparse
import json
import sys

from . import config


def _cmd_init(args: argparse.Namespace) -> int:
    from . import db

    db.init_schema(config.DATABASE_URL)
    print("Schema initialised.")
    return 0


def _cmd_index(args: argparse.Namespace) -> int:
    from . import db
    from .embeddings import Embedder
    from .ingest import ingest

    conn = db.connect(config.DATABASE_URL)
    print(f"Loading embedding model ({config.EMBED_MODEL})...", file=sys.stderr)
    embedder = Embedder(config.EMBED_MODEL)
    total = ingest(
        conn,
        args.tldr_path,
        embedder,
        locales=args.locale,
        platforms=args.platform,
        progress=lambda n: print(f"  indexed {n} pages...", file=sys.stderr),
    )
    print(f"Done. Indexed {total} pages.")
    return 0


def _cmd_query(args: argparse.Namespace) -> int:
    from . import db
    from .embeddings import Embedder
    from .retrieve import search

    conn = db.connect(config.DATABASE_URL)
    embedder = Embedder(config.EMBED_MODEL)
    q_embedding = embedder.encode_one(args.text)
    results = search(
        conn,
        q_embedding,
        args.text,
        k=args.k,
        platform=args.platform,
        locale=args.locale,
    )

    if args.json:
        print(json.dumps([r.as_dict() for r in results], ensure_ascii=False, indent=2))
        return 0

    if not results:
        print("No matches.")
        return 0

    for i, r in enumerate(results, 1):
        print(f"{i}. {r.command} ({r.platform})  score {r.score:.3f}  {r.url or ''}")

    if args.answer:
        from .answer import synthesize

        print("\n" + "-" * 60)
        print(synthesize(args.text, results))

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tldr-rag",
        description="Semantic + cross-lingual retrieval over tldr-pages.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="create the database schema")
    p_init.set_defaults(func=_cmd_init)

    p_index = sub.add_parser("index", help="parse + embed + store the pages")
    p_index.add_argument("--tldr-path", required=True, help="path to a tldr-pages/tldr checkout")
    p_index.add_argument("--locale", nargs="+", help="limit to these locales (e.g. en es)")
    p_index.add_argument(
        "--platform", nargs="+", help="limit to these platforms (e.g. common linux)"
    )
    p_index.set_defaults(func=_cmd_index)

    p_query = sub.add_parser("query", help="search the index")
    p_query.add_argument("text", help="natural-language query")
    p_query.add_argument("--k", type=int, default=5, help="number of results")
    p_query.add_argument("--platform", help="filter by platform")
    p_query.add_argument("--locale", help="filter by locale")
    p_query.add_argument("--json", action="store_true", help="machine-readable output")
    p_query.add_argument(
        "--answer",
        action="store_true",
        help="one-shot answer synthesis with Claude (needs ANTHROPIC_API_KEY)",
    )
    p_query.set_defaults(func=_cmd_query)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
