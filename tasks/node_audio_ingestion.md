# Node Task: audio-ingestion

Read this task in a new Codex Desktop chat named `Node - Audio Ingestion` with workspace `C:\CallEval_AI`.

---

You are `node/audio-ingestion` in the CallEval AI project.

## Context

CallEval AI is a cleaner and more advanced successor to the previous Giper2 project. Start by reading these files:

- `README.md`
- `docs/architecture.md`
- `docs/task_protocol.md`
- `docs/giper2_research.md`
- `src/calleval_ai/domain.py`
- `src/calleval_ai/api.py`
- `prompts/node_template.md`

The current accepted MVP path is:

`Russian transcript text -> anonymization -> structured evaluation -> manager-facing report`

The next major step is to add audio ingestion as an upstream input path that can eventually produce a `Transcript` for the existing pipeline.

The project already has:

- domain schema;
- anonymization;
- evaluator;
- report generation;
- API boundary for text input.

This task should add the first audio-ingestion layer, but keep it narrow and realistic for the current project state.

## Goal

Create the first audio-ingestion module for CallEval AI.

This task should define a clean audio-input boundary and transcript production contract that fits the existing text-first pipeline.

## Boundaries

- Work only inside `src/calleval_ai/`, `tests/`, and documentation files directly related to this task.
- Reuse the existing `Transcript` and related domain models.
- Do not redesign anonymization, evaluator, reporting, or the text API.
- Do not add dashboard, database, authentication, queueing, semantic search, or external LLM logic.
- Keep dependencies minimal and explain them clearly if you add any.
- If ASR integration is not realistically runnable in the current environment, it is acceptable to add a small adapter abstraction and/or a stubbed local implementation with clear tests.

## Expected Implementation

Create an audio-ingestion module such as:

- `src/calleval_ai/audio_ingestion.py`

or, if cleaner:

- `src/calleval_ai/audio/__init__.py`
- `src/calleval_ai/audio/ingestion.py`

Implement a first narrow layer that should cover:

- validation of audio file path / input metadata;
- a clean transcript-production interface;
- a transcript result that maps into the existing domain `Transcript`.

Reasonable MVP approaches:

1. Preferred if feasible:
   - add a minimal ASR adapter abstraction with one local implementation boundary;
   - keep the actual transcription dependency optional and clearly isolated;
   - return `Transcript` with `speaker=unknown` or simple single-speaker behavior if diarization is not implemented.

2. Acceptable fallback if real ASR is not practical right now:
   - add an ingestion contract and a stub/local fake transcriber used for tests;
   - clearly define how a later real ASR implementation should plug in.

The important part is to establish the audio -> transcript contract cleanly without overbuilding.

If helpful, add public APIs such as:

- `transcribe_audio(path: str, language: str = "ru") -> Transcript`
- `validate_audio_input(path: str) -> None`

If you add a provider abstraction, keep it small and explicit.

## Tests

Add focused tests for the audio-ingestion layer. Examples:

- invalid or missing audio path is rejected clearly;
- a supported synthetic/stubbed transcription path returns a valid `Transcript`;
- transcript output uses the existing domain schema correctly;
- unsupported language or unsupported audio input is handled clearly.

Use synthetic/local examples only. Do not add real private call audio.

## Documentation

Update a short note in:

- `docs/architecture.md`

and, if useful, create:

- `docs/audio_ingestion.md`

Keep it short and practical.

## Verification

Run the relevant checks if possible:

```powershell
.venv\Scripts\python.exe -m pytest tests
```

If checks cannot run, report exactly what blocked verification.

## Report Back To Master

At the end:

- return the report in chat;
- also save the same report to `tasks/reports/node_audio_ingestion_report.md`.

Use this structure:

```text
Node: audio-ingestion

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
```
