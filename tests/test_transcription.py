from pathlib import Path

import pytest

from calleval_ai.audio_ingestion import AudioInputError, AudioInputMetadata, validate_audio_input
from calleval_ai.domain import SpeakerRole, TranscriptTurn
from calleval_ai.evaluator import evaluate_transcript
from calleval_ai.reporting import render_manager_report
from calleval_ai.transcription import (
    SidecarTranscriptTranscriber,
    TranscriptionResult,
    VOSK_MODEL_PATH_ENV_VAR,
    VoskTranscriptTranscriber,
    create_transcription_provider,
    transcribe_metadata,
    transcribe_path,
)


def test_transcribe_path_reads_sidecar_transcript(tmp_path: Path) -> None:
    audio_path = tmp_path / "call.wav"
    audio_path.write_bytes(b"fake wav bytes")
    sidecar_path = tmp_path / "call.transcript.txt"
    sidecar_path.write_text(
        "\n".join(
            [
                "operator: Здравствуйте, меня зовут Анна, компания Гипер. Звоню по вашему запросу.",
                "client: Мне нужно оборудование для нового офиса.",
                "operator: Подскажите, пожалуйста, сколько рабочих мест нужно и когда нужна доставка?",
            ]
        ),
        encoding="utf-8",
    )

    transcript = transcribe_path(audio_path)

    assert transcript.call_id == "call"
    assert transcript.language == "ru"
    assert transcript.source == str(sidecar_path)
    assert len(transcript.turns) == 3
    assert transcript.turns[0].speaker is SpeakerRole.OPERATOR
    assert transcript.turns[1].speaker is SpeakerRole.CLIENT


def test_transcribe_metadata_supports_validated_audio_metadata(tmp_path: Path) -> None:
    audio_path = tmp_path / "customer.mp3"
    audio_path.write_bytes(b"fake mp3 bytes")
    (tmp_path / "customer.transcript.txt").write_text(
        "unknown: Тестовая расшифровка.",
        encoding="utf-8",
    )
    metadata = validate_audio_input(audio_path, call_id="call-audio-42")

    transcript = transcribe_metadata(metadata)

    assert transcript.call_id == "call-audio-42"
    assert transcript.turns[0].speaker is SpeakerRole.UNKNOWN


def test_transcribe_path_rejects_missing_sidecar(tmp_path: Path) -> None:
    audio_path = tmp_path / "missing-sidecar.wav"
    audio_path.write_bytes(b"fake wav bytes")

    with pytest.raises(AudioInputError, match="Transcription sidecar file does not exist"):
        transcribe_path(audio_path)


def test_transcribe_path_rejects_empty_sidecar(tmp_path: Path) -> None:
    audio_path = tmp_path / "empty.wav"
    audio_path.write_bytes(b"fake wav bytes")
    (tmp_path / "empty.transcript.txt").write_text("   \n", encoding="utf-8")

    with pytest.raises(AudioInputError, match="Transcription sidecar is empty"):
        transcribe_path(audio_path)


def test_transcribe_path_rejects_unsupported_language(tmp_path: Path) -> None:
    audio_path = tmp_path / "english.wav"
    audio_path.write_bytes(b"fake wav bytes")

    with pytest.raises(AudioInputError, match="Unsupported language: en"):
        transcribe_path(audio_path, language="en")


def test_sidecar_transcription_integrates_with_existing_pipeline(tmp_path: Path) -> None:
    audio_path = tmp_path / "pipeline.wav"
    audio_path.write_bytes(b"fake wav bytes")
    (tmp_path / "pipeline.transcript.txt").write_text(
        "\n".join(
            [
                "operator: Здравствуйте, меня зовут Анна, компания Гипер. Звоню по вашему запросу.",
                "client: Мне нужно десять столов для нового офиса.",
                "operator: Подскажите, пожалуйста, когда нужна доставка?",
                "client: На следующей неделе.",
                "operator: Если я правильно понимаю, вам нужно десять столов на следующей неделе. Я отправлю расчет сегодня. Спасибо за звонок, до свидания.",
            ]
        ),
        encoding="utf-8",
    )

    transcript = transcribe_path(audio_path)
    evaluation = evaluate_transcript(transcript)
    report = render_manager_report(evaluation)

    assert evaluation.call_id == "pipeline"
    assert evaluation.criterion_results
    assert "# Отчет по оценке звонка: pipeline" in report


