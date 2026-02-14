#!/usr/bin/env python3
"""Search across transcript JSON files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

TRANSCRIPTS_DIR = Path("transcripts")


def load_transcripts() -> list[tuple[str, dict]]:
    items: list[tuple[str, dict]] = []
    if not TRANSCRIPTS_DIR.exists():
        return items
    for path in sorted(TRANSCRIPTS_DIR.glob("*.json")):
        with path.open("r", encoding="utf-8") as f:
            payload = json.load(f)
        items.append((path.stem, payload))
    return items


def match_text(text: str, terms: list[str], mode: str) -> bool:
    lowered = text.lower()
    tokens = [t.lower() for t in terms]
    if mode == "all":
        return all(t in lowered for t in tokens)
    return any(t in lowered for t in tokens)


def snippet_with_context(text: str, terms: list[str], context: int) -> str:
    lowered = text.lower()
    indexes = [lowered.find(t.lower()) for t in terms if lowered.find(t.lower()) != -1]
    if not indexes:
        return text
    start = max(min(indexes) - context, 0)
    end = min(max(indexes) + context + max(len(t) for t in terms), len(text))
    snippet = text[start:end].strip()
    if start > 0:
        snippet = "..." + snippet
    if end < len(text):
        snippet = snippet + "..."
    return snippet


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Search transcript JSON files.")
    parser.add_argument("query", nargs="+", help="Keyword(s) or phrase to search for")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--any", action="store_true", help="Match if any query term exists (default)")
    group.add_argument("--all", action="store_true", help="Match only if all query terms exist")
    parser.add_argument("--limit", type=int, default=100, help="Maximum number of matches to print")
    parser.add_argument("--context", type=int, default=80, help="Character context window around first match")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    terms = args.query
    mode = "all" if args.all else "any"

    results = []
    for episode, payload in load_transcripts():
        segments = payload.get("segments", [])
        for segment in segments:
            text = (segment.get("text") or "").strip()
            if not text:
                continue
            if match_text(text, terms, mode):
                ts = segment.get("start", 0)
                snippet = snippet_with_context(text, terms, args.context)
                results.append((episode, ts, snippet))
                if len(results) >= args.limit:
                    break
        if len(results) >= args.limit:
            break

    if not results:
        print("No matches found.")
        return 1

    for episode, ts, snippet in results:
        print(f"{episode} | {ts:.2f}s | {snippet}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
