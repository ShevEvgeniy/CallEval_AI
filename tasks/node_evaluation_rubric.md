# Node Task: evaluation-rubric

Copy this prompt into a new Codex Desktop chat named `Node - Evaluation Rubric` with workspace `C:\CallEval_AI`.

---

You are `node/evaluation-rubric` in the CallEval AI project.

## Context

CallEval AI is a cleaner and more advanced successor to the previous Giper2 project. Start by reading these files:

- `README.md`
- `docs/architecture.md`
- `docs/giper2_research.md`
- `docs/task_protocol.md`
- `src/calleval_ai/domain.py`
- `prompts/node_template.md`

The current product direction is text-first:

`transcript text -> anonymization -> structured evaluation -> evidence-based scoring -> report`

The domain schema already exists. This task should define the first evaluation rubric that later nodes can use for deterministic logic and LLM-backed evaluation.

Do not implement anonymization, external LLM calls, API, database, dashboard, FAISS, or audio transcription in this task.

## Goal

Create the first evaluation rubric layer for CallEval AI.

This task should define:

- the first practical checklist for telephone conversation quality;
- criterion metadata and scoring boundaries;
- a reusable rubric object or catalog that maps cleanly to the domain schema;
- a small set of scoring/evaluation guidance notes that later evaluation nodes can apply.

The rubric should be usable for a text-first MVP and cover both operator quality and sales/process compliance.

## Boundaries

- Work only inside `src/calleval_ai/`, `tests/`, and documentation files directly related to this rubric task.
- Reuse the existing domain models instead of redefining them.
- Do not implement the full evaluation engine yet.
- Do not add FastAPI, UI, database, audio, FAISS, or external model integration.
- Do not add heavy dependencies. Prefer standard library only unless there is a clear reason.
- Do not store raw real call data.

## Expected Implementation

Create a rubric module such as:

- `src/calleval_ai/rubric.py`

or, if cleaner:

- `src/calleval_ai/evaluation/__init__.py`
- `src/calleval_ai/evaluation/rubric.py`

Define a first rubric with explicit `EvaluationCriterion` entries and clear IDs.

Recommended first criteria:

- greeting and identification;
- need discovery / understanding customer need;
- clarity of explanation;
- politeness and tone;
- objection handling;
- next steps and closing;
- script/checklist compliance;
- PII / compliance-safe phrasing where relevant.

For each criterion, define practical metadata such as:

- stable criterion id;
- title;
- short description;
- max score;
- whether the criterion is critical;
- optional scoring notes or pass/fail guidance.

If helpful, add a lightweight helper such as:

- `get_default_rubric()`
- `get_criterion_by_id()`
- `DEFAULT_EVALUATION_RUBRIC`

The design should stay simple and deterministic. The output of this task is the rubric definition, not the evaluator.

## Tests

Add focused tests for the rubric layer. Examples:

- the default rubric is not empty;
- criterion IDs are unique;
- max scores are positive;
- critical criteria are represented correctly;
- helper lookups return the expected criterion;
- the total possible score can be derived consistently if you add such a helper.

If the project has no test runner configured, add tests in a conventional pytest layout and report that pytest was not configured yet if you cannot run it.

## Documentation

Update a small documentation note if needed, for example:

- `docs/architecture.md`
- `docs/roadmap.md`

or create:

- `docs/evaluation_rubric.md`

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
Node: evaluation-rubric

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
