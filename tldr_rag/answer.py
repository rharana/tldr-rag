"""Optional one-shot answer synthesis with Claude.

A single, stateless ``messages.create`` call that grounds the answer in the
retrieved pages. Enabled only through ``tldr-rag query --answer``; this is not a
chatbot and keeps no conversation state.
"""

from __future__ import annotations

from . import config

_SYSTEM = (
    "You answer command-line questions using ONLY the provided tldr pages. "
    "Reply with the single most relevant command and a concrete example, then "
    "name the command(s) you used as the source. If nothing fits, say so plainly."
)


def synthesize(query: str, results, model: str | None = None, max_pages: int = 4) -> str:
    """Synthesise a grounded answer from the top retrieved pages."""
    import anthropic

    client = anthropic.Anthropic()
    context = "\n\n---\n\n".join(
        f"# {r.command} ({r.platform})\n{r.content}" for r in results[:max_pages]
    )
    message = client.messages.create(
        model=model or config.ANSWER_MODEL,
        max_tokens=512,
        system=_SYSTEM,
        messages=[
            {
                "role": "user",
                "content": f"Question: {query}\n\ntldr pages:\n\n{context}",
            }
        ],
    )
    return "".join(block.text for block in message.content if block.type == "text")
