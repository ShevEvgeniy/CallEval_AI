# Node Report: opf-quality-evaluation

Branch: `codex/node-opf-quality-evaluation`

Changed files:

- `src/calleval_ai/anonymization_eval.py`
- `tests/test_anonymization_eval.py`
- `data/anonymization_eval_samples/manifest.json`
- `data/anonymization_eval_samples/texts/ru-anon-001.txt`
- `data/anonymization_eval_samples/texts/ru-anon-002.txt`
- `data/anonymization_eval_samples/texts/ru-anon-003.txt`
- `data/anonymization_eval_samples/texts/ru-anon-004.txt`
- `docs/anonymization.md`
- `docs/privacy_filter_checkpoint.md`
- `tasks/reports/node_opf_quality_evaluation_report.md`

Implemented work:

- Added an approved synthetic text-only anonymization evaluation sample set with sample ids, text paths, expected observations, and review focus.
- Added `calleval_ai.anonymization_eval` with manifest loading, deterministic comparison by default, optional explicit OPF comparison, structured side-by-side results, and readable text/JSON output.
- Added difference notes that call out text-level masking changes and backend-only entities.
- Kept OPF opt-in only. The evaluation path runs deterministic-only unless `--include-opf` is passed.
- Added tests for deterministic runs, JSON/text rendering, explicit OPF failure handling, and fake OPF difference coverage.
- Documented deterministic-only and local OPF comparison commands plus the main manual review points.

Verification:

- Command: `.venv\Scripts\python.exe -m pytest tests`
- Result: passed, `109 passed in 0.80s`.

Deterministic-only comparison command and output:

```powershell
$env:PYTHONPATH = "src"
$env:PYTHONIOENCODING = "utf-8"
.venv\Scripts\python.exe -m calleval_ai.anonymization_eval --manifest data\anonymization_eval_samples\manifest.json
```

Result: command exited `0` and printed four deterministic sample comparisons.

Observed output summary:

- `ru-anon-001`: deterministic masked phone and email as expected.
- `ru-anon-002`: deterministic masked the self-introduced full name and the order identifier while preserving surrounding order context.
- `ru-anon-003`: deterministic produced no masking, which keeps this sample available for false-positive review.
- `ru-anon-004`: deterministic masked only the address span and preserved the rest of the sentence.

OPF comparison command and output:

```powershell
$env:PYTHONPATH = "src"
$env:PYTHONIOENCODING = "utf-8"
$env:CALLEVAL_OPF_DEVICE = "cpu"
$env:OPF_CHECKPOINT = "C:\Users\shive\.opf\privacy_filter\original"
.venv\Scripts\python.exe -m calleval_ai.anonymization_eval --manifest data\anonymization_eval_samples\manifest.json --include-opf
```

Result: passed locally on CPU with the configured checkpoint.

Observed output summary:

- `ru-anon-001`: OPF matched deterministic output for phone and email masking.
- `ru-anon-002`: OPF masked a wider order span, replacing the order-context phrase plus the identifier instead of only the identifier.
- `ru-anon-003`: OPF masked the client-name phrase as `[NAME]`, while deterministic masked nothing.
- `ru-anon-004`: OPF masked the address plus the trailing period, producing a slightly wider address span than deterministic.

Risks / open questions:

- OPF may still mask wider spans than the deterministic backend, especially around personal names or address context.
- The approved text-only set is intentionally small. Real acceptance still depends on manual review against broader approved transcripts.
- Local OPF availability still depends on optional package installation and the external checkpoint path.
- Wider OPF spans can remove useful business wording such as order context that deterministic currently preserves.

Recommendation:

- OPF should remain experimental until the comparison output on approved samples shows consistently acceptable masking breadth and false-positive behavior.
