# Node Task: asr-quality-sample-set

## Context

The current MVP can run the full local pipeline:

1. audio path validation;
2. sidecar or Vosk transcription;
3. anonymization;
4. deterministic Russian evaluation;
5. manager report rendering;
6. local API and UI submission.

The latest E2E manual validation proved pipeline reachability, but real Vosk ASR quality was weak on the checked local audio sample. The next step is to separate "the pipeline ran" from "the transcript quality is acceptable".

## Branch

Use branch:

`codex/node-asr-quality-sample-set`

## Goal

Create a repeatable, non-sensitive ASR quality sample-set structure and deterministic quality measurement helpers for Russian transcripts.

This node should not improve ASR recognition itself. It should create the foundation for measuring ASR quality consistently.

## Required Work

- Add a documented sample-set structure for local ASR quality checks.
- Add a metadata format for approved samples.
- Include fields for:
  - sample id;
  - audio path;
  - expected transcript path;
  - language;
  - provider;
  - model path;
  - consent/safety note;
  - quality notes;
  - whether the sample file is committed or local-only.
- Add deterministic text quality helpers for comparing expected transcript text with recognized transcript text.
- Prefer simple standard-library metrics first:
  - normalized character error rate;
  - normalized word error rate;
  - exact/substring sanity checks where useful.
- Add focused tests for the quality helpers using synthetic Russian text.
- Do not commit private or sensitive audio recordings.
- Do not require real audio files for automated tests.
- Preserve normal UTF-8 Russian Cyrillic in all docs, fixtures, and tests.
- Do not redesign the transcription provider API unless a tiny helper boundary is clearly needed.

## Suggested Files

You may create or update:

- `src/calleval_ai/asr_quality.py`
- `tests/test_asr_quality.py`
- `docs/asr_quality_sample_set.md`
- `tasks/reports/node_asr_quality_sample_set_report.md`

Keep changes narrow.

## Acceptance Criteria

- The project has a clear documented location and metadata contract for ASR quality samples.
- Automated tests validate CER/WER behavior on Russian text without requiring audio files.
- The helper functions are deterministic and dependency-light.
- The full test suite passes:

```powershell
.venv\Scripts\python.exe -m pytest tests
```

- No local/private audio data or Vosk model files are added to Git.
- No mojibake appears in modified Russian text.

## Report File

At the end, write the Node report to:

`C:\CallEval_AI\tasks\reports\node_asr_quality_sample_set_report.md`

The report must include:

- changed files;
- implemented work;
- exact verification commands and results;
- whether any real local sample was inspected, and if not, why;
- risks / open questions;
- recommended next node.
