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

For local test runs, create a virtual environment and install the development dependencies:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

Run the test suite with:

```powershell
.venv\Scripts\python.exe -m pytest tests
```
