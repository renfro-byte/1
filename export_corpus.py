#!/usr/bin/env python3
"""Export analysis JSON corpus into flat CSV files."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Iterable

from aa_paths import ensure_project_dirs, resolve_base_dir


def analysis_files(analysis_dir: Path) -> list[Path]:
    return sorted(analysis_dir.glob("*.analysis.json")) if analysis_dir.exists() else []


def as_joined(value: object) -> str:
    if isinstance(value, list):
        return "|".join(str(v) for v in value)
    return "" if value is None else str(value)


def write_csv(path: Path, rows: Iterable[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: as_joined(row.get(k, "")) for k in fieldnames})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Export analysis JSON into CSV files.")
    parser.add_argument("--base-dir", default=None, help="Base project directory (default: iCloud Desktop/American Alchemy)")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    base_dir = resolve_base_dir(args.base_dir)
    ensure_project_dirs(base_dir)

    analysis_dir = base_dir / "analysis"
    reports_dir = base_dir / "reports"

    entities_rows, relations_rows, claims_rows, temporal_rows = [], [], [], []

    for path in analysis_files(analysis_dir):
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)

        episode = data.get("metadata", {}).get("episode", path.stem)

        for ent in data.get("entities", []):
            entities_rows.append({
                "episode": episode,
                "name": ent.get("name"),
                "type": ent.get("type"),
                "mentions": ent.get("mentions"),
                "context_snippets": ent.get("context_snippets"),
            })

        for rel in data.get("relations", []):
            relations_rows.append({
                "episode": episode,
                "id": rel.get("id"),
                "timestamp": rel.get("timestamp"),
                "subject": rel.get("subject"),
                "predicate": rel.get("predicate"),
                "object": rel.get("object"),
                "relation_type": rel.get("relation_type"),
                "evidence_type": rel.get("evidence_type"),
                "evidence_chain": rel.get("evidence_chain"),
                "temporal_context": rel.get("temporal_context"),
                "confidence_internal": rel.get("confidence_internal"),
            })

        for claim in data.get("claims", []):
            claims_rows.append({
                "episode": episode,
                "id": claim.get("id"),
                "timestamp": claim.get("timestamp"),
                "claim_text": claim.get("claim_text"),
                "claim_type": claim.get("claim_type"),
                "evidence_type": claim.get("evidence_type"),
                "testability": claim.get("testability"),
                "entities_referenced": claim.get("entities_referenced"),
                "frame_tags": claim.get("frame_tags"),
                "rhetoric_tags": claim.get("rhetoric_tags"),
                "confidence_internal": claim.get("confidence_internal"),
            })

        for event in data.get("temporal_events", []):
            temporal_rows.append({
                "episode": episode,
                "timestamp": event.get("timestamp"),
                "event_description": event.get("event_description"),
                "date_mentioned": event.get("date_mentioned"),
                "date_precision": event.get("date_precision"),
                "entities_involved": event.get("entities_involved"),
            })

    write_csv(reports_dir / "entities.csv", entities_rows, ["episode", "name", "type", "mentions", "context_snippets"])
    write_csv(
        reports_dir / "relations.csv",
        relations_rows,
        ["episode", "id", "timestamp", "subject", "predicate", "object", "relation_type", "evidence_type", "evidence_chain", "temporal_context", "confidence_internal"],
    )
    write_csv(
        reports_dir / "claims.csv",
        claims_rows,
        ["episode", "id", "timestamp", "claim_text", "claim_type", "evidence_type", "testability", "entities_referenced", "frame_tags", "rhetoric_tags", "confidence_internal"],
    )
    write_csv(
        reports_dir / "temporal_events.csv",
        temporal_rows,
        ["episode", "timestamp", "event_description", "date_mentioned", "date_precision", "entities_involved"],
    )

    print(f"Exported CSV files to {reports_dir}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
