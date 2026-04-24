Node: api

Changed files:
- src/calleval_ai/api.py
- src/calleval_ai/__init__.py
- tests/test_api.py
- docs/architecture.md
- tasks/reports/node_api_report.md

Implemented:
- Added a minimal dependency-light WSGI API in `src/calleval_ai/api.py` with `GET /health` and `POST /evaluate-text`.
- Kept the API boundary narrow: the POST endpoint accepts `call_id`, `language`, optional `source`, and `transcript_text` in `Speaker: text` line format.
- Reused the existing text-first pipeline end to end by parsing transcript text into `Transcript` turns, anonymizing the transcript, evaluating the anonymized transcript, building a manager summary, and rendering the manager report.
- Added structured JSON serialization for anonymized transcript output, detected PII entities, evaluation results, report summary, and rendered Markdown report.
- Added focused API tests for health checks, successful Russian transcript evaluation, unsupported language rejection, and invalid transcript line validation.
- Updated architecture notes to document the new local MVP API boundary.

Verification:
- `.venv\Scripts\python.exe -m pytest tests`
- Result: 49 passed.

Risks / open questions:
- The MVP parser currently requires transcript lines in explicit `Speaker: text` format; raw paragraph transcripts without speaker labels are rejected.
- The API is WSGI-based to avoid adding web dependencies; if the project standardizes on FastAPI later, this boundary can be wrapped or replaced without changing the pipeline contract.

Recommended next Node:
- node/ui-dashboard
