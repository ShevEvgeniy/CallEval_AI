# Node Task: domain-schema

Copy this prompt into a new Codex Desktop chat named `Node - Domain Schema` with workspace `C:\CallEval_AI`.

---

You are `node/domain-schema` in the CallEval AI project.

## Context

CallEval AI is a cleaner and more advanced successor to the previous Giper2 project. Start by reading these files:

- `README.md`
- `docs/architecture.md`
- `docs/giper2_research.md`
- `docs/task_protocol.md`
- `prompts/node_template.md`

The first product direction is text-first:

`transcript text -> anonymization -> structured evaluation -> evidence-based scoring -> report`

Do not implement audio transcription, API, database, dashboard, FAISS, or external LLM calls in this task.

## Goal

Create the first domain schema layer for CallEval AI.

This task should define strict Python models for:

- conversation transcript;
- transcript turn/replica;
- speaker role;
- PII/anonymization entity;
- evaluation criterion/checklist item;
- evidence quote;
- criterion evaluation result;
- full call evaluation result;
- manager-facing report summary.

## Boundaries

- Work only inside `src/calleval_ai/`, `tests/`, and documentation files directly related to this schema task.
- Do not change old Giper2 folders or any files outside `C:\CallEval_AI`.
- Do not add FastAPI, database, UI, audio, FAISS, or external model integration.
- Do not store raw real call data.
- If you add dependencies, keep them minimal and explain why. Prefer standard library dataclasses first unless Pydantic is already configured in this project.

## Expected Implementation

Create a domain module such as:

- `src/calleval_ai/domain.py`

or, if cleaner:

- `src/calleval_ai/domain/__init__.py`
- `src/calleval_ai/domain/models.py`

Define models with clear fields and validation-friendly structure.

Recommended concepts:

- `SpeakerRole`: `operator`, `client`, `system`, `unknown`
- `TranscriptTurn`: speaker, text, optional start/end seconds, optional confidence
- `Transcript`: call_id, language, turns, optional source
- `PiiEntity`: type, value or placeholder, optional start/end offsets, confidence
- `EvaluationCriterion`: id, title, description, max_score, critical flag
- `Evidence`: turn index, quote, speaker, optional start/end seconds
- `CriterionResult`: criterion_id, score, max_score, status, evidence, missing_elements, comment, confidence
- `CallEvaluationResult`: call_id, total_score, max_score, percentage, criterion_results, risk_flags, recommendations
- `ReportSummary`: call_id, overall_status, short_summary, strengths, weaknesses, next_actions

The exact names can differ if you choose a cleaner design, but keep the semantic coverage.

## Tests

Add focused tests for the domain schema. Examples:

- transcript rejects empty turns or empty text where appropriate;
- scores cannot exceed max score;
- percentage is calculated correctly;
- evidence keeps quote and turn index;
- a minimal valid evaluation result can be created.

If the project has no test runner configured, add tests in a conventional pytest layout and report that pytest was not configured yet if you cannot run it.

## Documentation

Update a small documentation note if needed, for example:

- `docs/architecture.md`

or create:

- `docs/domain_schema.md`

Keep it short and practical.

## Verification

Run the relevant checks if possible:

```powershell
pytest
```

If pytest or dependencies are not installed, do not install heavy dependencies without approval. Report exactly what blocked verification.

## Report Back To Master

At the end, return this structure:

```text
Node: domain-schema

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
