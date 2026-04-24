You are Node working on `node/api-audio-submission` for CallEval AI.

Branch:
- `codex/node-api-audio-submission`

Workspace:
- `C:\CallEval_AI`

Read first:
- `C:\CallEval_AI\docs\architecture.md`
- `C:\CallEval_AI\docs\task_protocol.md`
- `C:\CallEval_AI\src\calleval_ai\api.py`
- `C:\CallEval_AI\src\calleval_ai\audio_ingestion.py`
- `C:\CallEval_AI\src\calleval_ai\transcription.py`
- `C:\CallEval_AI\src\calleval_ai\anonymization.py`
- `C:\CallEval_AI\src\calleval_ai\evaluator.py`
- `C:\CallEval_AI\src\calleval_ai\reporting.py`

Context:
- The text-first pipeline is accepted.
- Audio ingestion is accepted.
- A concrete transcription layer is accepted, but it currently uses deterministic UTF-8 sidecar transcript files rather than real ASR.
- The next step is to expose audio submission through the API without redesigning the current service boundary.
- MVP remains Russian-only.

Goal:
- Add a narrow API path that accepts an audio file reference, runs the current audio pipeline, and returns the same evaluation/report structure as the accepted text endpoint.

What to build:
- Extend the current API layer with an audio-submission path.
- Reuse the accepted audio and transcription boundaries instead of bypassing them.
- Keep the endpoint local and dependency-light.
- Accept a local audio file path in the request payload for the MVP.
- Use the current sidecar-based transcription flow for this step.

Expected behavior:
- Validate request payload clearly.
- Validate audio path through the existing ingestion boundary.
- Transcribe through the accepted transcription layer.
- Run the existing downstream pipeline:
  - anonymization
  - evaluation
  - summary/report rendering
- Return structured JSON consistent with the current API style.
- Fail clearly for:
  - missing audio path
  - unsupported language
  - unsupported audio format
  - missing sidecar transcription file
  - empty or invalid transcription sidecar

Suggested endpoint shape:
- Keep `GET /health`
- Keep existing text-evaluation endpoint unchanged
- Add one narrow audio endpoint, for example:
  - `POST /evaluate-audio`

Tests:
- Add focused API tests for the audio endpoint.
- Cover success path with local audio file plus valid sidecar.
- Cover payload validation failure.
- Cover missing sidecar failure.
- Cover unsupported language failure.
- Keep existing text endpoint tests intact.

Documentation:
- Update `docs/architecture.md` with a short note about audio submission through the API.
- Add a short focused doc only if needed.

Boundaries:
- Keep the change narrow.
- Do not introduce real ASR in this task.
- Do not add database, auth, queueing, storage service, UI, or external network calls.
- Do not redesign the whole API layer.

Acceptance criteria:
- API audio submission works end to end with the accepted local audio + sidecar transcription flow.
- Existing text endpoint behavior remains intact.
- Tests pass locally.
- Mandatory manual check:
  - use one real local audio call file;
  - place a matching `*.transcript.txt` sidecar next to it;
  - call the new audio API path;
  - confirm the pipeline returns a valid report-oriented response without runtime errors.
- The manual check must be explicitly described in the final report, including which local file shape was used and what was confirmed.

Report requirements:
- Return the result in this format:

Node: api-audio-submission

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
  - `C:\CallEval_AI\tasks\reports\node_api_audio_submission_report.md`
