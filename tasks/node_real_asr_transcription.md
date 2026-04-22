You are Node working on `node/real-asr-transcription` for CallEval AI.

Branch:
- `codex/node-real-asr-transcription`

Workspace:
- `C:\CallEval_AI`

Read first:
- `C:\CallEval_AI\docs\architecture.md`
- `C:\CallEval_AI\docs\task_protocol.md`
- `C:\CallEval_AI\src\calleval_ai\audio_ingestion.py`
- `C:\CallEval_AI\src\calleval_ai\transcription.py`
- `C:\CallEval_AI\src\calleval_ai\api.py`
- `C:\CallEval_AI\src\calleval_ai\domain.py`

Context:
- The accepted MVP already supports:
  - text evaluation;
  - audio ingestion;
  - deterministic sidecar-based transcription;
  - API audio submission through `POST /evaluate-audio`.
- Manual check with local audio plus sidecar is now confirmed.
- The next step is to add a real ASR transcription path without breaking the accepted pipeline contracts.
- MVP remains Russian-only.

Goal:
- Add the first real ASR-backed transcription provider for local Russian audio files, while preserving the accepted `Transcript` pipeline contract and keeping the deterministic sidecar provider available for tests and fallback.

What to build:
- Extend the transcription layer with a real ASR provider/adapter.
- Keep `SidecarTranscriptTranscriber` intact as a deterministic local fallback.
- Introduce a clear provider selection path so callers can use either:
  - deterministic sidecar transcription;
  - real ASR transcription.
- Reuse the existing `AudioInputMetadata`, `TranscriptionProvider`, `TranscriptionResult`, `transcribe_metadata(...)`, and `transcribe_path(...)` boundaries where sensible.

Implementation direction:
- Prefer a local/offline ASR integration if practical for the repo state.
- If you add a dependency, keep it focused and justified.
- Keep the adapter replaceable. The rest of the project should still consume only `Transcript`.
- Keep turn structure simple if diarization is not available yet. A single-turn transcript is acceptable for the first real ASR path if documented clearly.
- Keep Russian-only language enforcement explicit.

Provider expectations:
- The real ASR provider must be meaningfully different from the sidecar provider.
- It must read the actual audio file and produce transcript text from it.
- It must fail clearly when the ASR backend is unavailable, not installed, or cannot decode the audio.
- It should report its provider/source clearly through `TranscriptionResult`.

API integration:
- Keep the current audio API behavior backward-compatible.
- Add a narrow way to select the real ASR path for local testing, for example:
  - an optional payload flag or provider name;
  - or a separate helper path used by tests and manual checks.
- Do not redesign the API surface broadly.

Tests:
- Add focused tests for the new ASR provider boundary.
- Cover backend-unavailable behavior.
- Cover provider-selection behavior.
- Cover successful transcription flow in a way that is stable in this repository.
- Preserve deterministic tests by continuing to use sidecar provider where appropriate.
- Keep existing audio API tests intact unless small updates are required.

Manual verification is mandatory:
- Use one real local audio file.
- Run the real ASR path, not the sidecar path.
- Confirm that the audio is transcribed into a non-empty `Transcript`.
- Confirm that the transcript can pass through anonymization, evaluation, and reporting without runtime errors.
- If API selection is added, include one manual API-level check too.
- Describe the manual verification clearly in the final report.

Documentation:
- Update `C:\CallEval_AI\docs\architecture.md` with a short note about the real ASR provider and how it coexists with the sidecar provider.
- Add a short focused doc such as `C:\CallEval_AI\docs\real_asr_transcription.md` if needed to explain setup/constraints.

Boundaries:
- Keep the change narrow.
- Do not redesign anonymization, evaluator, reporting, or broader API architecture.
- Do not add queueing, database, UI, cloud orchestration, or remote storage.
- Do not remove the deterministic sidecar path.

Acceptance criteria:
- The repo has a real ASR transcription path that consumes actual audio.
- The accepted `Transcript` contract remains the downstream integration boundary.
- Sidecar transcription remains available for deterministic tests and fallback.
- Local tests pass.
- Manual real-audio verification is explicitly documented in the report.

Report requirements:
- Return the result in this format:

Node: real-asr-transcription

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
  - `C:\CallEval_AI\tasks\reports\node_real_asr_transcription_report.md`
