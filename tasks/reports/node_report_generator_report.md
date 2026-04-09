Node: report-generator

Changed files:
- src/calleval_ai/reporting.py
- tests/test_reporting.py
- tasks/reports/node_report_generator_report.md

Implemented:
- Converted the manager-facing report output to the Russian MVP variant: Russian headings, summary wording, fallback messages, next-action phrasing, and criterion labels in rendered output.
- Kept the report layer design unchanged while localizing only the report-facing text and displayed status labels.
- Replaced the mojibake transcript fixture in the transcript-to-report test with normal UTF-8 Cyrillic Russian text.
- Updated report tests to assert Russian section headings, Russian summary/action text, and the real Russian transcript-to-report flow while preserving existing summary behavior checks.

Verification:
- `.venv\Scripts\python.exe -m pytest tests`
- Result: 34 passed

Risks / open questions:
- Criterion comments and recommendations still render as provided by upstream evaluation data; they are now displayed inside a Russian report shell, but future fixtures should keep those source strings Russian as well.
- Russian criterion labels are currently maintained in the report layer as a display mapping; if rubric titles later become localized in the source rubric, this mapping should be consolidated.

Recommended next Node:
- node/report-fixtures to add golden Russian manager-report fixtures for accepted MVP call scenarios and lock expected wording more tightly.
