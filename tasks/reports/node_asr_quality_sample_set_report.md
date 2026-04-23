# Node report: asr-quality-sample-set

## Changed files

- `src/calleval_ai/asr_quality.py`
- `src/calleval_ai/__init__.py`
- `tests/test_asr_quality.py`
- `docs/asr_quality_sample_set.md`
- `tasks/reports/node_asr_quality_sample_set_report.md`

Existing unrelated workspace changes were left untouched:

- `tasks/active.md`
- `tasks/node_asr_quality_sample_set.md`

## Implemented work

- Added deterministic ASR quality helpers:
  - UTF-8 Russian-safe transcript normalization;
  - normalized character error rate;
  - normalized word error rate;
  - exact match and substring sanity checks;
  - JSON manifest metadata loading and validation;
  - duplicate `sample_id` rejection after metadata coercion.
- Added `AsrQualitySampleMetadata` with required sample fields:
  - sample id;
  - audio path;
  - expected transcript path;
  - language;
  - provider;
  - model path;
  - consent/safety note;
  - quality notes;
  - committed/local-only flag.
- Exported the ASR quality helpers from `calleval_ai`.
- Documented the local sample-set structure and manifest contract in `docs/asr_quality_sample_set.md`.
- Added focused tests using synthetic Russian text only, including duplicate `sample_id` rejection. Tests do not require real audio files or Vosk models.

## Verification

Command:

```powershell
.venv\Scripts\python.exe -m pytest tests\test_asr_quality.py tests
```

Result:

```text
90 passed in 0.19s
```

## Real local sample inspection

No real local audio sample was inspected. This node is intended to create the repeatable measurement foundation only, and the task explicitly says not to commit private or sensitive audio recordings and not to require real audio files for automated tests.

## Risks / open questions

- CER currently includes normalized spaces, which is useful for transcript-level comparison but may be stricter than character-only scoring without whitespace.
- Normalization removes punctuation and maps `ё` to `е`; this is intentional for Russian ASR checks but should be documented in any future threshold policy.
- No pass/fail thresholds were added yet. Thresholds should be based on the first approved synthetic/public sample set.

## Recommended next node

Add a small approved synthetic Russian sample set under `data/asr_quality_samples/` with expected transcripts and a manual CLI/report command that runs Vosk on those local samples, writes CER/WER per sample, and compares results against documented thresholds.
