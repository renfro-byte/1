#!/usr/bin/env python3
"""Export analysis JSON corpus into flat CSV files."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Iterable

ANALYSIS_DIR = Path("analysis")
REPORTS_DIR = Path("reports")


def analysis_files() -> list[Path]:
    if not ANALYSIS_DIR.exists():
        return []
    return sorted(ANALYSIS_DIR.glob("*.analysis.json"))


def as_joined(value: object) -> str:
    if isinstance(value, list):
        return "|".join(str(v) for v in value)
    if value is None:
        return ""
    return str(value)


def write_csv(path: Path, rows: Iterable[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: as_joined(row.get(k, "")) for k in fieldnames})


def main() -> int:
    entities_rows = []
    relations_rows = []
    claims_rows = []
    temporal_rows = []

    for path in analysis_files():
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)

        episode = data.get("metadata", {}).get("episode", path.stem)

        for ent in data.get("entities", []):
            entities_rows.append(
                {
                    "episode": episode,
                    "name": ent.get("name"),
                    "type": ent.get("type"),
                    "mentions": ent.get("mentions"),
                    "context_snippets": ent.get("context_snippets"),
                }
            )

        for rel in data.get("relations", []):
            relations_rows.append(
                {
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
                }
            )

        for claim in data.get("claims", []):
            claims_rows.append(
                {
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
                }
            )

        for event in data.get("temporal_events", []):
            temporal_rows.append(
                {
                    "episode": episode,
                    "timestamp": event.get("timestamp"),
                    "event_description": event.get("event_description"),
                    "date_mentioned": event.get("date_mentioned"),
                    "date_precision": event.get("date_precision"),
                    "entities_involved": event.get("entities_involved"),
                }
            )

    write_csv(
        REPORTS_DIR / "entities.csv",
        entities_rows,
        ["episode", "name", "type", "mentions", "context_snippets"],
    )
    write_csv(
        REPORTS_DIR / "relations.csv",
        relations_rows,
        [
            "episode",
            "id",
            "timestamp",
            "subject",
            "predicate",
            "object",
            "relation_type",
            "evidence_type",
            "evidence_chain",
            "temporal_context",
            "confidence_internal",
        ],
    )
    write_csv(
        REPORTS_DIR / "claims.csv",
        claims_rows,
        [
            "episode",
            "id",
            "timestamp",
            "claim_text",
            "claim_type",
            "evidence_type",
            "testability",
            "entities_referenced",
            "frame_tags",
            "rhetoric_tags",
            "confidence_internal",
        ],
    )
    write_csv(
        REPORTS_DIR / "temporal_events.csv",
        temporal_rows,
        [
            "episode",
            "timestamp",
            "event_description",
            "date_mentioned",
            "date_precision",
            "entities_involved",
        ],
    )

    print(f"Exported CSV files to {REPORTS_DIR}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
