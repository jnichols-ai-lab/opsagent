"""Heading-aware chunking. The chunk is the unit of retrieval, citation and audit."""
from __future__ import annotations

import hashlib
import html
import re
from dataclasses import dataclass
from pathlib import Path

import tiktoken
import yaml

ENC = tiktoken.get_encoding("cl100k_base")

TARGET_TOKENS = 550      # window size when a section must be split
MAX_TOKENS = 800         # never exceed this; split instead
OVERLAP_RATIO = 0.15     # 15% of the window repeats across a cut
MIN_SECTION_TOKENS = 1   # drop only empty sections; short 'Role required' answers matter
SPLIT_LEVELS = (2, 3)    # split on H2 and H3

_ESCAPE_RE = re.compile(r"\\([_()\[\]*|#`+.!-])")
_FM_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")


def count_tokens(text: str) -> int:
    """Token count under the embedding model's encoding, not a character guess."""
    return len(ENC.encode(text, disallowed_special=()))


def normalise_markdown(text: str) -> str:
    """Undo the generator's escaping and HTML entities; drop inline images."""
    text = _ESCAPE_RE.sub(r"\1", text)          # CMDB\_CI\_Server -> CMDB_CI_Server
    text = html.unescape(text)                   # &gt; -> >
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text


def _unquote(value: str) -> str:
    """Undo YAML quoting for a scalar: '"2026-09-10"' -> '2026-09-10'.

    The line-by-line fallback below sees the source text, not YAML's types, so a
    quoted value arrives with its quotes. Left on, the quotes travel into the index
    and Azure rejects the date field with 'Cannot convert the literal '"2026-09-10"'.
    Only a matched pair at both ends is stripped, so a value ending in an apostrophe
    is untouched.
    """
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def load_front_matter(path: Path) -> tuple[dict, str]:
    """Parse the YAML block at the top of a page, tolerantly.

    One page in this corpus (change-types.md) has an unquoted colon inside
    `description:` and is not valid YAML. Rather than fail the whole ingest on
    article 14 of 52, fall back to reading `key: value` line by line. Tolerant,
    not clever: a fallback parse of a flat block is safe, and a crash here costs
    an hour of confusion for no benefit.
    """
    raw = path.read_text(encoding="utf-8")
    match = _FM_RE.match(raw)
    if not match:
        return {}, raw
    block, body = match.group(1), raw[match.end():]
    try:
        meta = yaml.safe_load(block) or {}
    except yaml.YAMLError:
        meta = {}
        for line in block.splitlines():
            if ":" in line:
                key, _, value = line.partition(":")
                meta[key.strip()] = _unquote(value)
    return meta, body


@dataclass(frozen=True)
class Section:
    heading_path: str
    text: str


def split_sections(body: str, title: str) -> list[Section]:
    """Split markdown into sections, each carrying its heading breadcrumb.

    A stack of (level, heading) is maintained as we walk the lines, so an H3
    under an H2 produces "Article > H2 > H3". That string becomes the citation.
    """
    sections: list[Section] = []
    stack: list[tuple[int, str]] = [(1, title)]
    buffer: list[str] = []
    current_path = title

    def flush() -> None:
        text = normalise_markdown("\n".join(buffer).strip())
        if text:
            sections.append(Section(current_path, text))

    for line in body.splitlines():
        heading = _HEADING_RE.match(line)
        if heading and len(heading.group(1)) in SPLIT_LEVELS:
            flush()
            buffer = []
            level = len(heading.group(1))
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, heading.group(2).strip()))
            current_path = " > ".join(name for _, name in stack)
        elif heading and len(heading.group(1)) == 1:
            continue  # the H1 repeats the front-matter title; keep one copy
        else:
            buffer.append(line)
    flush()

    return [s for s in sections if count_tokens(s.text) >= MIN_SECTION_TOKENS]


