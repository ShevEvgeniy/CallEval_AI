Node: anonymization

Changed files:
- src/calleval_ai/anonymization.py
- tests/test_anonymization.py
- tasks/reports/node_anonymization_report.md

Implemented:
- Narrowed the order/id masking rule so it no longer triggers on plain words after broad contexts like `заказ` or `заявка`.
- Kept order masking limited to stronger identifier contexts such as `номер заказа`, `номер заявки`, explicit `№` / `#`, or `ID`, and added an identifier-like guard that requires digits plus letters or a code-like separator.
- Left phone, email, name, and address masking behavior unchanged.
- Added focused regression tests to confirm that identifier-like order values are still masked, while ordinary Russian words after `заказ` / `заявка` remain untouched.

Verification:
- `.venv\Scripts\python.exe -m pytest tests`
- Result: 45 passed

Risks / open questions:
- The order/id rule is intentionally conservative now, so purely numeric identifiers without explicit strong context are not masked in this MVP.
- `PiiEntity` offsets remain local to each processed text string or transcript turn.

Recommended next Node:
- node/api to expose transcript anonymization and report generation through a narrow service boundary once the current text pipeline is accepted.
