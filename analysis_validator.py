#!/usr/bin/env python3
"""Validate analysis JSON files against v2 schema requirements."""

from __future__ import annotations

import json
from pathlib import Path

ANALYSIS_DIR = Path("analysis")

FRAME_TAGS = {
    "institutional_trust",
    "anti_institutional",
    "technological_optimism",
    "spiritual_frame",
    "existential_risk",
    "coverup",
    "disclosure",
    "skeptical_inquiry",
}
RHETORIC_TAGS = {
    "appeal_to_authority",
    "appeal_to_fear",
    "anecdotal",
    "hedging",
    "certainty_language",
    "speculative",
    "loaded_language",
}
RELATION_PREDICATES = {
    "is_a",
    "part_of",
    "causes",
    "influences",
    "associated_with",
    "contradicts",
    "supports",
    "located_in",
    "mentions",
}
ENTITY_TYPES = {
    "person",
    "organization",
    "event",
    "concept",
    "location",
    "artifact",
    "publication",
    "date",
}
TESTABILITY = {"testable", "partially_testable", "not_testable"}
CLAIM_TYPES = {"factual", "interpretive", "predictive", "normative", "speculative"}
EVIDENCE_TYPES = {"direct", "indirect", "anecdotal", "documentary", "none"}


REQUIRED_TOP_LEVEL = {"metadata", "entities", "claims", "relations", "temporal_events"}



def _validate_required_fields(obj: dict, fields: list[str], path: str, errors: list[str]) -> None:
    for field in fields:
        if field not in obj:
            errors.append(f"{path}: missing required field '{field}'")


def _validate_vocab_list(values: object, allowed: set[str], path: str, errors: list[str]) -> None:
    if not isinstance(values, list):
        errors.append(f"{path}: expected list")
        return
    for value in values:
        if value not in allowed:
            errors.append(f"{path}: invalid value '{value}'")


def validate_analysis_payload(data: dict, filename: str) -> list[str]:
    errors: list[str] = []

    missing_top = REQUIRED_TOP_LEVEL - set(data)
    for field in sorted(missing_top):
        errors.append(f"{filename}: missing top-level field '{field}'")

    metadata = data.get("metadata")
    if not isinstance(metadata, dict):
        errors.append(f"{filename}: metadata must be an object")

    entities = data.get("entities", [])
    if not isinstance(entities, list):
        errors.append(f"{filename}: entities must be a list")
    else:
        for i, ent in enumerate(entities):
            path = f"{filename}.entities[{i}]"
            if not isinstance(ent, dict):
                errors.append(f"{path}: must be object")
                continue
            _validate_required_fields(ent, ["name", "type", "mentions", "context_snippets"], path, errors)
            if "type" in ent and ent["type"] not in ENTITY_TYPES:
                errors.append(f"{path}.type: invalid value '{ent['type']}'")

    claims = data.get("claims", [])
    if not isinstance(claims, list):
        errors.append(f"{filename}: claims must be a list")
    else:
        for i, claim in enumerate(claims):
            path = f"{filename}.claims[{i}]"
            if not isinstance(claim, dict):
                errors.append(f"{path}: must be object")
                continue
            _validate_required_fields(
                claim,
                [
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
                path,
                errors,
            )
            if "claim_type" in claim and claim["claim_type"] not in CLAIM_TYPES:
                errors.append(f"{path}.claim_type: invalid value '{claim['claim_type']}'")
            if "evidence_type" in claim and claim["evidence_type"] not in EVIDENCE_TYPES:
                errors.append(f"{path}.evidence_type: invalid value '{claim['evidence_type']}'")
            if "testability" in claim and claim["testability"] not in TESTABILITY:
                errors.append(f"{path}.testability: invalid value '{claim['testability']}'")
            if "frame_tags" in claim:
                _validate_vocab_list(claim["frame_tags"], FRAME_TAGS, f"{path}.frame_tags", errors)
            if "rhetoric_tags" in claim:
                _validate_vocab_list(claim["rhetoric_tags"], RHETORIC_TAGS, f"{path}.rhetoric_tags", errors)

    relations = data.get("relations", [])
    if not isinstance(relations, list):
        errors.append(f"{filename}: relations must be a list")
    else:
        for i, rel in enumerate(relations):
            path = f"{filename}.relations[{i}]"
            if not isinstance(rel, dict):
                errors.append(f"{path}: must be object")
                continue
            _validate_required_fields(
                rel,
                [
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
                path,
                errors,
            )
            if "predicate" in rel and rel["predicate"] not in RELATION_PREDICATES:
                errors.append(f"{path}.predicate: invalid value '{rel['predicate']}'")
            if "evidence_type" in rel and rel["evidence_type"] not in EVIDENCE_TYPES:
                errors.append(f"{path}.evidence_type: invalid value '{rel['evidence_type']}'")

    temporal_events = data.get("temporal_events", [])
    if not isinstance(temporal_events, list):
        errors.append(f"{filename}: temporal_events must be a list")
    else:
        for i, event in enumerate(temporal_events):
            path = f"{filename}.temporal_events[{i}]"
            if not isinstance(event, dict):
                errors.append(f"{path}: must be object")
                continue
            _validate_required_fields(
                event,
                [
                    "timestamp",
                    "event_description",
                    "date_mentioned",
                    "date_precision",
                    "entities_involved",
                ],
                path,
                errors,
            )

    return errors


def main() -> int:
    files = sorted(ANALYSIS_DIR.glob("*.analysis.json")) if ANALYSIS_DIR.exists() else []
    if not files:
        print("No analysis files found in analysis/*.analysis.json")
        return 0

    all_errors: list[str] = []
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            all_errors.append(f"{path.name}: invalid JSON ({exc})")
            continue

        if not isinstance(data, dict):
            all_errors.append(f"{path.name}: root value must be object")
            continue

        all_errors.extend(validate_analysis_payload(data, path.name))

    if all_errors:
        print("Validation failed:")
        for err in all_errors:
            print(f" - {err}")
        return 1

    print(f"Validation passed for {len(files)} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
