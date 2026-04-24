# Real ASR Transcription

CallEval AI now supports two local transcription providers behind the same `Transcript` pipeline boundary in `src/calleval_ai/transcription.py`.

## Providers

- `sidecar`: deterministic UTF-8 `*.transcript.txt` sidecar reader used by tests and fallback flows.
- `vosk`: optional offline ASR provider that reads the actual audio file, decodes it through `ffmpeg`, and runs local recognition through the Python `vosk` package.

## Vosk Setup

1. Install the optional runtime dependency:
   - `python -m pip install vosk`
2. Download and unpack a local Russian Vosk model directory.
3. Point the app to that model with either:
   - environment variable `CALLEVAL_AI_VOSK_MODEL_PATH`
   - or API/request argument `transcription_model_path`

## Usage

Python:

```python
from calleval_ai.transcription import transcribe_path

transcript = transcribe_path(
    "data/manual_api_audio_check/sample-call.wav",
    provider_name="vosk",
    vosk_model_path="C:/models/vosk-model-small-ru-0.22",
)
```

Optional Vosk tuning:

```python
from calleval_ai.transcription import VoskTranscriptTranscriber, transcribe_path

provider = VoskTranscriptTranscriber(
    model_path="C:/models/vosk-model-small-ru-0.22",
    chunk_size=4000,
    segment_pause_seconds=0.5,
    segment_max_words=24,
    min_turn_words=3,
)

transcript = transcribe_path(
    "data/manual_real_asr_check/0004_001_telephone-5.wav",
    provider=provider,
)
```

API request body:

```json
{
  "audio_path": "C:/CallEval_AI/data/manual_api_audio_check/sample-call.wav",
  "language": "ru",
  "transcription_provider": "vosk",
  "transcription_model_path": "C:/models/vosk-model-small-ru-0.22"
}
```

## Current Constraints

- Russian only, matching the evaluator boundary.
- No diarization yet; the real ASR path still returns `unknown` speakers, but it now groups Vosk output into cleaner readable turns instead of one long line when pause/word boundaries allow it.
- Obvious ASR garbage markers such as `[unk]`/`[noise]` are removed deterministically, and repeated chunk overlap is trimmed before the transcript enters anonymization or evaluation.
- When Vosk returns word timing/confidence payloads, the generated `TranscriptTurn` objects keep aggregated `start_seconds`, `end_seconds`, and `confidence` values.
- `ffmpeg` must be available in `PATH` for audio decoding.
- When `vosk` is not installed, the model path is missing, or decoding fails, the provider raises `AudioInputError` with a concrete setup/runtime message.