def window(text: str, target: int = TARGET_TOKENS, maximum: int = MAX_TOKENS,
           overlap_ratio: float = OVERLAP_RATIO) -> list[str]:
    """Cut an over-long section into overlapping windows, on token boundaries."""
    tokens = ENC.encode(text, disallowed_special=())
    if len(tokens) <= maximum:
        return [text]
    step = max(1, int(target * (1 - overlap_ratio)))
    pieces: list[str] = []
    start = 0
    while start < len(tokens):
        end = min(start + target, len(tokens))
        piece = ENC.decode(tokens[start:end])
        if start > 0:                       # drop the leading fragment of a split word
            lead = piece.find(" ")
            if lead != -1:
                piece = piece[lead + 1 :]
        if end < len(tokens):               # drop the trailing fragment of a split word
            tail = piece.rfind(" ")
            if tail != -1:
                piece = piece[:tail]
        piece = piece.strip()
        if piece:
            pieces.append(piece)
        if end >= len(tokens):
            break
        start += step
    return pieces


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    article_id: str
    title: str
    heading_path: str
    content: str        # what is returned to the caller, and displayed as the quote
    embed_text: str     # breadcrumb + content: what is embedded, and what is hashed
    url: str
    last_modified: str
    classification: str
    content_hash: str
    article_hash: str
    token_count: int


def parse_article(path: Path, classification: str) -> tuple[dict, list[Chunk]]:
    """Turn one markdown file into its chunks, with provenance on every one."""
    meta, body = load_front_matter(path)
    title = str(meta["title"])
    article_id = f"{classification}/{path.stem}"

    # The index key. Azure accepts letters, digits, '_', '-' and '=' only, because a
    # key is the document's URL segment: '/' and '#' come back as InvalidDocumentKey.
    # article_id keeps the readable 'area/stem' form - it is a normal filterable
    # field, not the key - so the two ids differ by design.
    key_prefix = f"{classification}-{path.stem}"

    # Two hashes. article_hash answers "did this file change since last ingest?"
    # content_hash is per chunk, so a moved section is visible in the ledger later.
    article_hash = hashlib.sha256(normalise_markdown(body).encode()).hexdigest()

    chunks: list[Chunk] = []
    for section in split_sections(body, title):
        pieces = window(section.text)
        for index, piece in enumerate(pieces):
            heading = (
                section.heading_path
                if len(pieces) == 1
                else f"{section.heading_path} (part {index + 1})"
            )
            embed_text = f"{heading}\n\n{piece}"
            chunks.append(
                Chunk(
                    chunk_id=f"{key_prefix}-{len(chunks):03d}",
                    article_id=article_id,
                    title=title,
                    heading_path=heading,
                    content=piece,
                    embed_text=embed_text,
                    url=re.sub(r"\\(.)", r"\1", str(meta.get("canonical_url", ""))),
                    last_modified=str(meta.get("last_updated", "")),
                    classification=str(meta.get("classification", classification)),
                    content_hash=hashlib.sha256(embed_text.encode()).hexdigest(),
                    article_hash=article_hash,
                    token_count=count_tokens(embed_text),
                )
            )
    return meta, chunks


def parse_article_fixed(path: Path, classification: str,
                        target: int = TARGET_TOKENS, overlap_ratio: float = OVERLAP_RATIO
                        ) -> tuple[dict, list[Chunk]]:
    """Control arm: ignore headings, window the whole body at a fixed token size.

    This is what most tutorials do, and it is the arm that has to lose for the
    section-based strategy to be worth its complexity.
    """
    meta, body = load_front_matter(path)
    title = str(meta["title"])
    article_id = f"{classification}/{path.stem}"
    key_prefix = f"{classification}-{path.stem}"   # Azure keys: letters, digits, '_', '-', '=' only
    text = normalise_markdown(body)
    article_hash = hashlib.sha256(text.encode()).hexdigest()

    chunks: list[Chunk] = []
    step = int(target * (1 - overlap_ratio))
    tokens = ENC.encode(text, disallowed_special=())
    for start in range(0, max(1, len(tokens)), step):
        piece = ENC.decode(tokens[start : start + target])
        if len(piece.strip()) == 0:
            continue
        chunks.append(
            Chunk(
                chunk_id=f"{key_prefix}-{len(chunks):03d}",
                article_id=article_id,
                title=title,
                heading_path=title,          # the honest weakness: no section anchor
                content=piece,
                embed_text=f"{title}\n\n{piece}",
                url=re.sub(r"\\(.)", r"\1", str(meta.get("canonical_url", ""))),
                last_modified=str(meta.get("last_updated", "")),
                classification=str(meta.get("classification", classification)),
                content_hash=hashlib.sha256(f"{title}\n\n{piece}".encode()).hexdigest(),
                article_hash=article_hash,
                token_count=count_tokens(f"{title}\n\n{piece}"),
            )
        )
        if start + target >= len(tokens):
            break
    return meta, chunks