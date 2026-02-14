# AmericanAlchemy Local Transcript + Analysis Pipeline

A local, file-system based pipeline for transcribing podcast audio with `faster-whisper`, then auditing/searching/exporting analysis artifacts.

## Project Purpose

This project transcribes audio episodes locally (no cloud APIs), writes timestamped transcript outputs, and keeps a provenance log for deterministic, audit-safe processing.

## Folder Structure

```text
AmericanAlchemy/
├── incoming_audio/       # Place raw podcast audio here
├── processed_audio/      # Audio files moved here after transcription
├── transcripts/          # Transcript outputs (.txt and .json)
├── analysis/             # Future AI interpretation JSON
├── reports/              # CSV exports for graph / analytics
├── processed_log.json    # Provenance log file
├── transcribe.py         # Transcription script
├── searcher.py           # Search script (exact match)
├── audit_archive.py      # Integrity checker
├── export_corpus.py      # CSV exporter
├── analysis_validator.py # Analysis JSON validator
├── .venv/                # Python virtual environment
└── README.md             # Project documentation
```

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install faster-whisper
brew install ffmpeg
```

> `ffmpeg` must be on your `PATH`.

## Transcription (Phase 1)

1. Put audio files in `incoming_audio/`.
2. Run:

```bash
python3 transcribe.py
```

Optional flags:

- `--model small` (default)
- `--compute-type int8` (default, CPU-friendly)
- `--language en` (optional language override)

## Expected Outputs

For each successfully processed audio file `episode.ext`:

- `transcripts/episode.txt` (timestamped lines)
- `transcripts/episode.json` (structured segments + metadata)
- Audio moved to `processed_audio/episode.ext`
- New entry in `processed_log.json`

The transcriber only processes files not already logged in `processed_log.json`.

If transcription fails for a file, that audio file remains in `incoming_audio/`.

## Utility Scripts

### Search transcripts

```bash
python3 searcher.py "keyword"
python3 searcher.py UFO disclosure --all --limit 20 --context 120
```

Prints: `episode | timestamp | snippet`

### Audit archive integrity

```bash
python3 audit_archive.py
```

Checks:
- Missing transcript files for processed audio
- Missing log entries
- Orphan transcripts
- Orphan log entries
- Unprocessed files in `incoming_audio/`

### Validate analysis JSON

```bash
python3 analysis_validator.py
```

Validates `analysis/*.analysis.json` against required v2 fields and controlled vocabularies.

### Export analysis corpus CSVs

```bash
python3 export_corpus.py
```

Writes:
- `reports/entities.csv`
- `reports/relations.csv`
- `reports/claims.csv`
- `reports/temporal_events.csv`

## Phase 1 Running Checklist

- Place audio in `incoming_audio/`
- Run `python3 transcribe.py`
- Confirm:
  - transcript `.txt` exists
  - transcript `.json` exists
  - audio moved to `processed_audio/`
  - script reports no errors

## Scope Constraints

- No scraping
- No cloud APIs
- No database (file system is source of truth)
- No frontend/UI in this phase
