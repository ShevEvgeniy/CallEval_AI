# Node Task: dev-packaging

## Context

CallEval AI already has:

- a working `src/` layout;
- local API and UI entry points;
- deterministic ASR quality CLI;
- anonymization evaluation CLI;
- a passing test suite.

Current friction:

- local module commands often require `PYTHONPATH=src`;
- there is no minimal packaging/dev-environment metadata yet.

This node should improve developer ergonomics without changing the current architecture.

## Branch

Use branch:

`codex/node-dev-packaging`

## Goal

Add minimal packaging and dev-environment metadata so local commands and tests can run repeatably without manual `PYTHONPATH=src` setup.

## Required Work

- Add minimal Python project metadata, preferably with `pyproject.toml`.
- Support editable install for local development.
- Add or document dev dependencies needed for the current project workflow.
- Keep packaging lightweight; do not introduce unnecessary tools.
- Preserve the current `src/` layout.
- Ensure local commands can be run after editable install, for example:
  - `python -m calleval_ai.asr_quality_report ...`
  - `python -m calleval_ai.anonymization_eval ...`
- Update docs with the minimal local setup steps.
- Do not add Docker, CI pipelines, or deployment infrastructure in this node.
- Do not redesign runtime architecture.

## Suggested Files

You may create or update:

- `pyproject.toml`
- `README.md`
- `docs/dev_setup.md`
- `tasks/reports/node_dev_packaging_report.md`

If truly needed, you may also add a minimal lock or requirements file, but keep the setup simple.

## Acceptance Criteria

- The project has minimal package metadata suitable for editable install.
- Local setup steps are documented clearly.
- After editable install, CLI module commands no longer require manual `PYTHONPATH=src`.
- The full test suite passes:

```powershell
.venv\Scripts\python.exe -m pytest tests
```

- No mojibake appears in modified Russian text.
- No unrelated refactors are mixed into this node.

## Report File

At the end, write the Node report to:

`C:\CallEval_AI\tasks\reports\node_dev_packaging_report.md`

The report must include:

- changed files;
- implemented work;
- exact verification commands and results;
- editable install command used;
- example module command run without `PYTHONPATH`;
- risks / open questions;
- recommended next node.
