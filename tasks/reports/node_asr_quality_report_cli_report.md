# Node Report: asr-quality-report-cli

## Changed files

- `src/calleval_ai/asr_quality_report.py`
- `tests/test_asr_quality_report.py`
- `data/asr_quality_samples/manifest.json`
- `data/asr_quality_samples/expected/ru-synth-001.txt`
- `data/asr_quality_samples/expected/ru-synth-002.txt`
- `data/asr_quality_samples/recognized/ru-synth-001.txt`
- `data/asr_quality_samples/recognized/ru-synth-002.txt`
- `docs/asr_quality_sample_set.md`
- `src/calleval_ai/__init__.py`

## Implemented work

- Added a deterministic standard-library ASR quality report module runnable as `python -m calleval_ai.asr_quality_report`.
- Added `build_asr_quality_report(...)` returning structured per-sample results with sample id, transcript paths, CER, WER, exact match, notes, and missing-output errors.
- Supported recognized transcript resolution from:
  - `--recognized-dir`, using `<sample_id>.txt`;
  - `recognized_transcript_path` in the manifest;
  - default `recognized/<sample_id>.txt` next to the manifest.
- Added JSON and readable text CLI output.
- Added a committed synthetic sample manifest and UTF-8 Russian expected/recognized text fixtures under `data/asr_quality_samples/`.
- Kept real audio files, Vosk model files, large model artifacts, and private data out of the committed sample set.
- Updated ASR sample-set documentation with the report CLI workflow.
- Added focused tests for report generation, missing recognized output, text rendering, JSON rendering, and module invocation without real audio.

## Verification commands and results

```powershell
.venv\Scripts\python.exe -m pytest tests\test_asr_quality_report.py
```

Result: `7 passed in 0.27s`.

```powershell
.venv\Scripts\python.exe -m pytest tests
```

Result: `99 passed in 0.48s`.

```powershell
git status --short --ignored data
```

Result: `data/asr_quality_samples/` is untracked and intended for this node; local audio/model data remains ignored:

```text
?? data/asr_quality_samples/
!! data/manual_api_audio_check/
!! data/manual_real_asr_check/
!! data/vosk-model-small-ru-0.22.zip
!! data/vosk-model-small-ru-0.22/
```

## CLI example command and output

Command used from the repository root without editable package installation:

```powershell
$env:PYTHONPATH='src'; $env:PYTHONIOENCODING='utf-8'; .venv\Scripts\python.exe -m calleval_ai.asr_quality_report --manifest data\asr_quality_samples\manifest.json
```

Output:

```text
ASR Quality Report
samples: 2

sample_id: ru-synth-001
  CER: 0.0000
  WER: 0.0000
  exact_match: yes
  notes: Короткая фраза о доставке, используется для проверки точного совпадения.

sample_id: ru-synth-002
  CER: 0.0250
  WER: 0.1429
  exact_match: no
  notes: Фраза с одной ожидаемой словарной ошибкой в распознанном тексте.
```

JSON command:

```powershell
$env:PYTHONPATH='src'; $env:PYTHONIOENCODING='utf-8'; .venv\Scripts\python.exe -m calleval_ai.asr_quality_report --manifest data\asr_quality_samples\manifest.json --json
```

Result: printed two JSON result objects with preserved Russian Cyrillic and no errors.

## Risks / open questions

- The repository uses a `src/` layout without package installation metadata in this node. Local module CLI usage therefore needs `PYTHONPATH=src` unless a later node adds packaging or editable install instructions.
- The report CLI intentionally reads recognized sidecar text only. It does not run Vosk, tune recognition, download models, or inspect audio.
- The working tree already contained unrelated changes before this node. They were left in place and not reverted.

## Recommended next node

Add lightweight packaging/dev-environment metadata or documented editable install support so local commands can run as `.venv\Scripts\python.exe -m calleval_ai...` without manually setting `PYTHONPATH`.
