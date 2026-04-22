# Node Task: api

Read this task in a new Codex Desktop chat named `Node - API` with workspace `C:\CallEval_AI`.

---

You are `node/api` in the CallEval AI project.

## Context

CallEval AI is a cleaner and more advanced successor to the previous Giper2 project. Start by reading these files:

- `README.md`
- `docs/architecture.md`
- `docs/task_protocol.md`
- `docs/giper2_research.md`
- `src/calleval_ai/domain.py`
- `src/calleval_ai/anonymization.py`
- `src/calleval_ai/evaluator.py`
- `src/calleval_ai/reporting.py`
- `prompts/node_template.md`

The current accepted MVP path is:

`Russian transcript text -> anonymization -> structured evaluation -> manager-facing report`

The project already has:

- domain schema;
- anonymization;
- deterministic evaluator;
- deterministic report generation.

This task should expose that accepted text-first pipeline through a narrow API boundary.

Do not implement audio transcription, database persistence, dashboard, semantic search, authentication, or external LLM calls in this task.

## Goal

Create the first API layer for CallEval AI.

This task should define a minimal service boundary that accepts Russian transcript text, runs the current text-first pipeline, and returns structured output.

## Boundaries

- Work only inside `src/calleval_ai/`, `tests/`, and documentation files directly related to this task.
- Reuse the existing anonymization, evaluator, and reporting modules instead of redefining them.
- Keep the API narrow and local to the current MVP.
- Do not add database, auth, queueing, audio, FAISS, or external model integration.
- Keep dependencies minimal. If FastAPI is added, explain it clearly and keep the rest lightweight.
- Use synthetic examples only in tests.

## Expected Implementation

Create an API module such as:

- `src/calleval_ai/api.py`

or, if cleaner:

- `src/calleval_ai/api/__init__.py`
- `src/calleval_ai/api/app.py`

Implement a small API around the existing pipeline.

Reasonable MVP endpoints:

- `GET /health`
- `POST /evaluate-text`

Expected `POST /evaluate-text` behavior:

- accept transcript text and required minimal metadata such as `call_id` and `language`;
- reject unsupported languages clearly;
- build a `Transcript`;
- anonymize the transcript;
- evaluate the anonymized transcript;
- build the manager-facing report;
- return structured JSON including at least:
  - anonymized transcript text or turns;
  - detected entities;
  - evaluation result;
  - report summary;
  - rendered manager report.

Keep the API deterministic and transparent.

If helpful, add small request/response models for the API boundary.

## Tests

Add focused tests for the API layer. Examples:

- `GET /health` returns a healthy status;
- `POST /evaluate-text` returns structured output for a synthetic Russian transcript;
- unsupported language is rejected clearly;
- the response includes anonymized content, evaluation data, and rendered report.

Use `.venv\Scripts\python.exe -m pytest tests` for verification if available.

## Documentation

Update a short note in:

- `docs/architecture.md`

and, if useful, create:

- `docs/api.md`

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
- also save the same report to `tasks/reports/node_api_report.md`.

Use this structure:

```text
Node: api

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
