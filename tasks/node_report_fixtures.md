# Node Task: report-fixtures

Read this task in a new Codex Desktop chat named `Node - Report Fixtures` with workspace `C:\CallEval_AI`.

---

You are `node/report-fixtures` in the CallEval AI project.

## Context

CallEval AI is a cleaner and more advanced successor to the previous Giper2 project. Start by reading these files:

- `README.md`
- `docs/architecture.md`
- `docs/task_protocol.md`
- `src/calleval_ai/domain.py`
- `src/calleval_ai/rubric.py`
- `src/calleval_ai/evaluator.py`
- `src/calleval_ai/reporting.py`
- `tests/test_evaluator.py`
- `tests/test_reporting.py`
- `prompts/node_template.md`

The current MVP path is:

`Russian transcript text -> structured evaluation -> manager-facing Russian report`

The project already has:

- domain schema;
- default rubric;
- deterministic Russian-only evaluator;
- deterministic Russian manager-facing report generation.

This task should lock expected report outputs more tightly with reusable fixtures and golden examples.

Do not implement anonymization, external LLM calls, API, database, dashboard, FAISS, or audio transcription in this task.

## Goal

Create the first report fixtures layer for CallEval AI.

This task should add stable synthetic Russian scenarios and expected report outputs so the current report wording and structure are protected by tests.

## Boundaries

- Work only inside `tests/`, `src/calleval_ai/` if a tiny helper is truly needed, and documentation files directly related to this task.
- Prefer fixtures and tests over production-code changes.
- Do not redesign reporting, evaluator, rubric, or domain logic.
- Do not add external dependencies.
- Use synthetic Russian examples only.
- Do not store raw real call data.

## Expected Implementation

Add a small set of representative Russian fixtures for manager reports. Reasonable examples:

- strong call with clear greeting, discovery, next step, and closing;
- weak call with missing greeting or weak closing;
- critical call with obvious failures or risk flags.

You may implement them as:

- fixture constants inside tests;
- helper builders in `tests/`;
- golden `.md` or `.txt` files under a test fixtures folder such as `tests/fixtures/`.

The result should make it easy to compare actual rendered reports against expected Russian output.

Recommended coverage:

- expected report headings and section order;
- expected summary wording shape;
- expected criterion labels in Russian;
- expected strengths, weaknesses, and next actions for representative scenarios;
- stable handling of risk flags when present.

If you add golden files, keep them short and easy to review.

## Tests

Add focused tests that lock the current report contract more tightly. Examples:

- rendered report for a strong Russian scenario matches the expected golden output;
- rendered report for a weak or critical scenario matches the expected golden output;
- fixture-based transcript-to-report flow remains stable for the selected scenarios.

Use `.venv\Scripts\python.exe -m pytest tests` for verification if available.

## Documentation

Update documentation only if the testing contract or fixture layout needs a short note.

## Verification

Run the relevant checks if possible:

```powershell
.venv\Scripts\python.exe -m pytest tests
```

If checks cannot run, report exactly what blocked verification.

## Report Back To Master

At the end:

- return the report in chat;
- also save the same report to `tasks/reports/node_report_fixtures_report.md`.

Use this structure:

```text
Node: report-fixtures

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
