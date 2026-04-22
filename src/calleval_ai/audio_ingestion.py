"""Minimal audio ingestion boundary for producing transcripts."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Protocol

from .domain import SpeakerRole, Transcript, TranscriptTurn
from .evaluator import SUPPORTED_LANGUAGE

SUPPORTED_AUDIO_EXTENSIONS = frozenset({".wav", ".mp3", ".m4a", ".ogg", ".flac"})


class AudioInputError(ValueError):
    """Raised when an audio input cannot be accepted for transcription."""


@dataclass(frozen=True, slots=True)
class AudioInputMetadata:
    """Normalized metadata for a validated audio input."""

    path: Path
    call_id: str
    language: str
    source: str


class AudioTranscriber(Protocol):
    """Boundary for future ASR providers."""

    def transcribe(self, metadata: AudioInputMetadata) -> tuple[TranscriptTurn, ...]:
        """Return transcript turns for the validated audio input."""


class StubAudioTranscriber:
    """Deterministic local transcriber used for tests and early integration."""

    def __init__(
        self,
        transcripts_by_name: Mapping[str, str] | None = None,
        default_text: str | None = None,
        speaker: SpeakerRole | str = SpeakerRole.UNKNOWN,
        confidence: float | None = 1.0,
    ) -> None:
        self._transcripts_by_name = dict(transcripts_by_name or {})
        self._default_text = default_text or "Тестовая расшифровка для локальной проверки."
        self._speaker = SpeakerRole(speaker)
        self._confidence = confidence

    def transcribe(self, metadata: AudioInputMetadata) -> tuple[TranscriptTurn, ...]:
        text = self._transcripts_by_name.get(metadata.path.name, self._default_text).strip()
        if not text:
            raise AudioInputError(
                f"Stub transcriber produced empty text for audio file: {metadata.path.name}."
            )
        return (
            TranscriptTurn(
                speaker=self._speaker,
                text=text,
                confidence=self._confidence,
            ),
        )


def validate_audio_input(
    path: str | Path,
    language: str = SUPPORTED_LANGUAGE,
    *,
    call_id: str | None = None,
) -> AudioInputMetadata:
    """Validate audio input and normalize it into metadata for transcription."""

    if not isinstance(path, (str, Path)):
        raise TypeError("Audio path must be a string or Path.")

    candidate = Path(path)
    if not str(candidate).strip():
        raise AudioInputError("Audio path must not be empty.")

    resolved = candidate.expanduser()
    if not resolved.exists():
        raise AudioInputError(f"Audio file does not exist: {resolved}.")
    if not resolved.is_file():
        raise AudioInputError(f"Audio path must point to a file: {resolved}.")

    extension = resolved.suffix.lower()
    if extension not in SUPPORTED_AUDIO_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_AUDIO_EXTENSIONS))
        raise AudioInputError(
            f"Unsupported audio format: {extension or '<none>'}. Supported formats: {supported}."
        )

    if not isinstance(language, str):
        raise TypeError("language must be a string.")
    normalized_language = language.strip()
    if normalized_language != SUPPORTED_LANGUAGE:
        raise AudioInputError(
            f"Unsupported language: {language}. Supported language: {SUPPORTED_LANGUAGE}."
        )

    call_id_value = resolved.stem if call_id is None else call_id
    if not isinstance(call_id_value, str):
        raise TypeError("call_id must be a string when provided.")
    normalized_call_id = call_id_value.strip()
    if not normalized_call_id:
        raise AudioInputError("call_id must not be empty.")

    return AudioInputMetadata(
        path=resolved,
        call_id=normalized_call_id,
        language=normalized_language,
        source=str(resolved),
    )


def transcribe_audio(
    path: str | Path,
    language: str = SUPPORTED_LANGUAGE,
    *,
    call_id: str | None = None,
    transcriber: AudioTranscriber | None = None,
) -> Transcript:
    """Transcribe an audio file into the existing Transcript domain model."""

    metadata = validate_audio_input(path, language=language, call_id=call_id)
    provider = transcriber or StubAudioTranscriber()
    turns = provider.transcribe(metadata)
    if not turns:
        raise AudioInputError("Transcriber returned no transcript turns.")

    return Transcript(
        call_id=metadata.call_id,
        language=metadata.language,
        turns=turns,
        source=metadata.source,
    )


__all__ = [
    "AudioInputError",
    "AudioInputMetadata",
    "AudioTranscriber",
    "SUPPORTED_AUDIO_EXTENSIONS",
    "StubAudioTranscriber",
    "transcribe_audio",
    "validate_audio_input",
]
