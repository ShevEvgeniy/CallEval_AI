Node: report-fixtures

Changed files:
- src/calleval_ai/reporting.py
- tests/fixtures/reports/strong.md
- tests/fixtures/reports/weak.md
- tests/fixtures/reports/critical.md
- tests/test_reporting.py

Implemented:
- Локализовал статус критерия в менеджерском отчете: вместо raw enum-значений `passed`, `failed`, `partial`, `not_applicable` теперь рендерятся русские менеджерские подписи.
- Сохранил текущую структуру отчета без изменений, изменив только отображение колонки статуса в таблице разбора по критериям.
- Обновил golden-файлы в `tests/fixtures/reports/` так, чтобы они фиксировали русские значения статусов.
- Обновил fixture-based тесты в `tests/test_reporting.py`, чтобы они проверяли русские статусы в отчете.

Verification:
- Ran `PYTHONPATH=C:\CallEval_AI\src .venv\Scripts\python.exe -m pytest tests`
- Result: 38 passed

Risks / open questions:
- Golden-файлы теперь дополнительно фиксируют русскую формулировку статусов, поэтому любое дальнейшее изменение менеджерских подписей потребует осознанного обновления фикстур.

Recommended next Node:
- node/report-generator
