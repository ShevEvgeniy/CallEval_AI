# ASR quality sample set

This project separates pipeline reachability from ASR transcript quality. A local ASR quality sample set is a small, approved collection of non-sensitive audio files plus expected UTF-8 transcripts that can be used to measure recognition quality deterministically.

## Location

Use this structure for local checks:

```text
data/asr_quality_samples/
  manifest.json
  expected/
    ru-demo-001.txt
  recognized/
    ru-demo-001.txt
  audio/
    ru-demo-001.wav
```

Audio files are local-only by default. The repository `.gitignore` excludes common audio formats and Vosk model directories, so private call records and model files must not be committed. If a sample audio file is intentionally committed later, it must be synthetic or otherwise approved for repository storage, and the manifest entry must set `sample_file_committed` to `true`.

## Manifest contract

`manifest.json` is UTF-8 JSON:

```json
{
  "samples": [
    {
      "sample_id": "ru-demo-001",
      "audio_path": "audio/ru-demo-001.wav",
      "expected_transcript_path": "expected/ru-demo-001.txt",
      "recognized_transcript_path": "recognized/ru-demo-001.txt",
      "language": "ru",
      "provider": "vosk",
      "model_path": "C:/models/vosk-model-small-ru",
      "consent_safety_note": "Синтетический тестовый диалог без ПДн.",
      "quality_notes": "Чистая дикторская речь, один канал, без фонового шума.",
      "sample_file_committed": false
    }
  ]
}
```

Required fields:

- `sample_id`: stable unique id for reports and comparisons.
- `audio_path`: path to the audio file, preferably relative to `data/asr_quality_samples/`.
- `expected_transcript_path`: path to the approved expected transcript, preferably relative to `data/asr_quality_samples/`.
- `recognized_transcript_path`: optional path to already recognized output for report-only checks. The CLI can also read outputs from `--recognized-dir`, where files are named `<sample_id>.txt`.
- `language`: BCP-47-like language code used by the local pipeline, currently `ru`.
- `provider`: ASR provider used for recognition, for example `vosk`.
- `model_path`: model path used for the run, or `null` when the provider does not need a model.
- `consent_safety_note`: why this sample is safe to use and whether it is synthetic, public, or explicitly approved.
- `quality_notes`: recording conditions or known transcript caveats.
- `sample_file_committed`: `true` only when the audio file itself is intentionally committed.

Expected transcript files should contain normal Russian Cyrillic text in UTF-8. Do not anonymize by replacing Cyrillic with mojibake or transliteration; if a sample contains personal data, it is not approved for this sample set.

## Metrics

`calleval_ai.asr_quality` provides deterministic dependency-light helpers:

- `normalize_transcript_text(...)`: case-folds text, maps `ё` to `е`, removes punctuation, and collapses whitespace.
- `character_error_rate(...)`: normalized Levenshtein distance over normalized characters.
- `word_error_rate(...)`: normalized Levenshtein distance over normalized word tokens.
- `compare_transcripts(...)`: returns CER, WER, exact match, and substring sanity checks.
- `load_sample_metadata(...)`: validates the manifest metadata contract.

`calleval_ai.asr_quality_report` builds deterministic per-sample reports from the manifest and sidecar recognized transcripts:

```powershell
python -m calleval_ai.asr_quality_report --manifest data/asr_quality_samples/manifest.json
```

The committed sample set uses synthetic Russian text only and does not include audio files. Automated tests use text fixtures and do not require real audio files.