def test_sidecar_transcriber_allows_custom_suffix(tmp_path: Path) -> None:
    audio_path = tmp_path / "custom.ogg"
    audio_path.write_bytes(b"fake ogg bytes")
    custom_sidecar = tmp_path / "custom.asr.txt"
    custom_sidecar.write_text("system: Служебная реплика.", encoding="utf-8")

    transcript = transcribe_path(
        audio_path,
        provider=SidecarTranscriptTranscriber(sidecar_suffix=".asr.txt"),
    )

    assert transcript.source == str(custom_sidecar)


def test_create_transcription_provider_rejects_unknown_provider() -> None:
    with pytest.raises(AudioInputError, match="Unsupported transcription provider"):
        create_transcription_provider("unknown-provider")


def test_vosk_transcriber_fails_when_backend_is_missing(tmp_path: Path) -> None:
    audio_path = tmp_path / "real.wav"
    audio_path.write_bytes(b"fake wav bytes")
    model_dir = tmp_path / "vosk-model"
    model_dir.mkdir()
    metadata = validate_audio_input(audio_path)

    provider = VoskTranscriptTranscriber(
        model_path=model_dir,
        backend_loader=lambda: (_ for _ in ()).throw(
            AudioInputError("Vosk ASR backend is not installed.")
        ),
    )

    with pytest.raises(AudioInputError, match="Vosk ASR backend is not installed"):
        provider.transcribe(metadata)


def test_vosk_transcriber_reads_audio_through_backend(tmp_path: Path) -> None:
    audio_path = tmp_path / "real.wav"
    audio_path.write_bytes(b"real wav bytes")
    model_dir = tmp_path / "vosk-model"
    model_dir.mkdir()
    metadata = validate_audio_input(audio_path, call_id="real-call")
    seen: dict[str, object] = {}

    class FakeRecognizer:
        def __init__(self) -> None:
            self._calls = 0
            self.words_enabled: bool | None = None
            self.partial_words_enabled: bool | None = None

        def SetWords(self, enabled: bool) -> None:  # noqa: N802
            self.words_enabled = enabled

        def SetPartialWords(self, enabled: bool) -> None:  # noqa: N802
            self.partial_words_enabled = enabled

        def AcceptWaveform(self, chunk: bytes) -> bool:  # noqa: N802
            seen.setdefault("chunks", []).append(chunk)
            self._calls += 1
            return self._calls == 1

        def Result(self) -> str:  # noqa: N802
            return (
                '{"text": "здравствуйте хочу", "result": ['
                '{"word": "здравствуйте", "start": 0.0, "end": 0.4, "conf": 0.95}, '
                '{"word": "хочу", "start": 0.41, "end": 0.6, "conf": 0.91}'
                "]}",
            )[0]

        def FinalResult(self) -> str:  # noqa: N802
            return (
                '{"text": "хочу уточнить сроки поставки", "result": ['
                '{"word": "хочу", "start": 0.61, "end": 0.8, "conf": 0.9}, '
                '{"word": "уточнить", "start": 0.81, "end": 1.2, "conf": 0.92}, '
                '{"word": "сроки", "start": 1.21, "end": 1.5, "conf": 0.93}, '
                '{"word": "поставки", "start": 1.51, "end": 1.9, "conf": 0.89}'
                "]}",
            )[0]

    class FakeBackend:
        def SetLogLevel(self, level: int) -> None:  # noqa: N802
            seen["log_level"] = level

        def Model(self, model_path: str) -> object:  # noqa: N802
            seen["model_path"] = model_path
            return object()

        def KaldiRecognizer(self, model: object, sample_rate: float) -> FakeRecognizer:  # noqa: N802
            seen["sample_rate"] = sample_rate
            recognizer = FakeRecognizer()
            seen["recognizer"] = recognizer
            return recognizer

    provider = VoskTranscriptTranscriber(
        model_path=model_dir,
        backend_loader=lambda: FakeBackend(),
        audio_decoder=lambda path, rate: b"12345678",
        chunk_size=4,
    )

    transcript = transcribe_metadata(metadata, provider=provider)
    recognizer = seen["recognizer"]

    assert transcript.call_id == "real-call"
    assert transcript.source == str(audio_path)
    assert len(transcript.turns) == 1
    assert transcript.turns[0].speaker is SpeakerRole.UNKNOWN
    assert transcript.turns[0].text == "здравствуйте хочу уточнить сроки поставки"
    assert transcript.turns[0].start_seconds == 0.0
    assert transcript.turns[0].end_seconds == 1.9
    assert transcript.turns[0].confidence == 0.92
    assert seen["model_path"] == str(model_dir)
    assert seen["sample_rate"] == 16000.0
    assert seen["chunks"] == [b"1234", b"5678"]
    assert recognizer.words_enabled is True
    assert recognizer.partial_words_enabled is False


