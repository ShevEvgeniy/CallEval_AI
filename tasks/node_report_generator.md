# Node Task: report-generator

Read this task in a new Codex Desktop chat named `Node - Report Generator` with workspace `C:\CallEval_AI`.

---

You are `node/report-generator` in the CallEval AI project.

## Context

CallEval AI is a cleaner and more advanced successor to the previous Giper2 project. Start by reading these files:

- `README.md`
- `docs/architecture.md`
- `docs/task_protocol.md`
- `docs/giper2_research.md`
- `src/calleval_ai/domain.py`
- `src/calleval_ai/rubric.py`
- `src/calleval_ai/evaluator.py`
- `prompts/node_template.md`

The current MVP path is:

`Russian transcript text -> structured evaluation by rubric -> manager-facing report`

The project already has:

- strict domain models;
- a reusable evaluation rubric;
- a deterministic Russian-only evaluation engine.

This task should build the first report-generation layer on top of the accepted evaluation result.

Do not implement anonymization, external LLM calls, API, database, dashboard, FAISS, or audio transcription in this task.

## Goal

Create the first report generator for CallEval AI.

This task should define logic that converts a `CallEvaluationResult` into:

- a `ReportSummary`;
- a manager-facing text or Markdown report suitable for review and coaching.

The generator should stay deterministic, simple, and readable.

## Boundaries

- Work only inside `src/calleval_ai/`, `tests/`, and documentation files directly related to this task.
- Reuse the existing domain, rubric, and evaluator modules instead of redefining them.
- Do not redesign the evaluator or rubric.
- Keep the report logic deterministic and text-based.
- Do not add FastAPI, UI, database, audio, FAISS, or external model integration.
- Do not add heavy dependencies. Prefer standard library only unless there is a clear reason.
- Do not store raw real call data.

## Expected Implementation

Create a report-generation module such as:

- `src/calleval_ai/reporting.py`

or, if cleaner:

- `src/calleval_ai/reporting/__init__.py`
- `src/calleval_ai/reporting/generator.py`

Implement a narrow report layer that can:

- derive `OverallStatus` from `CallEvaluationResult`;
- build `ReportSummary` with:
  - short summary;
  - strengths;
  - weaknesses;
  - next actions;
- render a manager-facing report as plain text or Markdown.

Reasonable MVP behavior:

- strengths come from passed criteria with meaningful evidence;
- weaknesses come from failed or partial criteria;
- next actions come from recommendations and missing elements;
- overall status is derived conservatively from total percentage, critical failures, and risk flags;
- the rendered report is readable by a manager without needing to inspect raw criterion objects.

If helpful, add a clear public API such as:

- `build_report_summary(evaluation: CallEvaluationResult) -> ReportSummary`
- `render_manager_report(evaluation: CallEvaluationResult, summary: ReportSummary | None = None) -> str`
- `evaluate_and_render_report(transcript: Transcript) -> str`

Keep the design simple. The output of this task is report generation, not export files or UI screens.

## Tests

Add focused tests for the report layer. Examples:

- a strong evaluation produces a non-empty summary with strengths;
- failed critical criteria push the overall status toward `needs_attention` or `critical`;
- rendered output includes call id, total score, summary text, strengths, weaknesses, and next actions;
- next actions are derived consistently from recommendations or missing elements;
- report generation works on synthetic evaluation data and, if you choose, on evaluator output from a small Russian transcript.

Use synthetic data only.

## Documentation

Update a small documentation note if needed, for example:

- `docs/architecture.md`

or create:

- `docs/report_generation.md`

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
- also save the same report to `tasks/reports/node_report_generator_report.md`.

Use this structure:

```text
Node: report-generator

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
