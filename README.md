# AmericanAlchemy Local Transcript + Analysis Pipeline

Local podcast transcription + analysis utilities using `faster-whisper` (no cloud APIs).

## Default Data Location (as requested)

By default, all runtime data is stored in:

`~/Library/Mobile Documents/com~apple~CloudDocs/Desktop/American Alchemy`

This maps to: **iCloud Drive > Desktop > American Alchemy** on macOS Finder.

Every script accepts `--base-dir` and also supports env var `AMERICAN_ALCHEMY_BASE_DIR` if you want a different location.

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install faster-whisper
brew install ffmpeg
```

## What Gets Created Under Base Directory

```text
American Alchemy/
├── incoming_audio/
├── processed_audio/
├── transcripts/
├── analysis/
├── reports/
└── processed_log.json
```

## Transcribe

1. Put audio into `incoming_audio/` under the base directory.
2. Run:

```bash
python3 transcribe.py
```

Optional:

```bash
python3 transcribe.py --model small --compute-type int8 --language en
python3 transcribe.py --base-dir "~/some/other/path"
```

## Search

```bash
python3 searcher.py "keyword"
python3 searcher.py UFO disclosure --all --limit 20 --context 120
```

## Audit

```bash
python3 audit_archive.py
```

## Validate Analysis JSON

```bash
python3 analysis_validator.py
```

## Export CSVs

```bash
python3 export_corpus.py
```

Outputs in `reports/`:
- `entities.csv`
- `relations.csv`
- `claims.csv`
- `temporal_events.csv`
