# Node Task: result-history-api-ui-trigger

## Context

CallEval AI now has a local result-history export helper in `src/calleval_ai/result_history.py`.

It can persist:

- anonymized transcript text;
- structured evaluation result;
- report summary;
- rendered manager report;
- manifest metadata.

Right now export is explicit and manual. The next step is to add a narrow opt-in trigger from the accepted local API/UI flow.

This node must stay local and dependency-light. It must not introduce a database.

## Branch

Use branch:

`codex/node-result-history-api-ui-trigger`

## Goal

Add an opt-in result-history export trigger to the local API/UI flow.

## Required Work

- Reuse the existing `result_history` helper; do not reimplement file export logic.
- Add a narrow opt-in export path for successful evaluation responses.
- Keep export disabled by default.
- Support explicit enabling through a local request field, query parameter, or similarly narrow mechanism.
- Return enough metadata for the caller to know where the bundle was written.
- Update the local UI flow so an operator can opt in to export when running a text or audio evaluation.
- Keep the behavior local-only and file-based.
- Add focused tests for:
  - export not triggered by default;
  - export triggered explicitly;
  - export metadata included in the response/UI result;
  - failure handling if export fails after evaluation succeeds.
- Update docs for the new opt-in export trigger.
- Do not add a database, background worker, auth, or dashboard.

## Suggested Files

You may create or update:

- `src/calleval_ai/api.py`
- `src/calleval_ai/ui.py`
- `tests/test_api.py`
- `tests/test_ui.py`
- `docs/result_history.md`
- `tasks/reports/node_result_history_api_ui_trigger_report.md`

Keep changes narrow.

## Acceptance Criteria

- Result export remains disabled by default.
- Successful explicit export uses the existing local bundle helper.
- API and UI can surface export metadata when export is requested.
- The full test suite passes:

```powershell
.venv\Scripts\python.exe -m pytest tests
```

- No private audio/model/checkpoint files are added to Git.
- No mojibake appears in modified Russian text.

## Report File

At the end, write the Node report to:

`C:\CallEval_AI\tasks\reports\node_result_history_api_ui_trigger_report.md`

The report must include:

- changed files;
- implemented work;
- exact verification commands and results;
- example API/UI export trigger usage;
- risks / open questions;
- recommended next node.
