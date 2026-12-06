#!/usr/bin/env python3
"""Rebuild data/kb from knowledge/manifest.yaml.

The corpus is defined by the manifest, not by whatever happens to be lying in
data/kb. This script makes that reproducible: it downloads each public article
from the pinned commit, verifies the sha256 recorded in the manifest, and
leaves everything alone if the bytes already match.

    uv run python scripts/fetch_corpus.py            # fetch what is missing, verify the rest
    uv run python scripts/fetch_corpus.py --check    # verify only, download nothing
    uv run python scripts/fetch_corpus.py --force    # re-download the public articles

Exit code 1 means at least one file is missing or has changed, which is what
makes this usable as a CI step.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "knowledge" / "manifest.yaml"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "opsagent-corpus-fetch/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify only, download nothing")
    parser.add_argument("--force", action="store_true", help="re-download the public articles")
    args = parser.parse_args()

    articles = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))["articles"]
    fetched = unchanged = failed = 0

    for article in articles:
        path = ROOT / article["path"]
        expected = article["sha256"]
        exists = path.exists()
        actual = sha256(path.read_bytes()) if exists else ""

        if article["source"] == "local":
            # Runbooks live in the repo. They are verified like everything else,
            # but never downloaded: there is nowhere to download them from.
            if not exists:
                print(f"missing local file: {article['id']} -> {article['path']}")
                failed += 1
            elif actual != expected:
                print(f"local file changed: {article['id']} (edit the manifest if this is intended)")
                failed += 1
            else:
                unchanged += 1
            continue

        if exists and not args.force:
            if actual == expected:
                unchanged += 1
            else:
                # Do not overwrite silently: a changed file is either a local edit
                # that matters or corruption, and both deserve a human look.
                print(f"changed on disk: {article['id']} (local {actual[:12]} != manifest {expected[:12]})")
                failed += 1
            continue

        if args.check:
            print(f"missing: {article['id']} -> {article['path']}")
            failed += 1
            continue

        data = download(article["source_url"])
        if sha256(data) != expected:
            print(f"hash mismatch: {article['id']} (downloaded {sha256(data)[:12]} != manifest {expected[:12]})")
            failed += 1
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        fetched += 1

    print(f"\n{len(articles)} articles: {fetched} fetched, {unchanged} unchanged, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
