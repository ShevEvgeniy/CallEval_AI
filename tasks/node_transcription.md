You are Node working on `node/transcription` for CallEval AI.

Branch:
- `codex/node-transcription`

Workspace:
- `C:\CallEval_AI`

Read first:
- `C:\CallEval_AI\docs\architecture.md`
- `C:\CallEval_AI\docs\task_protocol.md`
- `C:\CallEval_AI\src\calleval_ai\audio_ingestion.py`
- `C:\CallEval_AI\src\calleval_ai\domain.py`
- `C:\CallEval_AI\src\calleval_ai\api.py`

Context:
- The text-first MVP pipeline is already accepted: anonymization -> evaluation -> report.
- Audio ingestion is also accepted, but it currently provides only validation plus a stub transcriber boundary.
- This task is the first real transcription step on top of that boundary.
- MVP language remains Russian-only.

Goal:
- Implement a narrow, testable transcription layer that converts validated audio input into the existing `Transcript` domain model through a concrete ASR-style adapter.

What to build:
- Add a transcription module under `src/calleval_ai/` that builds on the accepted audio-ingestion contract.
- Introduce a concrete provider/adapter suitable for the current repo constraints.
- Keep the design deterministic and dependency-light.
- If a real external ASR dependency is not practical for this repo state, implement a local file-based or fixture-based transcription adapter that still behaves like a real transcription component rather than a generic stub.
- Make the boundary explicit enough that a later Whisper/Vosk/other ASR provider can replace it without changing downstream pipeline code.

Minimum expected behavior:
- Accept validated audio metadata or audio path through a clear public API.
- Produce a `Transcript` with correct `call_id`, `language`, `source`, and non-empty turns.
- Stay Russian-only for MVP and fail clearly for unsupported languages.
- Distinguish the new transcription layer from the existing `StubAudioTranscriber`; this task should add a more realistic adapter contract, not just rename the stub.

Suggested implementation direction:
- Reuse `validate_audio_input(...)` and/or `transcribe_audio(...)` where appropriate.
- Add a provider such as a fixture-backed transcriber, sidecar-text transcriber, or other deterministic local adapter that maps audio files to transcript text in a reviewable way.
- Keep timestamps/turn structure simple unless the chosen adapter can support them cleanly.
- Do not add cloud calls, secrets, queues, or heavyweight runtime setup.

Tests:
- Add focused tests for the new transcription module.
- Cover success path from audio input to `Transcript`.
- Cover unsupported language behavior.
- Cover missing transcription source / empty transcription result behavior.
- Cover at least one integration-level path showing the transcription layer can feed the existing pipeline contract cleanly.

Documentation:
- Update `docs/architecture.md` with a short note about the new transcription layer and how it relates to the accepted audio-ingestion boundary.
- Add a short focused doc if needed, for example `docs/transcription.md`, only if it helps clarify the contract.

Boundaries:
- Keep the change narrow.
- Do not redesign anonymization, evaluator, reporting, or API architecture.
- Do not add database, auth, UI, queueing, or dashboard work.
- Do not add external network-dependent services.
- Do not introduce large dependencies unless absolutely required. Prefer stdlib and local deterministic fixtures.

Acceptance bar:
- The new transcription layer is meaningfully more concrete than `StubAudioTranscriber`.
- The resulting API is compatible with the existing `Transcript` pipeline.
- Tests are focused and pass locally.

Report requirements:
- Return the result in this format:

Node: transcription

Changed files:
- ...

Implemented:
- ...

Verification:
- ...

Risks / open questions:
- ...

Recommended next Node:
- ...

- Save the same report to:
  - `C:\CallEval_AI\tasks\reports\node_transcription_report.md`
