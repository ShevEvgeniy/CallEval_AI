Node: audio-ingestion

Changed files:
- src/calleval_ai/audio_ingestion.py
- src/calleval_ai/__init__.py
- tests/test_audio_ingestion.py
- docs/architecture.md
- docs/audio_ingestion.md

Implemented:
- Added a minimal audio-ingestion boundary that validates local audio files and normalizes them into `AudioInputMetadata`.
- Added a small `AudioTranscriber` protocol plus deterministic `StubAudioTranscriber` for tests and local integration without external ASR dependencies.
- Added `transcribe_audio(...)` to produce the existing `Transcript` model from audio input with `speaker=unknown` single-turn behavior by default.
- Exported the new audio-ingestion public API from the package root.
- Documented the MVP audio contract and how later real ASR providers should plug in.

Verification:
- `.venv\Scripts\python.exe -m pytest tests\test_audio_ingestion.py`
- `.venv\Scripts\python.exe -m pytest tests`

Risks / open questions:
- The current implementation is intentionally stub-based and does not perform real ASR, diarization, or timestamp extraction.
- The language boundary is still tied to the evaluator and accepts Russian only (`ru`).
- `Transcript.source` currently stores the local file path; a later API/storage layer may want a more structured provenance field.

Recommended next Node:
- api: add a separate audio submission endpoint that uses the new ingestion contract and then reuses the existing anonymization/evaluation/report pipeline.