def test_transcribe_path_can_select_vosk_provider(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    audio_path = tmp_path / "selected.wav"
    audio_path.write_bytes(b"real wav bytes")
    model_dir = tmp_path / "vosk-model"
    model_dir.mkdir()

    monkeypatch.setenv(VOSK_MODEL_PATH_ENV_VAR, str(model_dir))

    created: dict[str, object] = {}

    class FakeProvider:
        def transcribe(self, metadata: AudioInputMetadata) -> TranscriptionResult:
            created["path"] = metadata.path
            return TranscriptionResult(
                turns=(TranscriptTurn(speaker=SpeakerRole.UNKNOWN, text="тест реального выбора провайдера"),),
                source=str(metadata.path),
                provider="fake-selected",
            )

    def fake_factory(provider_name: str | None = None, **kwargs: object) -> FakeProvider:
        created["provider_name"] = provider_name
        created["kwargs"] = kwargs
        return FakeProvider()

    audio_path.with_name("selected.transcript.txt").write_text(
        "unknown: тест реального выбора провайдера",
        encoding="utf-8",
    )
    monkeypatch.setattr("calleval_ai.transcription.create_transcription_provider", fake_factory)

    transcript = transcribe_path(audio_path, provider_name="vosk")

    assert transcript.turns[0].text == "тест реального выбора провайдера"
    assert created["provider_name"] == "vosk"
    assert created["kwargs"] == {"vosk_model_path": None}


def test_vosk_transcriber_splits_turns_on_pause_and_word_budget(tmp_path: Path) -> None:
    audio_path = tmp_path / "segmented.wav"
    audio_path.write_bytes(b"real wav bytes")
    model_dir = tmp_path / "vosk-model"
    model_dir.mkdir()
    metadata = validate_audio_input(audio_path, call_id="segmented-call")

    class FakeRecognizer:
        def __init__(self) -> None:
            self._calls = 0

        def AcceptWaveform(self, chunk: bytes) -> bool:  # noqa: N802
            self._calls += 1
            return self._calls <= 2

        def Result(self) -> str:  # noqa: N802
            payloads = (
                '{"text": "добрый день меня зовут", "result": ['
                '{"word": "добрый", "start": 0.0, "end": 0.2, "conf": 0.92}, '
                '{"word": "день", "start": 0.21, "end": 0.39, "conf": 0.91}, '
                '{"word": "меня", "start": 0.4, "end": 0.52, "conf": 0.9}, '
                '{"word": "зовут", "start": 0.53, "end": 0.74, "conf": 0.89}'
                "]}",
                '{"text": "анна компания гипер", "result": ['
                '{"word": "анна", "start": 0.76, "end": 0.95, "conf": 0.93}, '
                '{"word": "компания", "start": 0.96, "end": 1.3, "conf": 0.9}, '
                '{"word": "гипер", "start": 1.31, "end": 1.55, "conf": 0.88}'
                "]}",
            )
            return payloads[self._calls - 1]

        def FinalResult(self) -> str:  # noqa: N802
            return (
                '{"text": "подскажите пожалуйста сроки поставки", "result": ['
                '{"word": "подскажите", "start": 2.7, "end": 3.1, "conf": 0.91}, '
                '{"word": "пожалуйста", "start": 3.11, "end": 3.5, "conf": 0.89}, '
                '{"word": "сроки", "start": 3.51, "end": 3.8, "conf": 0.88}, '
                '{"word": "поставки", "start": 3.81, "end": 4.1, "conf": 0.87}'
                "]}",
            )[0]

    class FakeBackend:
        def SetLogLevel(self, level: int) -> None:  # noqa: N802
            return None

        def Model(self, model_path: str) -> object:  # noqa: N802
            return object()

        def KaldiRecognizer(self, model: object, sample_rate: float) -> FakeRecognizer:  # noqa: N802
            return FakeRecognizer()

    provider = VoskTranscriptTranscriber(
        model_path=model_dir,
        backend_loader=lambda: FakeBackend(),
        audio_decoder=lambda path, rate: b"12345678",
        chunk_size=4,
        segment_pause_seconds=0.8,
        segment_max_words=8,
        min_turn_words=3,
    )

    transcript = transcribe_metadata(metadata, provider=provider)

    assert [turn.text for turn in transcript.turns] == [
        "добрый день меня зовут анна компания гипер",
        "подскажите пожалуйста сроки поставки",
    ]
    assert transcript.turns[0].start_seconds == 0.0
    assert transcript.turns[0].end_seconds == 1.55
    assert transcript.turns[1].start_seconds == 2.7
    assert transcript.turns[1].end_seconds == 4.1


def test_vosk_transcriber_removes_garbage_tokens_and_repeated_overlap(tmp_path: Path) -> None:
    audio_path = tmp_path / "cleanup.wav"
    audio_path.write_bytes(b"real wav bytes")
    model_dir = tmp_path / "vosk-model"
    model_dir.mkdir()
    metadata = validate_audio_input(audio_path, call_id="cleanup-call")

    class FakeRecognizer:
        def __init__(self) -> None:
            self._calls = 0

        def AcceptWaveform(self, chunk: bytes) -> bool:  # noqa: N802
            self._calls += 1
            return self._calls == 1

        def Result(self) -> str:  # noqa: N802
            return '{"text": "[unk] добрый день [noise] хочу"}'

        def FinalResult(self) -> str:  # noqa: N802
            return '{"text": "хочу уточнить поставку"}'

    class FakeBackend:
        def SetLogLevel(self, level: int) -> None:  # noqa: N802
            return None

        def Model(self, model_path: str) -> object:  # noqa: N802
            return object()

        def KaldiRecognizer(self, model: object, sample_rate: float) -> FakeRecognizer:  # noqa: N802
            return FakeRecognizer()

    provider = VoskTranscriptTranscriber(
        model_path=model_dir,
        backend_loader=lambda: FakeBackend(),
        audio_decoder=lambda path, rate: b"12345678",
        chunk_size=4,
    )

    transcript = transcribe_metadata(metadata, provider=provider)

    assert [turn.text for turn in transcript.turns] == ["добрый день хочу уточнить поставку"]


def test_vosk_transcriber_rejects_invalid_word_payload(tmp_path: Path) -> None:
    audio_path = tmp_path / "invalid-words.wav"
    audio_path.write_bytes(b"real wav bytes")
    model_dir = tmp_path / "vosk-model"
    model_dir.mkdir()
    metadata = validate_audio_input(audio_path)

    class FakeRecognizer:
        def AcceptWaveform(self, chunk: bytes) -> bool:  # noqa: N802
            return True

        def Result(self) -> str:  # noqa: N802
            return '{"text": "тест", "result": "not-a-list"}'

        def FinalResult(self) -> str:  # noqa: N802
            return '{"text": ""}'

    class FakeBackend:
        def SetLogLevel(self, level: int) -> None:  # noqa: N802
            return None

        def Model(self, model_path: str) -> object:  # noqa: N802
            return object()

        def KaldiRecognizer(self, model: object, sample_rate: float) -> FakeRecognizer:  # noqa: N802
            return FakeRecognizer()

    provider = VoskTranscriptTranscriber(
        model_path=model_dir,
        backend_loader=lambda: FakeBackend(),
        audio_decoder=lambda path, rate: b"1234",
        chunk_size=4,
    )

    with pytest.raises(AudioInputError, match="payload field 'result' must be a list"):
        provider.transcribe(metadata)