# Node Report: result-history-api-ui-trigger

## Changed Files

- `src/calleval_ai/api.py`
- `src/calleval_ai/ui.py`
- `tests/test_api.py`
- `tests/test_ui.py`
- `docs/result_history.md`

## Implemented Work

- Added an explicit API opt-in field: `export_result_history: true`.
- Added optional API override field: `result_history_export_root`.
- Reused `calleval_ai.result_history.export_result_bundle` instead of duplicating export logic.
- Kept export disabled by default for both text and audio evaluation flows.
- Added `result_history_export` metadata to successful API responses.
- Kept evaluation success responses intact when export fails after evaluation; export failure is returned as metadata instead of converting the whole request into an API/UI failure.
- Added local UI checkboxes for text and audio evaluation to trigger export explicitly.
- Added UI result rendering for export success and export failure details.

## Verification

Command:

```powershell
.venv\Scripts\python.exe -m pytest tests\test_api.py tests\test_ui.py
```

Result:

- `21 passed`

Command:

```powershell
.venv\Scripts\python.exe -m pytest tests
```

Result:

- `119 passed`

## Example API/UI Export Trigger Usage

API example:

```json
{
  "call_id": "call-api-export-1",
  "language": "ru",
  "transcript_text": "Оператор: Здравствуйте.\nКлиент: Хочу уточнить сроки поставки.",
  "export_result_history": true
}
```

Optional local export root override:

```json
{
  "export_result_history": true,
  "result_history_export_root": "C:/CallEval_AI/data/exports"
}
```

UI example:

- Open the local UI.
- Fill either the text or audio form.
- Enable `Экспортировать в history bundle`.
- Submit the evaluation and read the `Экспорт result history` section in the result page.

## Risks / Open Questions

- The API currently accepts only a JSON boolean for `export_result_history`; string values are rejected intentionally to keep the trigger narrow.
- UI export uses the default export root unless the API is called directly with `result_history_export_root`.
- Export failure handling is broad and reports the exception text directly, which is acceptable for the current local-only scope but may need tighter error shaping later.

## Recommended Next Node

- `node/e2e-manual-validation`
