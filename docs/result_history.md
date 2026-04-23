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
