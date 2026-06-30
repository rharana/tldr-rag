"""Parser tests — no database or model required."""

from pathlib import Path

from tldr_rag.parser import parse_content, parse_page, parse_path

TAR = """# tar

> Archiving utility.
> Often combined with a compression method, such as `gzip` or `bzip2`.
> More information: <https://www.gnu.org/software/tar/manual/tar.html>.

- [c]reate an archive and write it to a [f]ile:

`tar cf {{path/to/target.tar}} {{path/to/file1 path/to/file2 ...}}`

- E[x]tract a (compressed) archive [f]ile into the current directory [v]erbosely:

`tar xvf {{path/to/source.tar[.gz|.bz2|.xz]}}`
"""


def test_parse_content_extracts_fields():
    title, description, url, examples = parse_content(TAR)
    assert title == "tar"
    assert description.startswith("Archiving utility.")
    assert url == "https://www.gnu.org/software/tar/manual/tar.html"
    assert len(examples) == 2
    assert examples[0].command.startswith("tar cf")
    # tldr uses the [c]reate convention to mark short-flag mnemonics.
    assert "archive" in examples[0].description.lower()


def test_more_information_excluded_from_description():
    _, description, _, _ = parse_content(TAR)
    assert "More information" not in description


def test_parse_path_english_and_locale():
    root = Path("/repo")
    assert parse_path(Path("/repo/pages/linux/tar.md"), root) == ("en", "linux", "tar")
    assert parse_path(Path("/repo/pages.es/common/tar.md"), root) == ("es", "common", "tar")


def test_embed_text_uses_natural_language():
    page = parse_page(Path("/repo/pages/common/tar.md"), Path("/repo"), TAR)
    text = page.embed_text
    assert text.startswith("tar (common)")
    assert "Archiving utility." in text
    # The literal command string is not part of the embedded text.
    assert "tar cf" not in text
