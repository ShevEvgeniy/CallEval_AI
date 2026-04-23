# Node Task: result-history-export

## Context

CallEval AI already has:

- transcript evaluation;
- anonymization;
- manager report rendering;
- local API and UI;
- text and audio evaluation paths;
- ASR/anonymization evaluation utilities;
- minimal dev packaging.

What is still missing is a narrow way to persist and export generated evaluation results for later inspection.

This node should stay file-based and local. It must not introduce a database.

## Branch

Use branch:

`codex/node-result-history-export`

## Goal

Add a minimal local result-history export path for completed evaluation results.

## Required Work

- Add a narrow file-based export/history module for evaluation outputs.
- Support saving key artifacts from an evaluation run, for example:
  - call id;
  - timestamp;
  - anonymized transcript;
  - structured evaluation result;
  - report summary;
  - rendered manager report.
- Use a stable local directory layout under a safe project path such as `data/exports/` or similar.
- Prefer JSON for structured output and Markdown or text for the manager report where useful.
- Add deterministic filename/path rules.
- Add tests for:
  - export path generation;
  - file writing;
  - overwrite or collision policy;
  - UTF-8 Russian text preservation.
- Update docs with the local export workflow.
- Keep this node local-only and dependency-light.
- Do not add a database, queue, cloud storage, auth, or web dashboard.
- Do not add private call recordings to Git.

## Suggested Files

You may create or update:

- `src/calleval_ai/result_history.py`
- `tests/test_result_history.py`
- `docs/result_history.md`
- `tasks/reports/node_result_history_export_report.md`

If needed, you may also update API/UI docs to mention the export path, but keep the implementation narrow.

## Acceptance Criteria

- A local result-history export helper exists.
- Exported files are deterministic and UTF-8 safe.
- Automated tests cover the export behavior without external services.
- The full test suite passes:

```powershell
.venv\Scripts\python.exe -m pytest tests
```

- No private audio/model/checkpoint files are added to Git.
- No mojibake appears in modified Russian text.

## Report File

At the end, write the Node report to:

`C:\CallEval_AI\tasks\reports\node_result_history_export_report.md`

The report must include:

- changed files;
- implemented work;
- exact verification commands and results;
- example exported file layout;
- risks / open questions;
- recommended next node.
