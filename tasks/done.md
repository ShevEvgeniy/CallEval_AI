# Done

## 2026-04-08

- Created initial project organization for CallEval AI.
- Added Master/Node workflow documents.
- Added roadmap, backlog, and task protocol.
- Accepted `node/domain-schema`.
- Added strict domain schema models for transcripts, anonymization entities, evaluation results, and manager-facing summaries.
- Added focused schema tests and short domain schema documentation.
- Accepted `node/evaluation-rubric`.
- Added a reusable default evaluation rubric with guidance, score weights, critical criteria, and lookup helpers.
- Added focused rubric tests and short rubric documentation.
- Accepted `node/evaluation-engine`.
- Added a deterministic Russian-only evaluation engine for the text-first MVP.
- Added evaluator tests and confirmed the current suite passes in the local `.venv` with `pytest`.
- Accepted `node/report-generator`.
- Added a deterministic Russian manager-facing report layer with summary building and Markdown rendering.
- Added report-generation tests and confirmed the current suite passes in the local `.venv` with `pytest`.
- Accepted `node/report-fixtures`.
- Added reusable synthetic Russian report fixtures and golden Markdown outputs for strong, weak, and critical manager-report scenarios.
- Added fixture-based report tests and confirmed the current suite passes in the local `.venv` with `pytest`.
