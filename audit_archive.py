#!/usr/bin/env python3
"""Audit archive integrity for processed podcast files and transcripts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from aa_paths import ensure_project_dirs, resolve_base_dir


def load_log(log_path: Path) -> dict:
    if not log_path.exists():
        return {}
    with log_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, dict) else {}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Audit archive integrity for American Alchemy files.")
    parser.add_argument("--base-dir", default=None, help="Base project directory (default: iCloud Desktop/American Alchemy)")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    base_dir = resolve_base_dir(args.base_dir)
    ensure_project_dirs(base_dir)

    incoming_dir = base_dir / "incoming_audio"
    processed_dir = base_dir / "processed_audio"
    transcripts_dir = base_dir / "transcripts"
    log_path = base_dir / "processed_log.json"

    log_data = load_log(log_path)

    processed_audio = {p.name for p in processed_dir.glob("*") if p.is_file()}
    transcript_txt = {p.stem for p in transcripts_dir.glob("*.txt")}
    transcript_json = {p.stem for p in transcripts_dir.glob("*.json")}

    missing_txt, missing_json, missing_log = [], [], []
    for audio_name in sorted(processed_audio):
        stem = Path(audio_name).stem
        if stem not in transcript_txt:
            missing_txt.append(audio_name)
        if stem not in transcript_json:
            missing_json.append(audio_name)
        if audio_name not in log_data:
            missing_log.append(audio_name)

    processed_stems = {Path(name).stem for name in processed_audio}
    orphan_transcript_txt = sorted(stem for stem in transcript_txt if stem not in processed_stems)
    orphan_transcript_json = sorted(stem for stem in transcript_json if stem not in processed_stems)
    orphan_log_entries = sorted(name for name in log_data if name not in processed_audio)
    unprocessed_incoming = sorted(p.name for p in incoming_dir.glob("*") if p.is_file())

    print("=== AmericanAlchemy Archive Audit ===")
    print(f"Base directory:         {base_dir}")
    print(f"Processed audio files:  {len(processed_audio)}")
    print(f"Transcript TXT files:   {len(transcript_txt)}")
    print(f"Transcript JSON files:  {len(transcript_json)}")
    print(f"Log entries:            {len(log_data)}\n")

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
        [missing_txt, missing_json, missing_log, orphan_transcript_txt, orphan_transcript_json, orphan_log_entries]
    )
    return 1 if has_issue else 0


if __name__ == "__main__":
    raise SystemExit(main())
