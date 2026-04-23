# Node Report: result-history-export

## Changed files

- `src/calleval_ai/result_history.py`
- `src/calleval_ai/__init__.py`
- `tests/test_result_history.py`
- `docs/result_history.md`
- `README.md`
- `tasks/reports/node_result_history_export_report.md`

## Implemented work

- Added `src/calleval_ai/result_history.py` as a narrow local export module for completed evaluation results.
- Added `export_result_bundle(...)` to persist:
  - call id and language via `manifest.json`;
  - export timestamp in UTC;
  - anonymized transcript text;
  - structured evaluation result JSON;
  - report summary JSON;
  - rendered manager report Markdown.
- Added deterministic bundle path generation under `data/exports/YYYY/MM/DD/YYYYMMDDTHHMMSSZ_<safe-call-id>/`.
- Added filesystem-safe call-id normalization with deterministic replacement rules.
- Added explicit collision behavior:
  - raise `FileExistsError` when the target bundle already exists;
  - allow explicit replacement with `overwrite=True`.
- Exported the new helper from `calleval_ai.__init__`.
- Added focused tests for deterministic path generation, file writing, collision handling, overwrite behavior, and UTF-8 Russian text preservation.
- Added `docs/result_history.md` with the local export workflow and example layout.
- Added a short README entry pointing to the new result-history documentation.

## Verification commands and results

```powershell
.venv\Scripts\python.exe -m pytest tests\test_result_history.py
```

Result: `6 passed in 0.12s`.

```powershell
.venv\Scripts\python.exe -m pytest tests
```

Result: `115 passed in 0.87s`.

## Example exported file layout

```text
data/exports/2026/04/23/20260423T191000Z_call-export-1/
  manifest.json
  anonymized_transcript.txt
  evaluation_result.json
  report_summary.json
  manager_report.md
```

## Risks / open questions

- The helper is intentionally not auto-wired into the API or UI yet. Export remains an explicit call from the pipeline, which keeps the node narrow but means operators do not get persisted history automatically.
- Bundle uniqueness currently depends on `call_id` plus export timestamp. That is deterministic and testable, but concurrent callers using the same second-level timestamp would need either `overwrite=True` or a different timestamp value.
- The export bundle currently stores anonymized output only. If a future workflow needs raw transcripts for privileged users, that should be a separate decision because it changes privacy risk.

## Recommended next node

- Add an opt-in API/UI export trigger so successful local evaluations can write a result-history bundle without requiring manual helper calls.
