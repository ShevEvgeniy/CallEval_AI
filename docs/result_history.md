# Result History Export

CallEval AI now includes a small local helper for exporting completed evaluation results to disk without adding a database or external service.

## Scope

The export helper is intentionally narrow:

- writes one deterministic bundle per completed evaluation;
- stores artifacts under `data/exports/`;
- uses UTF-8 text and JSON files;
- keeps all data local to the project workspace.

## Directory Layout

The default layout is:

```text
data/exports/YYYY/MM/DD/YYYYMMDDTHHMMSSZ_<safe-call-id>/
  manifest.json
  anonymized_transcript.txt
  evaluation_result.json
  report_summary.json
  manager_report.md
```

Example:

```text
data/exports/2026/04/23/20260423T191000Z_call-export-1/
  manifest.json
  anonymized_transcript.txt
  evaluation_result.json
  report_summary.json
  manager_report.md
```

`manifest.json` stores the call id, language, export timestamp, and artifact filenames for the bundle.

## Usage

Typical usage after the normal pipeline runs:

```python
from calleval_ai.anonymization import anonymize_transcript
from calleval_ai.evaluator import evaluate_transcript
from calleval_ai.reporting import build_report_summary, render_manager_report
from calleval_ai.result_history import export_result_bundle

anonymized_transcript, _ = anonymize_transcript(transcript)
evaluation = evaluate_transcript(anonymized_transcript)
summary = build_report_summary(evaluation)
manager_report = render_manager_report(evaluation, summary=summary)

paths = export_result_bundle(
    transcript=transcript,
    anonymized_transcript=anonymized_transcript,
    evaluation_result=evaluation,
    report_summary=summary,
    rendered_manager_report=manager_report,
)
```

`paths.bundle_dir` points to the created bundle directory.

## API Trigger

The local API keeps export disabled by default.

To opt in for one successful evaluation request, send:

- `export_result_history: true`
- optional `result_history_export_root: "C:/local/path"` to override the default local export root

Example request body for `POST /evaluate-text`:

```json
{
  "call_id": "call-api-export-1",
  "language": "ru",
  "transcript_text": "Оператор: Здравствуйте.\nКлиент: Хочу уточнить сроки поставки.",
  "export_result_history": true
}
```

Successful responses include `result_history_export` metadata with the written bundle paths.

If export fails after evaluation succeeds, the API still returns the evaluation result and includes the export error inside `result_history_export`.

## UI Trigger

The local UI now exposes an `Экспортировать в history bundle` checkbox on both:

- text evaluation;
- audio evaluation.

When the checkbox is enabled, the result page shows the export status and the written bundle path metadata.

## Collision Policy

Bundle paths are deterministic for the pair:

- `call_id`
- `exported_at`

If the target bundle already exists, the helper raises `FileExistsError`.

To replace an existing bundle explicitly, pass `overwrite=True`.

## Notes

- Export timestamps are normalized to UTC and written in ISO 8601 form with `Z`.
- JSON output uses UTF-8 with `ensure_ascii=False`.
- Do not commit private customer recordings or sensitive raw call data to Git.
