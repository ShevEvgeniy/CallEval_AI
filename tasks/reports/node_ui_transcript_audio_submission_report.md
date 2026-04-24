Node: ui-transcript-audio-submission

Branch:
- codex/node-ui-transcript-audio-submission

Changed files:
- docs/architecture.md
- docs/ui.md
- src/calleval_ai/__init__.py
- src/calleval_ai/api.py
- src/calleval_ai/transcription.py
- src/calleval_ai/ui.py
- tests/test_ui.py
- tasks/reports/node_ui_transcript_audio_submission_report.md

Implemented:
- Added a dependency-light local WSGI UI at `src/calleval_ai/ui.py`.
- Added `GET /` with Russian transcript and local-audio submission forms.
- Added HTML form handling for `POST /evaluate-text` and `POST /evaluate-audio`.
- Reused the accepted API payload functions for text and audio evaluation.
- Added audio provider selection for `sidecar` / `vosk` and optional Vosk model path input.
- Rendered API errors, score/status summary, detected entities, anonymized transcript, and manager report.
- Added real Cyrillic speaker aliases for UI text submissions and sidecar transcripts.
- Documented the local UI layer and run instructions.

Verification:
- `.venv\Scripts\python.exe -m pytest tests\test_ui.py` -> 4 passed.
- `.venv\Scripts\python.exe -m pytest tests` -> 81 passed.
- Manual HTTP UI check with in-process WSGI server:
  - `GET /` returned 200 and rendered both forms.
  - `POST /evaluate-text` with a normal Russian transcript returned 200, anonymized phone data, and rendered the manager report.
  - `POST /evaluate-audio` with `data\manual_api_audio_check\sample-call.wav` and sidecar provider returned 200, anonymized phone data, and rendered the manager report.

Risks / open questions:
- UI is intentionally local-only; it has no upload storage, authentication, persistence, or deployment hardening.
- Vosk mode still depends on local `vosk`, `ffmpeg`, and model-path setup.
- Existing manager report strings remain governed by the current deterministic reporting layer.

Recommended next Node:
- node/result-history-export
