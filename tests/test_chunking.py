import re
from pathlib import Path

from opsagent.knowledge.chunking import (
    count_tokens,
    normalise_markdown,
    parse_article,
    split_sections,
    window,
)

SAMPLE = """---
title: Printer firmware notes
canonical_url: https://example.invalid/p\\_firmware.html
last_updated: "2026-11-01"
classification: runbooks
---

# Printer firmware notes

Intro paragraph about the fleet.

## Rollback

Use bundle SN\\-4471\\-A and check the port \\(161\\).

## Escalation

Call the vendor.
"""


def test_escaping_is_removed_from_content_and_url(tmp_path: Path) -> None:
    path = tmp_path / "sample.md"
    path.write_text(SAMPLE, encoding="utf-8")
    _, chunks = parse_article(path, "runbooks")

    assert any("SN-4471-A" in c.content for c in chunks)      # not SN\-4471\-A
    assert any("(161)" in c.content for c in chunks)
    assert all("\\" not in c.url for c in chunks)             # citation URL is clean
    assert chunks[0].url.endswith("p_firmware.html")


def test_heading_path_is_the_citation(tmp_path: Path) -> None:
    path = tmp_path / "sample.md"
    path.write_text(SAMPLE, encoding="utf-8")
    _, chunks = parse_article(path, "runbooks")

    paths = [c.heading_path for c in chunks]
    assert "Printer firmware notes > Rollback" in paths
    assert all(c.article_id == "runbooks/sample" for c in chunks)
    assert len({c.chunk_id for c in chunks}) == len(chunks)   # keys are unique
    # Azure document keys allow letters, digits, '_', '-' and '=' only; the key is
    # the document's URL segment, so 'area/stem#nnn' is rejected with InvalidDocumentKey.
    assert all(re.fullmatch(r"[A-Za-z0-9_=-]+", c.chunk_id) for c in chunks)


def test_tolerant_front_matter_unquotes_a_quoted_date(tmp_path: Path) -> None:
    """change-types.md: an unquoted colon breaks YAML, so the fallback parses the
    block line by line - and must give back '2026-09-10', not '"2026-09-10"'."""
    path = tmp_path / "changes.md"
    path.write_text(
        "---\n"
        "title: Change types\n"
        "description: three types: standard, emergency, normal\n"
        'last_updated: "2026-09-10"\n'
        "---\n\n"
        "## Standard\n\nA pre-approved change.\n",
        encoding="utf-8",
    )
    meta, chunks = parse_article(path, "change-management")

    assert meta["last_updated"] == "2026-09-10"
    assert chunks[0].last_modified == "2026-09-10"


def test_long_sections_are_windowed_with_overlap() -> None:
    text = " ".join(f"word{i}" for i in range(2000))
    pieces = window(text)
    assert len(pieces) > 1
    assert all(count_tokens(p) <= 550 for p in pieces)
    # overlap: the tail of one window appears at the head of the next
    a, b = pieces[0].split(), pieces[1].split()
    assert b[0] in a                    # window 1 starts inside window 0
    i = a.index(b[0])
    assert a[i:] == b[: len(a) - i]     # and continues verbatim from there
    assert all(p == p.strip() and p for p in pieces)