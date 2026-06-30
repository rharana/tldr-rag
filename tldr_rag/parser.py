"""Parse a tldr Markdown page into a structured ``Page``.

The tldr page format (see tldr-pages/tldr CONTRIBUTING.md):

    # command

    > Description line.
    > More information: <https://example.com>.

    - Example description:

    `command {{placeholder}}`

The file path encodes the rest: ``pages[.<locale>]/<platform>/<command>.md``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

MORE_INFO_PREFIX = "More information:"
_URL_RE = re.compile(r"<(.+?)>")


@dataclass
class Example:
    description: str
    command: str


@dataclass
class Page:
    command: str
    platform: str
    locale: str
    title: str
    description: str
    url: str | None
    examples: list[Example]
    raw: str

    @property
    def embed_text(self) -> str:
        """Natural-language text fed to the embedder.

        Title + description + the *descriptions* of each example. The literal
        commands (with ``{{placeholders}}``) carry little semantic signal and
        are recovered anyway since they live in the same row's ``content``.
        """
        parts = [f"{self.command} ({self.platform})"]
        if self.description:
            parts.append(self.description)
        parts.extend(e.description for e in self.examples)
        return "\n".join(parts)


def parse_path(path: Path, root: Path) -> tuple[str, str, str]:
    """Return ``(locale, platform, command)`` from a page path."""
    parts = Path(path).resolve().relative_to(Path(root).resolve()).parts
    pages_folder = parts[0]
    locale = "en" if pages_folder == "pages" else pages_folder[len("pages.") :]
    platform = parts[1]
    command = Path(parts[-1]).stem
    return locale, platform, command


def parse_content(text: str) -> tuple[str, str, str | None, list[Example]]:
    """Return ``(title, description, url, examples)`` from page Markdown."""
    title = ""
    desc_lines: list[str] = []
    url: str | None = None
    examples: list[Example] = []
    pending: str | None = None

    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("# "):
            title = s[2:].strip()
        elif s.startswith(">"):
            body = s[1:].strip()
            if body.startswith(MORE_INFO_PREFIX):
                m = _URL_RE.search(body)
                if m:
                    url = m.group(1)
            elif body:
                desc_lines.append(body)
        elif s.startswith("- "):
            pending = s[2:].strip().rstrip(":").strip()
        elif s.startswith("`") and s.endswith("`") and pending is not None:
            examples.append(Example(pending, s.strip("`").strip()))
            pending = None

    return title, " ".join(desc_lines), url, examples


def parse_page(path: Path, root: Path, text: str | None = None) -> Page:
    if text is None:
        text = Path(path).read_text(encoding="utf-8")
    locale, platform, command = parse_path(path, root)
    title, description, url, examples = parse_content(text)
    return Page(
        command=command or title,
        platform=platform,
        locale=locale,
        title=title,
        description=description,
        url=url,
        examples=examples,
        raw=text,
    )
