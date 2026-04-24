# Audio Ingestion

The first audio-ingestion layer lives in `src/calleval_ai/audio_ingestion.py`.

Current scope:

- validate that a local audio file exists and has a supported extension;
- keep the language boundary aligned with the current evaluator (`ru` only);
- expose a small `AudioTranscriber` interface for future ASR providers;
- provide `StubAudioTranscriber` for deterministic tests and local integration;
- return a standard `Transcript` so the rest of the text-first pipeline can be reused as-is.

Current public entry points:

- `validate_audio_input(path, language="ru", call_id=None) -> AudioInputMetadata`
- `transcribe_audio(path, language="ru", call_id=None, transcriber=None) -> Transcript`

The stub transcriber intentionally uses simple single-turn output with `speaker=unknown`.
Later ASR implementations can add multi-turn segmentation, timestamps, confidence handling, and diarization behind the same contract.
