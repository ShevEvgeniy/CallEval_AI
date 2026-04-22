# Node Task: anonymization

Read this task in a new Codex Desktop chat named `Node - Anonymization` with workspace `C:\CallEval_AI`.

---

You are `node/anonymization` in the CallEval AI project.

## Context

CallEval AI is a cleaner and more advanced successor to the previous Giper2 project. Start by reading these files:

- `README.md`
- `docs/architecture.md`
- `docs/task_protocol.md`
- `docs/giper2_research.md`
- `src/calleval_ai/domain.py`
- `src/calleval_ai/evaluator.py`
- `src/calleval_ai/reporting.py`
- `prompts/node_template.md`

The current MVP path is:

`Russian transcript text -> anonymization -> structured evaluation -> manager-facing report`

The project already has:

- domain schema;
- default rubric;
- deterministic Russian-only evaluator;
- deterministic Russian manager-facing report generation.

This task should build the first anonymization layer for Russian transcript text before further expansion of the pipeline.

Do not implement audio transcription, API, database, dashboard, FAISS, or external LLM calls in this task.

## Goal

Create the first anonymization module for CallEval AI.

This task should define deterministic text anonymization that:

- accepts transcript text or a `Transcript`;
- detects a practical first set of Russian PII/sensitive entities;
- returns anonymized text and/or anonymized transcript content;
- records detected entities using the existing `PiiEntity` domain model where appropriate.

The MVP should be conservative, deterministic, and safe.

## Boundaries

- Work only inside `src/calleval_ai/`, `tests/`, and documentation files directly related to this task.
- Reuse the existing domain models instead of redefining them.
- Keep the logic deterministic and rule-based.
- Do not add external model calls.
- Do not add FastAPI, UI, database, audio, FAISS, or external model integration.
- Do not add heavy dependencies. Prefer standard library only unless there is a clear reason.
- Use synthetic Russian examples only.
- Do not store raw real call data.

## Expected Implementation

Create an anonymization module such as:

- `src/calleval_ai/anonymization.py`

or, if cleaner:

- `src/calleval_ai/anonymization/__init__.py`
- `src/calleval_ai/anonymization/masking.py`

Implement a narrow deterministic anonymizer for the MVP.

Reasonable first coverage:

- phone numbers;
- email;
- address-like phrases where practical;
- order number / identifier-like patterns where practical;
- obvious person-name placeholders only if the rule is conservative enough;
- optional support for brand/model masking if it can be done without overmatching.

Recommended behavior:

- replace detected values with stable placeholders such as `[PHONE]`, `[EMAIL]`, `[ADDRESS]`, `[ORDER_NUMBER]`, `[NAME]`;
- expose detected entities as `PiiEntity` objects when useful;
- keep output deterministic and reviewable;
- avoid aggressive masking that destroys most of the transcript meaning.

If helpful, add a public API such as:

- `anonymize_text(text: str) -> tuple[str, tuple[PiiEntity, ...]]`
- `anonymize_transcript(transcript: Transcript) -> tuple[Transcript, tuple[PiiEntity, ...]]`

If transcript anonymization is implemented, keep the call structure and speaker information intact while replacing sensitive text inside turns.

## Tests

Add focused tests for anonymization. Examples:

- phone number is masked consistently;
- email is masked;
- repeated sensitive value is masked consistently;
- returned `PiiEntity` objects contain expected placeholder/type information;
- transcript anonymization preserves speaker roles and turn count;
- non-sensitive Russian text is not overmasked.

Use synthetic Russian examples only.

## Documentation

Update a small documentation note if needed, for example:

- `docs/architecture.md`

or create:

- `docs/anonymization.md`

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
- also save the same report to `tasks/reports/node_anonymization_report.md`.

Use this structure:

```text
Node: anonymization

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
