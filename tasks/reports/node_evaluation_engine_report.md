Node: evaluation-engine

Changed files:
- src/calleval_ai/evaluator.py
- tests/test_evaluator.py
- tasks/reports/node_evaluation_engine_report.md

Implemented:
- Rechecked and normalized the Russian string literals in `src/calleval_ai/evaluator.py` and `tests/test_evaluator.py` as normal UTF-8 Cyrillic text.
- Confirmed the Russian keyword dictionaries, `comment` strings, `missing_elements`, and Russian synthetic transcript fixtures are written as real Cyrillic text rather than mojibake.
- Kept the existing Russian-only evaluator contract and the conservative `CriterionStatus.NOT_APPLICABLE -> 0.0` scoring behavior unchanged.
- Added explicit in-code notes to keep Russian heuristics and Russian synthetic fixtures in normal UTF-8 Cyrillic form.

Verification:
- `pytest tests\test_evaluator.py tests\test_rubric.py tests\test_domain_schema.py` still could not run because `pytest` is not installed in the environment.
- `python -m pytest tests\test_evaluator.py tests\test_rubric.py tests\test_domain_schema.py` remains blocked with `No module named pytest`.
- Re-ran the same available manual verification by invoking the evaluator tests through Python with `src` and `tests` on `sys.path`.
- Ran `python -m compileall src tests`.
- Manually confirmed with a direct smoke check that a normal Russian transcript in Cyrillic matches the intended heuristics and produces positive results for greeting and closing.

Risks / open questions:
- Verification is still limited by the absence of `pytest` in the environment.
- The evaluator remains intentionally heuristic and conservative; this follow-up only fixed the Cyrillic literal integrity issue and did not redesign scoring rules.
- Aggregate scoring remains conservative because `not_applicable` contributes zero score while the criterion weight stays in `max_score`.

Recommended next Node:
- node/report-generator
