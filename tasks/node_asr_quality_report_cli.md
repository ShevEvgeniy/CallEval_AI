# Node Task: asr-quality-report-cli

## Context

The project now has deterministic ASR quality helpers in `src/calleval_ai/asr_quality.py`:

- transcript normalization;
- character error rate;
- word error rate;
- sample metadata manifest loading;
- duplicate `sample_id` rejection.

The next step is to make those helpers usable from a repeatable local report command and to add a tiny approved synthetic sample manifest that does not require private audio.

## Branch

Use branch:

`codex/node-asr-quality-report-cli`

## Goal

Add a deterministic ASR quality report command for approved sample manifests.

This node should create the reporting path only. It should not tune Vosk recognition, add external services, or require private audio files.

## Required Work

- Add a small committed synthetic sample-set manifest under a safe repository location.
- Include expected transcript text for synthetic samples.
- Do not commit real customer audio.
- Do not commit large model artifacts.
- Do not require audio files for automated tests.
- Add a report helper that:
  - loads the manifest;
  - reads expected transcript text;
  - accepts recognized transcript text from a sidecar/output path or an explicit recognized transcript path in the manifest;
  - computes CER/WER using existing ASR quality helpers;
  - returns structured per-sample results.
- Add a simple standard-library CLI entry point, for example:

```powershell
python -m calleval_ai.asr_quality_report --manifest <path>
```

- The CLI should print a readable text or JSON summary with:
  - sample id;
  - CER;
  - WER;
  - exact match;
  - notes or missing-output errors.
- Add focused tests that do not need real audio.
- Preserve normal UTF-8 Russian Cyrillic in all docs, fixtures, and tests.

## Suggested Files

You may create or update:

- `src/calleval_ai/asr_quality_report.py`
- `tests/test_asr_quality_report.py`
- `data/asr_quality_samples/manifest.json`
- `data/asr_quality_samples/expected/*.txt`
- `data/asr_quality_samples/recognized/*.txt`
- `docs/asr_quality_sample_set.md`
- `tasks/reports/node_asr_quality_report_cli_report.md`

If `.gitignore` blocks the intended committed synthetic text files, adjust it narrowly without allowing audio or model files.

## Acceptance Criteria

- A committed synthetic ASR quality sample manifest exists.
- The manifest and transcript files contain no private data.
- Automated tests cover report generation and CLI behavior without real audio.
- The CLI can be run locally with PowerShell.
- The full test suite passes:

```powershell
.venv\Scripts\python.exe -m pytest tests
```

- No local/private audio data or Vosk model files are added to Git.
- No mojibake appears in modified Russian text.

## Report File

At the end, write the Node report to:

`C:\CallEval_AI\tasks\reports\node_asr_quality_report_cli_report.md`

The report must include:

- changed files;
- implemented work;
- exact verification commands and results;
- CLI example command and output;
- risks / open questions;
- recommended next node.
