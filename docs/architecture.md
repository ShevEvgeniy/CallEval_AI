# Architecture

## Project Name

CallEval AI

## Purpose

CallEval AI evaluates telephone conversations with AI and produces structured feedback for quality control, sales coaching, and process improvement.

## Master/Node Workflow

Master is the project control loop. It is responsible for:

- keeping the architecture coherent;
- maintaining the roadmap and backlog;
- creating narrow Node tasks;
- reviewing Node output;
- integrating accepted changes.

Node agents are execution loops. Each Node is responsible for one bounded task and should avoid unrelated changes.

## Initial Functional Modules

1. Transcript input
   Accept text transcripts of telephone conversations.

2. Evaluation engine
   Evaluate conversation quality by defined criteria.

3. Report generator
   Produce structured evaluation output.

4. Anonymization
   Remove or mask personal data before analysis where needed.

5. Storage and history
   Keep results and metadata for later review.

6. UI or operator interface
   Provide a simple way to submit calls and inspect results.

## Initial Evaluation Criteria

- greeting and identification;
- understanding customer needs;
- clarity of explanation;
- politeness and tone;
- objection handling;
- next steps and closing;
- compliance with required script or checklist.

## Constraints

- Do not store sensitive call data in Git.
- Keep tasks narrow and reviewable.
- Add tests when behavior becomes reusable or business-critical.

## Giper2 Research

CallEval AI is a cleaner successor to the earlier Giper2 project. The most relevant reference implementation is:

`C:\Users\shive\OneDrive\Документы\Secretary_with_anonymization\Giper2\students\shamaraev_dmitry\giper`

See `docs/giper2_research.md` for the full decomposition.

## Target Pipeline

Stage 1 should be text-first:

1. Transcript input.
2. Anonymization and PII safety checks.
3. Structured evaluation by rubric.
4. Evidence-based scoring.
5. Manager-facing report.

## Current Text-First Evaluation Contract

The first reusable rubric layer lives in `src/calleval_ai/rubric.py`.

It defines:

- a default call-quality rubric for telephone conversations;
- stable criterion ids and score weights;
- critical criteria that later nodes can treat as higher-risk failures;
- deterministic guidance notes for full, partial, zero, and optional not-applicable scoring.

This module is intentionally limited to rubric definition. It does not implement the evaluation engine, anonymization, report rendering, or external model calls.

The first deterministic evaluation engine now lives in `src/calleval_ai/evaluator.py`.

Current MVP engine behavior:

- evaluates a `Transcript` against the default rubric;
- supports Russian transcripts only (`Transcript.language="ru"`) and fails fast for other languages;
- uses transparent Russian keyword and turn-position heuristics only;
- returns `CriterionResult` entries with score, status, evidence, missing elements, and comments;
- marks some criteria as `not_applicable` when the transcript does not contain the relevant scenario, such as objections or operator-side PII handling;
- keeps `not_applicable` conservative by assigning zero score instead of awarding full points automatically.

Later stages can add:

- audio ingestion and ASR;
- ASR version comparison with WER/CER;
- FastAPI endpoints;
- database persistence;
- dashboard;
- semantic search/RAG;
- Docker CPU/GPU deployment.

The first deterministic report layer now lives in `src/calleval_ai/reporting.py`.

Current MVP report behavior:

- derives `OverallStatus` conservatively from total score, critical failures, and risk flags;
- converts `CallEvaluationResult` into `ReportSummary`;
- renders a manager-facing Markdown report with overview, strengths, weaknesses, next actions, and criterion breakdown;
- stays text-based and deterministic, with no UI/export/backend dependencies.
