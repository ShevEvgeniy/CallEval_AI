Node: api-audio-submission

Changed files:
- tests/test_api.py
- tasks/reports/node_api_audio_submission_report.md

Implemented:
- Re-opened and checked `src/calleval_ai/api.py` for normal Cyrillic speaker aliases. The file now uses normal UTF-8 Russian labels such as `оператор`, `менеджер`, `клиент`, `покупатель`, `система`, and `неизвестно` alongside the existing English aliases.
- Re-opened and checked `tests/test_api.py` for normal Cyrillic request data and sidecar content.
- Kept the existing UTF-8 Cyrillic request payloads and sidecar text in `tests/test_api.py`.
- Added a focused API test proving that a normal Russian `POST /evaluate-text` payload with `Оператор: ...` and `Клиент: ...` lines succeeds and is normalized into the expected speaker roles.

Verification:
- Re-opened `api.py` and `test_api.py` and checked them for normal Cyrillic content.
- `.venv\Scripts\python.exe -m pytest tests\test_api.py`

Risks / open questions:
- `api.py` did not require a follow-up code edit after re-checking because the Russian aliases are already stored in normal UTF-8 Cyrillic form.
- This follow-up keeps the API boundary unchanged and only strengthens regression coverage for the Russian text contract.

Recommended next Node:
- node/ui-transcript-audio-submission
