# CallEval AI

CallEval AI is a project for AI-assisted evaluation and analysis of telephone conversations.

The project is organized around a Master/Node workflow:

- Master defines architecture, plans work, creates tasks, reviews results, and integrates changes.
- Node agents handle one narrow implementation task at a time and report back with changed files, verification steps, and open risks.

## Current Structure

- `docs/` - architecture, roadmap, decisions, and workflow rules.
- `tasks/` - backlog, active tasks, and completed tasks.
- `prompts/` - reusable prompts for Master and Node work.
- `src/` - project source code.
- `tests/` - automated tests.
- `data/` - local sample and anonymized data. Do not commit sensitive call records.

## First Goal

Build a minimal pipeline:

1. Accept a text transcript of a phone conversation.
2. Evaluate it by quality criteria.
3. Produce a structured report with scores, comments, and improvement suggestions.

## Dev Environment

For local development, create a virtual environment and install the project in editable mode:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install wheel
.venv\Scripts\python.exe -m pip install --no-build-isolation -r requirements-dev.txt
```

This installs the package from `src/` and the current development dependency set, so local module commands no longer need `PYTHONPATH=src`.

Run the test suite with:

```powershell
.venv\Scripts\python.exe -m pytest tests
```

Example module commands after editable install:

```powershell
.venv\Scripts\python.exe -m calleval_ai.asr_quality_report --help
.venv\Scripts\python.exe -m calleval_ai.anonymization_eval --help
```

See [docs/dev_setup.md](docs/dev_setup.md) for the minimal local setup and verification flow.

## Local Result History

Completed evaluation results can be exported to deterministic local bundles under `data/exports/` with the `calleval_ai.result_history` helper.

See [docs/result_history.md](docs/result_history.md) for the export layout and usage example.
