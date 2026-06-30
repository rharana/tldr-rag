"""Local multilingual embeddings via ``sentence-transformers``."""

from __future__ import annotations

from . import config


class Embedder:
    """Wrap a ``sentence-transformers`` model and return normalised vectors.

    The default model, ``BAAI/bge-m3``, produces 1024-dimensional vectors and
    works across all tldr locales, which enables cross-lingual retrieval. The
    model is loaded lazily on construction so that importing the package (for
    example to print ``--help``) does not pay the heavy import cost.
    """

    def __init__(self, model_name: str | None = None, device: str | None = None):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name or config.EMBED_MODEL, device=device)

    def encode(self, texts, batch_size: int = 64):
        """Embed an iterable of strings and return an ``(n, dim)`` array."""
        return self.model.encode(
            list(texts),
            batch_size=batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )

    def encode_one(self, text: str):
        """Embed a single string and return its vector."""
        return self.encode([text])[0]
