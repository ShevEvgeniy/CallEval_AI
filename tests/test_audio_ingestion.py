from pathlib import Path

import pytest

from calleval_ai.audio_ingestion import (
    AudioInputError,
    StubAudioTranscriber,
    transcribe_audio,
    validate_audio_input,
)
from calleval_ai.domain import SpeakerRole


def test_validate_audio_input_rejects_missing_file(tmp_path: Path) -> None:
    missing_path = tmp_path / "missing.wav"

    with pytest.raises(AudioInputError, match="does not exist"):
        validate_audio_input(missing_path)


def test_validate_audio_input_rejects_unsupported_extension(tmp_path: Path) -> None:
    file_path = tmp_path / "call.txt"
    file_path.write_bytes(b"fake")

    with pytest.raises(AudioInputError, match="Unsupported audio format"):
        validate_audio_input(file_path)


def test_validate_audio_input_rejects_unsupported_language(tmp_path: Path) -> None:
    file_path = tmp_path / "call.wav"
    file_path.write_bytes(b"fake")

    with pytest.raises(AudioInputError, match="Unsupported language: en"):
        validate_audio_input(file_path, language="en")


def test_transcribe_audio_returns_transcript_from_stubbed_provider(tmp_path: Path) -> None:
    file_path = tmp_path / "customer-call.wav"
    file_path.write_bytes(b"fake wav bytes")
    transcriber = StubAudioTranscriber(
        transcripts_by_name={
            "customer-call.wav": "Здравствуйте, хочу уточнить статус доставки."
        },
        speaker=SpeakerRole.UNKNOWN,
        confidence=0.88,
    )

    transcript = transcribe_audio(
        file_path,
        language="ru",
        transcriber=transcriber,
    )

    assert transcript.call_id == "customer-call"
    assert transcript.language == "ru"
    assert transcript.source == str(file_path)
    assert len(transcript.turns) == 1
    assert transcript.turns[0].speaker is SpeakerRole.UNKNOWN
    assert transcript.turns[0].text == "Здравствуйте, хочу уточнить статус доставки."
    assert transcript.turns[0].confidence == 0.88


def test_transcribe_audio_allows_explicit_call_id_override(tmp_path: Path) -> None:
    file_path = tmp_path / "raw-input.mp3"
    file_path.write_bytes(b"fake mp3 bytes")

    transcript = transcribe_audio(
        file_path,
        call_id="call-audio-42",
        transcriber=StubAudioTranscriber(default_text="Тестовая запись."),
    )

    assert transcript.call_id == "call-audio-42"
