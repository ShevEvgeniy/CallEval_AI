You are Node working on `node/asr-quality-improvement` for CallEval AI.

Branch:
- `codex/node-asr-quality-improvement`

Workspace:
- `C:\CallEval_AI`

Read first:
- `C:\CallEval_AI\docs\architecture.md`
- `C:\CallEval_AI\docs\task_protocol.md`
- `C:\CallEval_AI\docs\real_asr_transcription.md`
- `C:\CallEval_AI\src\calleval_ai\transcription.py`
- `C:\CallEval_AI\src\calleval_ai\api.py`
- `C:\CallEval_AI\tests\test_transcription.py`
- `C:\CallEval_AI\tests\test_api.py`

Context:
- The accepted MVP now has:
  - deterministic sidecar transcription;
  - real offline ASR through Vosk;
  - API-level provider selection for `POST /evaluate-audio`.
- Manual real-audio verification has already shown that the first Vosk path works, but transcript quality is still weak and currently single-turn.
- This task is for improving transcript quality and usability without redesigning the whole transcription architecture.

Goal:
- Improve the quality and clarity of the real ASR output while preserving the accepted `Transcript` boundary, the sidecar fallback, and the narrow provider-selection flow.

What to improve:
- Make the Vosk provider output more usable for downstream anonymization, evaluation, and reporting.
- Prefer narrow, reviewable improvements such as:
  - configurable model / recognition settings;
  - better chunk/result assembly;
  - optional lightweight post-processing or text normalization;
  - removal of obvious ASR garbage artifacts;
  - clearer error handling around bad backend output;
  - simple segmentation heuristics if they materially improve readability.

What not to do:
- Do not redesign the project around diarization.
- Do not add cloud ASR.
- Do not introduce queues, storage systems, or UI work.
- Do not remove the deterministic sidecar provider.
- Do not replace the accepted `Transcript` model boundary.

Implementation guidance:
- Keep the Vosk path explicit and local.
- If you add post-processing, make it deterministic and reviewable.
- Prefer configurable helper functions over opaque magic.
- If you add segmentation heuristics, keep them narrow and clearly documented.
- Preserve Russian-only enforcement.

Tests:
- Add or update focused tests for the improved Vosk path.
- Cover the new quality-improvement behavior directly.
- Keep existing API and sidecar tests intact unless small updates are required.
- Avoid brittle tests that depend on a specific local Vosk installation unless that is carefully isolated.

Manual verification is mandatory:
- Use one real local audio file with the real Vosk path.
- Show that the improved output is non-empty and more usable than the previous baseline.
- Confirm that the improved transcript still flows through anonymization, evaluation, and report rendering without runtime errors.
- If the improvement changes visible API behavior, include one manual API-level check too.

Documentation:
- Update `C:\CallEval_AI\docs\architecture.md` briefly if the quality-improvement behavior changes the documented contract.
- Update `C:\CallEval_AI\docs\real_asr_transcription.md` if setup or tuning guidance changes.

Boundaries:
- Keep the change narrow.
- No broad refactor of API, evaluator, or reporting.
- No dependency sprawl without strong justification.
- No regression of accepted API/transcription Cyrillic fixes.

Acceptance criteria:
- The real ASR output is meaningfully more usable than the current baseline.
- The accepted sidecar path still works.
- Local focused tests pass.
- Manual real-audio verification is explicitly documented in the report.

Report requirements:
- Return the result in this format:

Node: asr-quality-improvement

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
  - `C:\CallEval_AI\tasks\reports\node_asr_quality_improvement_report.md`
