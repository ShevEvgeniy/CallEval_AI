Node: real-asr-transcription

Changed files:
- `C:\CallEval_AI\tests\test_api.py`
- `C:\CallEval_AI\tasks\reports\node_real_asr_transcription_report.md`

Implemented:
- Re-checked `C:\CallEval_AI\src\calleval_ai\api.py` and confirmed the Russian speaker aliases are stored as normal UTF-8 Cyrillic labels: `оператор`, `менеджер`, `клиент`, `покупатель`, `система`, `неизвестно`, while the English aliases remain intact.
- Re-opened `C:\CallEval_AI\tests\test_api.py` and `C:\CallEval_AI\tests\test_transcription.py` and confirmed the Russian literals are normal Cyrillic text, not mojibake.
- Added a narrow API test that exercises the additional Russian aliases `Менеджер:`, `Покупатель:`, `Система:`, and `Неизвестно:` so the accepted text API path now explicitly guards the restored Cyrillic alias support.
- Kept the real-ASR provider path and the deterministic sidecar transcription path unchanged.

Verification:
- Re-opened and checked `C:\CallEval_AI\src\calleval_ai\api.py` for normal Cyrillic alias keys.
- Re-opened and checked `C:\CallEval_AI\tests\test_api.py` for normal Cyrillic Russian payload strings.
- Re-opened and checked `C:\CallEval_AI\tests\test_transcription.py` for normal Cyrillic Russian sidecar/transcription strings.
- `.venv\Scripts\python.exe -m pytest tests\test_api.py tests\test_transcription.py`
- Result: `24 passed`.
- Confirmed by test coverage that:
  - normal Russian `POST /evaluate-text` payloads with `Оператор:` / `Клиент:` still work;
  - sidecar transcription tests still use normal Russian text;
  - the real-ASR provider-selection path remains intact.

Risks / open questions:
- This follow-up intentionally did not redesign the Vosk provider or API surface; it only restored and verified Cyrillic text handling.
- The console `Get-Content` view can still display mojibake under some encoding settings, so verification was done by reopening files and matching actual Cyrillic literals directly.

Recommended next Node:
- `node/asr-quality-improvement`
