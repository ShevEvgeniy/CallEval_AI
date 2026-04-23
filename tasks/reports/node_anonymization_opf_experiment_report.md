Node: anonymization-opf-experiment

Branch: codex/node-anonymization-opf-experiment

Changed files:
- .gitignore
- docs/anonymization.md
- docs/privacy_filter_checkpoint.md
- prompts/master.md
- src/calleval_ai/anonymization.py
- tasks/active.md
- tasks/node_anonymization_opf_experiment.md
- tests/test_anonymization.py
- tasks/reports/node_anonymization_opf_experiment_report.md

Implemented work:
- Added an optional anonymization backend selector using `backend=` and `CALLEVAL_ANONYMIZATION_BACKEND`.
- Kept deterministic anonymization as the default when no explicit backend is provided.
- Added the experimental `opf` backend path without making OPF a required dependency.
- Added OPF environment constants for `OPF_CHECKPOINT` and `CALLEVAL_OPF_DEVICE`.
- Mapped OPF labels into the existing CallEval AI `PiiEntityType` and placeholder schema.
- Applied OPF candidates to the original input text instead of `result.text`, so OPF offsets are interpreted against the submitted text.
- Added fake OPF backend coverage for explicit `backend="opf"` selection, `CALLEVAL_ANONYMIZATION_BACKEND=opf` selection, and a case where `result.text` differs from input text. These tests do not import OPF or load a model.
- Added clear failure for unsupported backend names.
- Documented default deterministic behavior, optional OPF setup, local checkpoint reuse, and experimental risk from wider masking spans.
- Added `.external/` to `.gitignore` so local external clones stay out of Git.
- Fixed `prompts/master.md` to reference `codex/node-anonymization-opf-experiment` for this OPF experiment.

Verification:
- Command: `.venv\Scripts\python.exe -m pytest tests`
- Result: passed, `101 passed in 0.52s`.

Real OPF smoke test:
- Command:

```powershell
$env:PYTHONPATH='src'; $env:CALLEVAL_ANONYMIZATION_BACKEND='opf'; $env:CALLEVAL_OPF_DEVICE='cpu'; $env:OPF_CHECKPOINT='C:\Users\shive\.opf\privacy_filter\original'; .venv\Scripts\python.exe -c "from calleval_ai.anonymization import anonymize_text; text='Клиент Иван, телефон +7 999 123-45-67, email ivan@example.com.'; anonymized, entities = anonymize_text(text); print(anonymized); print([(e.entity_type.value, e.placeholder, e.raw_value, e.start_offset, e.end_offset) for e in entities])"
```

- Result: passed locally on CPU.
- Observed output:

```text
[NAME], телефон [PHONE], email [EMAIL].
[('name', '[NAME]', 'Клиент Иван', 0, 11), ('phone', '[PHONE]', '+7 999 123-45-67', 21, 37), ('email', '[EMAIL]', 'ivan@example.com', 45, 61)]
```

Risks / open questions:
- OPF masked the wider span `Клиент Иван` as a name, while the deterministic backend is intentionally narrower. This should be reviewed on approved transcripts before promoting OPF.
- OPF remains an optional local experiment; CI and automated tests should continue to pass without the package or checkpoint.
- The checkpoint is local machine state at `C:\Users\shive\.opf\privacy_filter\original` and must remain outside the repository.

Recommended next node:
- `node/opf-quality-evaluation`: compare deterministic and OPF anonymization on an approved anonymized sample set, record false positives/false negatives, and decide whether OPF should remain experimental or become a selectable production option.
