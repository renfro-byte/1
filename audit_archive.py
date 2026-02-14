#!/usr/bin/env python3
"""Audit archive integrity for processed podcast files and transcripts."""

from __future__ import annotations

import json
from pathlib import Path

INCOMING_DIR = Path("incoming_audio")
PROCESSED_DIR = Path("processed_audio")
TRANSCRIPTS_DIR = Path("transcripts")
LOG_PATH = Path("processed_log.json")


def load_log() -> dict:
    if not LOG_PATH.exists():
        return {}
    with LOG_PATH.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, dict) else {}


def main() -> int:
    log_data = load_log()

    processed_audio = {p.name for p in PROCESSED_DIR.glob("*") if p.is_file()} if PROCESSED_DIR.exists() else set()
    transcript_txt = {p.stem for p in TRANSCRIPTS_DIR.glob("*.txt")} if TRANSCRIPTS_DIR.exists() else set()
    transcript_json = {p.stem for p in TRANSCRIPTS_DIR.glob("*.json")} if TRANSCRIPTS_DIR.exists() else set()

    missing_txt = []
    missing_json = []
    missing_log = []

    for audio_name in sorted(processed_audio):
        stem = Path(audio_name).stem
        if stem not in transcript_txt:
            missing_txt.append(audio_name)
        if stem not in transcript_json:
            missing_json.append(audio_name)
        if audio_name not in log_data:
            missing_log.append(audio_name)

    orphan_transcript_txt = sorted(stem for stem in transcript_txt if not any(Path(a).stem == stem for a in processed_audio))
    orphan_transcript_json = sorted(stem for stem in transcript_json if not any(Path(a).stem == stem for a in processed_audio))
    orphan_log_entries = sorted(name for name in log_data if name not in processed_audio)

    unprocessed_incoming = (
        sorted(p.name for p in INCOMING_DIR.glob("*") if p.is_file()) if INCOMING_DIR.exists() else []
    )

    print("=== AmericanAlchemy Archive Audit ===")
    print(f"Processed audio files: {len(processed_audio)}")
    print(f"Transcript TXT files:  {len(transcript_txt)}")
    print(f"Transcript JSON files: {len(transcript_json)}")
    print(f"Log entries:           {len(log_data)}")
    print("")

    def emit(title: str, items: list[str]) -> None:
        print(f"{title}: {len(items)}")
        for item in items:
            print(f"  - {item}")

    emit("Missing TXT transcript for processed audio", missing_txt)
    emit("Missing JSON transcript for processed audio", missing_json)
    emit("Processed audio missing log entry", missing_log)
    emit("Orphan TXT transcripts", orphan_transcript_txt)
    emit("Orphan JSON transcripts", orphan_transcript_json)
    emit("Orphan log entries", orphan_log_entries)
    emit("Unprocessed files still in incoming_audio", unprocessed_incoming)

    has_issue = any(
        [
            missing_txt,
            missing_json,
            missing_log,
            orphan_transcript_txt,
            orphan_transcript_json,
            orphan_log_entries,
        ]
    )
    return 1 if has_issue else 0


if __name__ == "__main__":
    raise SystemExit(main())
