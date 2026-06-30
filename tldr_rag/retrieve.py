"""Hybrid retrieval: vector similarity and full-text search fused with RRF.

Reciprocal Rank Fusion combines the two rankings as
``score = sum(1 / (RRF_K + rank))``. ``RRF_K = 60`` is the common, robust
default and needs no score normalisation between the rankers.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

RRF_K = 60
_CANDIDATES = 50

_SEARCH_SQL = f"""
WITH semantic AS (
    SELECT id, ROW_NUMBER() OVER (ORDER BY embedding <=> %(q_embedding)s) AS rank
    FROM pages
    WHERE (%(platform)s::text IS NULL OR platform IN ('common', %(platform)s::text))
      AND (%(locale)s::text   IS NULL OR locale = %(locale)s::text)
    ORDER BY embedding <=> %(q_embedding)s
    LIMIT {_CANDIDATES}
),
lexical AS (
    SELECT id, ROW_NUMBER() OVER (
        ORDER BY ts_rank(tsv, plainto_tsquery('simple', %(q_text)s)) DESC) AS rank
    FROM pages
    WHERE tsv @@ plainto_tsquery('simple', %(q_text)s)
      AND (%(platform)s IS NULL OR platform IN ('common', %(platform)s))
      AND (%(locale)s   IS NULL OR locale = %(locale)s)
    LIMIT {_CANDIDATES}
)
SELECT p.command, p.platform, p.locale, p.url, p.content,
       COALESCE(1.0/({RRF_K} + s.rank), 0) + COALESCE(1.0/({RRF_K} + l.rank), 0) AS score
FROM pages p
LEFT JOIN semantic s ON s.id = p.id
LEFT JOIN lexical  l ON l.id = p.id
WHERE s.id IS NOT NULL OR l.id IS NOT NULL
ORDER BY score DESC
LIMIT %(k)s;
"""


@dataclass
class Result:
    command: str
    platform: str
    locale: str
    url: str | None
    content: str
    score: float

    def as_dict(self) -> dict:
        return asdict(self)


def search(
    conn,
    query_embedding,
    query_text: str,
    k: int = 5,
    platform: str | None = None,
    locale: str | None = None,
) -> list[Result]:
    """Run the hybrid query and return the fused top-``k`` results."""
    params = {
        "q_embedding": query_embedding,
        "q_text": query_text,
        "platform": platform,
        "locale": locale,
        "k": k,
    }
    with conn.cursor() as cur:
        cur.execute(_SEARCH_SQL, params)
        rows = cur.fetchall()
    return [
        Result(command=c, platform=p, locale=loc, url=u, content=ct, score=float(sc))
        for (c, p, loc, u, ct, sc) in rows
    ]
