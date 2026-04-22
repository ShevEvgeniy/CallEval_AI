# Transcription

The deterministic transcription layer lives in `src/calleval_ai/transcription.py`.

It builds directly on `src/calleval_ai/audio_ingestion.py`:

- `validate_audio_input(...)` still owns local audio validation and the Russian-only language boundary;
- `transcribe_path(...)` validates the audio path, then delegates to a concrete transcription provider;
- `transcribe_metadata(...)` accepts already validated `AudioInputMetadata` when the caller has completed ingestion separately.

Current MVP provider:

- `SidecarTranscriptTranscriber`
  reads a UTF-8 sidecar file placed next to the audio file.

Default sidecar convention:

- audio: `call.wav`
- transcript sidecar: `call.transcript.txt`

Sidecar file format:

- one transcript turn per non-empty line;
- each line must use `speaker: text`;
- supported speakers: `operator`, `manager`, `agent`, `client`, `customer`, `caller`, `system`, `unknown`.

This layer is intentionally deterministic and local. It gives the project a concrete transcription adapter now, while keeping the provider boundary replaceable by a later ASR backend such as Whisper or Vosk.
