You are Node working on `node/ui-transcript-audio-submission` for CallEval AI.

Branch:
- `codex/node-ui-transcript-audio-submission`

Workspace:
- `C:\CallEval_AI`

Read first:
- `C:\CallEval_AI\docs\architecture.md`
- `C:\CallEval_AI\docs\task_protocol.md`
- `C:\CallEval_AI\src\calleval_ai\api.py`
- `C:\CallEval_AI\src\calleval_ai\transcription.py`
- `C:\CallEval_AI\src\calleval_ai\reporting.py`
- `C:\CallEval_AI\tests\test_api.py`

Context:
- The accepted backend pipeline supports:
  - `POST /evaluate-text`
  - `POST /evaluate-audio`
  - deterministic sidecar transcription
  - optional Vosk ASR provider selection
  - Russian-only transcript evaluation and manager report rendering
- The next step is a minimal operator-facing UI for submitting transcript text or a local audio path and viewing the resulting report.

Goal:
- Add a minimal local UI layer for transcript and audio submission without redesigning the backend pipeline.

What to build:
- Add a small dependency-light UI entry point suitable for local MVP use.
- The UI should allow:
  - text transcript submission;
  - local audio path submission;
  - optional transcription provider selection for audio (`sidecar` / `vosk`);
  - optional Vosk model path input;
  - display of anonymized transcript, detected entities summary, score/status summary, and rendered manager report.
- Reuse the existing API functions or WSGI app boundary rather than duplicating pipeline logic.

Implementation guidance:
- Prefer standard-library HTML/WSGI or another dependency-light approach already consistent with the repo.
- Do not introduce a heavy frontend build system unless there is a strong reason.
- Keep copy and labels in Russian.
- Keep the first screen as the usable submission form, not a marketing landing page.
- Keep UI simple, readable, and testable.

Required behavior:
- Text form posts to the existing text evaluation path.
- Audio form posts to the existing audio evaluation path.
- Errors from the API are shown clearly to the user.
- Successful responses show the rendered manager report and useful structured metadata.
- No real call data should be committed.

Tests:
- Add focused tests for the UI entry point.
- Cover page rendering.
- Cover successful text submission flow.
- Cover successful audio submission flow with sidecar.
- Cover API error display.
- Preserve existing API/transcription tests.

Manual verification:
- Run the local UI path.
- Submit one normal Russian text transcript.
- Submit one local audio path using the existing sidecar sample.
- Confirm both produce a rendered Russian manager report without runtime errors.
- Describe the manual checks in the report.

Documentation:
- Update `C:\CallEval_AI\docs\architecture.md` with a short note about the local UI layer.
- Add a focused doc such as `C:\CallEval_AI\docs\ui.md` if useful.

Boundaries:
- Keep the change narrow.
- Do not redesign API, transcription, evaluator, anonymization, or reporting.
- Do not add database, auth, user accounts, upload storage, or deployment work.
- Do not commit sensitive call data.
- Do not regress the normal Cyrillic Russian API/transcription tests.

Acceptance criteria:
- Local UI can submit transcript text and local audio path into the accepted backend pipeline.
- Output is Russian manager-facing and readable.
- Tests pass locally.
- Manual text and audio UI checks are documented in the final report.

Report requirements:
- Return the result in this format:

Node: ui-transcript-audio-submission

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
  - `C:\CallEval_AI\tasks\reports\node_ui_transcript_audio_submission_report.md`
