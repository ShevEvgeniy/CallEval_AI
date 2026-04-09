# Node Task: evaluation-engine

Copy this prompt into a new Codex Desktop chat named `Node - Evaluation Engine` with workspace `C:\CallEval_AI`.

---

You are `node/evaluation-engine` in the CallEval AI project.

## Context

CallEval AI is a cleaner and more advanced successor to the previous Giper2 project. Start by reading these files:

- `README.md`
- `docs/architecture.md`
- `docs/giper2_research.md`
- `docs/task_protocol.md`
- `src/calleval_ai/domain.py`
- `src/calleval_ai/rubric.py`
- `prompts/node_template.md`

The current product direction is text-first:

`transcript text -> anonymization -> structured evaluation -> evidence-based scoring -> report`

The domain schema and default rubric already exist. This task should implement the first deterministic evaluation engine that converts a transcript plus rubric into structured criterion results.

Do not implement anonymization, external LLM calls, API, database, dashboard, FAISS, or audio transcription in this task.

## Goal

Create the first evaluation engine layer for CallEval AI.

This task should define deterministic evaluation logic that:

- accepts a `Transcript`;
- evaluates it against the default rubric;
- produces `CriterionResult` objects with score, status, evidence, missing elements, and comments where possible;
- produces a `CallEvaluationResult`.

The MVP engine does not need to be smart or complete. It should be rule-based, conservative, and transparent.

## Boundaries

- Work only inside `src/calleval_ai/`, `tests/`, and documentation files directly related to this task.
- Reuse the existing domain and rubric modules instead of redefining them.
- Keep the logic deterministic and text-based.
- Do not add external model calls or prompt execution.
- Do not add FastAPI, UI, database, audio, FAISS, or external model integration.
- Do not add heavy dependencies. Prefer standard library only unless there is a clear reason.
- Do not store raw real call data.

## Expected Implementation

Create an evaluation engine module such as:

- `src/calleval_ai/evaluator.py`

or, if cleaner:

- `src/calleval_ai/evaluation/__init__.py`
- `src/calleval_ai/evaluation/engine.py`

Implement a narrow deterministic engine for the default rubric.

Reasonable MVP behavior:

- detect basic greeting/identification signals near the start of the call;
- detect need-discovery questions;
- detect presence or absence of clear closing/next-step phrases near the end;
- detect at least simple script/checklist coverage with transparent heuristics;
- support `not_applicable` status where the rubric guidance already allows it;
- attach evidence quotes using transcript turns;
- record missing elements when the evidence is incomplete or absent.

It is acceptable to use simple keyword and structural heuristics for this task.

If helpful, add a clear public API such as:

- `evaluate_transcript(transcript: Transcript) -> CallEvaluationResult`
- `evaluate_with_rubric(transcript: Transcript, rubric: EvaluationRubric) -> CallEvaluationResult`

If some criteria are not yet realistically scorable, handle them conservatively and explain the rule in comments or docs.

## Tests

Add focused tests for the evaluation engine. Examples:

- a transcript with a greeting and closing produces non-zero results for those criteria;
- a transcript with no greeting yields a failed greeting result;
- an objection-free transcript can produce `not_applicable` for objection handling;
- evidence quotes and turn indexes are attached correctly;
- the returned `CallEvaluationResult` aggregates criterion results consistently.

Use small synthetic transcript fixtures only.

If the project has no test runner configured, add tests in a conventional pytest layout and report that pytest was not configured yet if you cannot run it.

## Documentation

Update a small documentation note if needed, for example:

- `docs/architecture.md`

or create:

- `docs/evaluation_engine.md`

Keep it short and practical.

## Verification

Run the relevant checks if possible:

```powershell
pytest
```

If pytest or dependencies are not installed, do not install heavy dependencies without approval. Report exactly what blocked verification.

## Report Back To Master

At the end:

- return this structure in chat;
- also save the same report to `tasks/reports/node_evaluation_engine_report.md`.

Use this structure:

```text
Node: evaluation-engine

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
