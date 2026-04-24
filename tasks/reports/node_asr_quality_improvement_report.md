Node: asr-quality-improvement

Changed files:
- `C:\CallEval_AI\src\calleval_ai\api.py`
- `C:\CallEval_AI\tests\test_api.py`
- `C:\CallEval_AI\tests\test_transcription.py`
- `C:\CallEval_AI\tasks\reports\node_asr_quality_improvement_report.md`

Implemented:
- Restored normal UTF-8 Cyrillic Russian speaker aliases in `C:\CallEval_AI\src\calleval_ai\api.py`:
  - `оператор`
  - `менеджер`
  - `клиент`
  - `покупатель`
  - `система`
  - `неизвестно`
- Kept the existing English aliases unchanged.
- Restored normal UTF-8 Russian literals in:
  - `C:\CallEval_AI\tests\test_api.py`
  - `C:\CallEval_AI\tests\test_transcription.py`
- Kept the ASR quality-improvement logic intact. This follow-up only fixes the Cyrillic regression and preserves:
  - normal Russian `POST /evaluate-text` payload handling with `Оператор:` / `Клиент:`;
  - sidecar transcription checks with normal Russian text;
  - the Vosk quality-improvement path and its focused tests.

Verification:
- Re-opened and checked `C:\CallEval_AI\src\calleval_ai\api.py`, `C:\CallEval_AI\tests\test_api.py`, and `C:\CallEval_AI\tests\test_transcription.py` for normal Cyrillic content.
- Confirmed by direct UTF-8 file reads that:
  - `api.py` contains normal Cyrillic aliases, not mojibake;
  - `test_api.py` contains normal Russian request payloads such as `Оператор:` / `Клиент:` / `Менеджер:` / `Покупатель:` / `Система:` / `Неизвестно:`;
  - `test_transcription.py` contains normal Russian sidecar text and Vosk fixture text.
- Ran:
  - `.venv\Scripts\python.exe -m pytest tests\test_api.py tests\test_transcription.py`
- Result:
  - `27 passed`

Risks / open questions:
- No ASR logic was changed in this follow-up, so transcript-quality behavior should remain exactly as in the previous iteration.
- PowerShell `Get-Content` output in this environment can display UTF-8 Cyrillic misleadingly; verification was therefore done by direct UTF-8 reads plus pytest, not by relying on terminal rendering alone.

Recommended next Node:
- `node/ui-transcript-audio-submission`
