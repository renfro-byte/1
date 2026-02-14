#!/usr/bin/env python3
"""Local transcription pipeline using faster-whisper.

Scans incoming_audio/, transcribes unprocessed files, writes TXT/JSON transcripts,
updates processed_log.json, and moves successfully processed audio files to
processed_audio/.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

from aa_paths import ensure_project_dirs, resolve_base_dir

SUPPORTED_SUFFIXES = {
    ".mp3",
    ".m4a",
    ".wav",
    ".aac",
    ".flac",
    ".ogg",
    ".opus",
    ".wma",
    ".mp4",
    ".mkv",
    ".webm",
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", delete=False, encoding="utf-8", dir=path.parent) as tmp:
        json.dump(payload, tmp, indent=2, ensure_ascii=False)
        tmp.write("\n")
        temp_path = Path(tmp.name)
    temp_path.replace(path)


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", delete=False, encoding="utf-8", dir=path.parent) as tmp:
        tmp.write(text)
        temp_path = Path(tmp.name)
    temp_path.replace(path)


def load_processed_log(processed_log_path: Path) -> dict[str, dict[str, Any]]:
    if not processed_log_path.exists():
        return {}

    with processed_log_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, dict):
        raise ValueError("processed_log.json must contain a JSON object.")

    return data


def save_processed_log(log_data: dict[str, dict[str, Any]], processed_log_path: Path) -> None:
    atomic_write_json(processed_log_path, log_data)


def format_timestamp(seconds: float) -> str:
    total_ms = int(round(max(seconds, 0.0) * 1000))
    ms = total_ms % 1000
    total_s = total_ms // 1000
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def discover_audio_files(incoming_dir: Path) -> list[Path]:
    if not incoming_dir.exists():
        return []
    return sorted(
        p
        for p in incoming_dir.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_SUFFIXES
    )


def transcribe_file(model: Any, audio_path: Path, language: str | None) -> tuple[str, dict[str, Any]]:
    segments_iter, info = model.transcribe(str(audio_path), language=language, vad_filter=True)

    segments_payload = []
    txt_lines = []

    for segment in segments_iter:
        segment_data = {
            "id": segment.id,
            "start": segment.start,
            "end": segment.end,
            "text": segment.text.strip(),
            "avg_logprob": getattr(segment, "avg_logprob", None),
            "no_speech_prob": getattr(segment, "no_speech_prob", None),
            "compression_ratio": getattr(segment, "compression_ratio", None),
            "words": [
                {
                    "start": word.start,
                    "end": word.end,
                    "word": word.word,
                    "probability": word.probability,
                }
                for word in (segment.words or [])
            ],
        }
        segments_payload.append(segment_data)

        ts = format_timestamp(segment.start)
        txt_lines.append(f"[{ts}] {segment.text.strip()}")

    transcript_txt = "\n".join(txt_lines) + ("\n" if txt_lines else "")
    transcript_json = {
        "metadata": {
            "source_file": audio_path.name,
            "detected_language": info.language,
            "language_probability": info.language_probability,
            "duration_seconds": info.duration,
            "transcribed_at": utc_now_iso(),
        },
        "segments": segments_payload,
    }
    return transcript_txt, transcript_json


def process_audio_file(
    audio_path: Path,
    model: Any,
    log_data: dict[str, dict[str, Any]],
    model_name: str,
    language: str | None,
    transcripts_dir: Path,
    processed_dir: Path,
    processed_log_path: Path,
) -> bool:
    basename = audio_path.stem
    transcript_txt_path = transcripts_dir / f"{basename}.txt"
    transcript_json_path = transcripts_dir / f"{basename}.json"

    try:
        txt, transcript_json = transcribe_file(model, audio_path, language)

        transcript_json["metadata"]["model_used"] = model_name

        atomic_write_text(transcript_txt_path, txt)
        atomic_write_json(transcript_json_path, transcript_json)

        destination = processed_dir / audio_path.name
        processed_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(audio_path), str(destination))

        log_data[audio_path.name] = {
            "processed_at": utc_now_iso(),
            "audio_path": str(destination.as_posix()),
            "transcript_txt": str(transcript_txt_path.as_posix()),
            "transcript_json": str(transcript_json_path.as_posix()),
            "model_used": model_name,
        }
        save_processed_log(log_data, processed_log_path)
        print(f"Processed: {audio_path.name}")
        return True
    except Exception as exc:  # noqa: BLE001 - per-file resilience required
        print(f"ERROR processing {audio_path.name}: {exc}", file=sys.stderr)
        return False


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Transcribe local audio files with faster-whisper.")
    parser.add_argument("--model", default="small", help="faster-whisper model size/path (default: small)")
    parser.add_argument("--compute-type", default="int8", help="Compute type for WhisperModel (default: int8)")
    parser.add_argument("--language", default=None, help="Optional language code override (e.g., en)")
    parser.add_argument("--base-dir", default=None, help="Base project directory (default: iCloud Desktop/American Alchemy)")
    return parser


def main() -> int:
    args = build_parser().parse_args()

    base_dir = resolve_base_dir(args.base_dir)
    ensure_project_dirs(base_dir)

    incoming_dir = base_dir / "incoming_audio"
    processed_dir = base_dir / "processed_audio"
    transcripts_dir = base_dir / "transcripts"
    processed_log_path = base_dir / "processed_log.json"

    print(f"Using base directory: {base_dir}")

    try:
        log_data = load_processed_log(processed_log_path)
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR reading processed_log.json: {exc}", file=sys.stderr)
        return 2

    audio_files = discover_audio_files(incoming_dir)
    pending = [p for p in audio_files if p.name not in log_data]

    if not pending:
        print(f"No unprocessed audio files found in {incoming_dir}/.")
        return 0

    try:
        from faster_whisper import WhisperModel
    except ModuleNotFoundError:
        print("ERROR: faster-whisper is not installed. Activate your venv and run: pip install faster-whisper", file=sys.stderr)
        return 2

    try:
        model = WhisperModel(args.model, device="cpu", compute_type=args.compute_type)
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR loading Whisper model '{args.model}': {exc}", file=sys.stderr)
        return 2

    success = 0
    for audio_path in pending:
        if process_audio_file(
            audio_path,
            model,
            log_data,
            args.model,
            args.language,
            transcripts_dir,
            processed_dir,
            processed_log_path,
        ):
            success += 1

    print(f"Done. Successful: {success}, Failed: {len(pending) - success}")
    return 0 if success == len(pending) else 1


if __name__ == "__main__":
    raise SystemExit(main())
