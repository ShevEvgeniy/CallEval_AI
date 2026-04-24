import io
import json
from pathlib import Path

import pytest

from calleval_ai.api import app
from calleval_ai.result_history import ResultExportPaths


def _request(method: str, path: str, payload: dict | None = None) -> tuple[str, dict]:
    body = b""
    if payload is not None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    captured: dict[str, object] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        captured["status"] = status
        captured["headers"] = headers

    response = app(
        {
            "REQUEST_METHOD": method,
            "PATH_INFO": path,
            "CONTENT_LENGTH": str(len(body)),
            "CONTENT_TYPE": "application/json",
            "wsgi.input": io.BytesIO(body),
        },
        start_response,
    )

    response_body = b"".join(response).decode("utf-8")
    return captured["status"], json.loads(response_body)


def test_health_endpoint_returns_ok_status() -> None:
    status, payload = _request("GET", "/health")

    assert status == "200 OK"
    assert payload == {
        "status": "ok",
        "service": "calleval-ai-api",
        "supported_language": "ru",
    }


def test_evaluate_text_returns_structured_pipeline_output() -> None:
    status, payload = _request(
        "POST",
        "/evaluate-text",
        {
            "call_id": "call-api-1",
            "language": "ru",
            "transcript_text": "\n".join(
                (
                    "Оператор: Здравствуйте, меня зовут Анна, компания Гипер. Чем могу помочь?",
                    "Клиент: Меня зовут Иван Петров, мой номер +7 999 123-45-67. Хочу уточнить сроки поставки.",
                    "Оператор: Подскажите, пожалуйста, когда вам удобно получить доставку?",
                    "Клиент: Желательно завтра утром.",
                    "Оператор: Я отправлю подтверждение сегодня. Спасибо за звонок, до свидания.",
                )
            ),
            "source": "synthetic-api-test",
        },
    )

    assert status == "200 OK"
    assert payload["call_id"] == "call-api-1"
    assert payload["language"] == "ru"
    assert "[PHONE]" in payload["anonymized_transcript"]["text"]
    assert "[NAME]" in payload["anonymized_transcript"]["text"]
    assert payload["detected_entities"]
    assert any(entity["entity_type"] == "phone" for entity in payload["detected_entities"])
    assert any(entity["entity_type"] == "name" for entity in payload["detected_entities"])
    assert payload["evaluation_result"]["call_id"] == "call-api-1"
    assert payload["evaluation_result"]["criterion_results"]
    assert payload["report_summary"]["call_id"] == "call-api-1"
    assert "short_summary" in payload["report_summary"]
    assert "call-api-1" in payload["rendered_manager_report"]
    assert payload["result_history_export"] == {"requested": False, "succeeded": False}


def test_evaluate_text_explicitly_triggers_result_history_export(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: dict[str, object] = {}
    export_paths = ResultExportPaths(
        bundle_dir=tmp_path / "bundle",
        manifest_path=tmp_path / "bundle" / "manifest.json",
        anonymized_transcript_path=tmp_path / "bundle" / "anonymized_transcript.txt",
        evaluation_result_path=tmp_path / "bundle" / "evaluation_result.json",
        report_summary_path=tmp_path / "bundle" / "report_summary.json",
        manager_report_path=tmp_path / "bundle" / "manager_report.md",
    )

    def fake_export_result_bundle(**kwargs):  # type: ignore[no-untyped-def]
        captured.update(kwargs)
        return export_paths

    monkeypatch.setattr("calleval_ai.api.export_result_bundle", fake_export_result_bundle)

    status, payload = _request(
        "POST",
        "/evaluate-text",
        {
            "call_id": "call-api-export",
            "language": "ru",
            "transcript_text": "\n".join(
                (
                    "Оператор: Здравствуйте, меня зовут Анна.",
                    "Клиент: Мой номер +7 999 123-45-67, хочу уточнить сроки поставки.",
                )
            ),
            "export_result_history": True,
            "result_history_export_root": str(tmp_path),
        },
    )

    assert status == "200 OK"
    assert captured["export_root"] == tmp_path
    assert payload["result_history_export"] == {
        "requested": True,
        "succeeded": True,
        "bundle_dir": str(export_paths.bundle_dir),
        "manifest_path": str(export_paths.manifest_path),
        "anonymized_transcript_path": str(export_paths.anonymized_transcript_path),
        "evaluation_result_path": str(export_paths.evaluation_result_path),
        "report_summary_path": str(export_paths.report_summary_path),
        "manager_report_path": str(export_paths.manager_report_path),
    }


def test_evaluate_text_keeps_successful_result_when_export_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_export_result_bundle(**kwargs):  # type: ignore[no-untyped-def]
        raise OSError("disk is full")

    monkeypatch.setattr("calleval_ai.api.export_result_bundle", fake_export_result_bundle)

    status, payload = _request(
        "POST",
        "/evaluate-text",
        {
            "call_id": "call-api-export-fail",
            "language": "ru",
            "transcript_text": "\n".join(
                (
                    "Оператор: Здравствуйте, меня зовут Анна.",
                    "Клиент: Мой номер +7 999 123-45-67, хочу уточнить сроки поставки.",
                )
            ),
            "export_result_history": True,
        },
    )

    assert status == "200 OK"
    assert payload["evaluation_result"]["call_id"] == "call-api-export-fail"
    assert payload["report_summary"]["call_id"] == "call-api-export-fail"
    assert payload["result_history_export"] == {
        "requested": True,
        "succeeded": False,
        "error": "disk is full",
    }


def test_evaluate_text_rejects_non_boolean_export_result_history() -> None:
    status, payload = _request(
        "POST",
        "/evaluate-text",
        {
            "call_id": "call-api-export-invalid",
            "language": "ru",
            "transcript_text": "\n".join(
                (
                    "Оператор: Здравствуйте, меня зовут Анна.",
                    "Клиент: Хочу уточнить сроки поставки.",
                )
            ),
            "export_result_history": "true",
        },
    )

    assert status == "400 Bad Request"
    assert payload["error"] == "Field 'export_result_history' must be a boolean when provided."


def test_evaluate_text_accepts_russian_speaker_aliases() -> None:
    status, payload = _request(
        "POST",
        "/evaluate-text",
        {
            "call_id": "call-api-ru-speakers",
            "language": "ru",
            "transcript_text": "\n".join(
                (
                    "Оператор: Здравствуйте, меня зовут Анна.",
                    "Клиент: Мой номер +7 999 123-45-67, хочу уточнить сроки поставки.",
                    "Оператор: Спасибо за звонок, я отправлю подтверждение сегодня.",
                )
            ),
        },
    )

    assert status == "200 OK"
    assert payload["call_id"] == "call-api-ru-speakers"
    assert payload["language"] == "ru"
    assert payload["anonymized_transcript"]["turns"][0]["speaker"] == "operator"
    assert payload["anonymized_transcript"]["turns"][1]["speaker"] == "client"
    assert "[PHONE]" in payload["anonymized_transcript"]["text"]


def test_evaluate_text_accepts_additional_russian_speaker_aliases() -> None:
    status, payload = _request(
        "POST",
        "/evaluate-text",
        {
            "call_id": "call-api-extra-ru-speakers",
            "language": "ru",
            "transcript_text": "\n".join(
                (
                    "Менеджер: Здравствуйте, я перезваниваю по заявке.",
                    "Покупатель: Мне нужен прайс и условия поставки.",
                    "Система: Соединение установлено.",
                    "Неизвестно: Плохо слышно.",
                )
            ),
        },
    )

    assert status == "200 OK"
    assert payload["call_id"] == "call-api-extra-ru-speakers"
    assert payload["anonymized_transcript"]["turns"][0]["speaker"] == "operator"
    assert payload["anonymized_transcript"]["turns"][1]["speaker"] == "client"
    assert payload["anonymized_transcript"]["turns"][2]["speaker"] == "system"
    assert payload["anonymized_transcript"]["turns"][3]["speaker"] == "unknown"


def test_evaluate_text_rejects_unsupported_language() -> None:
    status, payload = _request(
        "POST",
        "/evaluate-text",
        {
            "call_id": "call-api-en",
            "language": "en",
            "transcript_text": "Operator: Hello, this is Anna.",
        },
    )

    assert status == "422 Unprocessable Entity"
    assert payload["error"] == "Unsupported language: en. Supported language: ru."


def test_evaluate_text_requires_speaker_line_format() -> None:
    status, payload = _request(
        "POST",
        "/evaluate-text",
        {
            "call_id": "call-api-invalid",
            "language": "ru",
            "transcript_text": "Просто текст без префикса спикера",
        },
    )

    assert status == "400 Bad Request"
    assert payload["error"] == "Each transcript line must use 'Speaker: text' format."


def test_evaluate_audio_returns_structured_pipeline_output(tmp_path: Path) -> None:
    audio_path = tmp_path / "api-call.wav"
    audio_path.write_bytes(b"fake wav bytes")
    audio_path.with_name("api-call.transcript.txt").write_text(
        "\n".join(
            (
                "operator: Меня зовут Анна, компания Гипер. Чем могу помочь?",
                "client: Меня зовут Иван Петров, мой номер +7 999 123-45-67. Хочу уточнить сроки поставки.",
                "operator: Подскажите, пожалуйста, когда вам удобно получить доставку?",
                "client: Желательно завтра утром.",
                "operator: Я отправлю подтверждение сегодня. Спасибо за звонок, до свидания.",
            )
        ),
        encoding="utf-8",
    )

    status, payload = _request(
        "POST",
        "/evaluate-audio",
        {
            "audio_path": str(audio_path),
            "language": "ru",
            "call_id": "call-audio-api-1",
        },
    )

    assert status == "200 OK"
    assert payload["call_id"] == "call-audio-api-1"
    assert payload["language"] == "ru"
    assert "[PHONE]" in payload["anonymized_transcript"]["text"]
    assert payload["detected_entities"]
    assert any(entity["entity_type"] == "phone" for entity in payload["detected_entities"])
    assert payload["evaluation_result"]["call_id"] == "call-audio-api-1"
    assert payload["report_summary"]["call_id"] == "call-audio-api-1"
    assert "call-audio-api-1" in payload["rendered_manager_report"]


def test_evaluate_audio_requires_audio_path() -> None:
    status, payload = _request("POST", "/evaluate-audio", {"language": "ru"})

    assert status == "400 Bad Request"
    assert payload["error"] == "Field 'audio_path' must be a non-empty string."


def test_evaluate_audio_rejects_missing_sidecar(tmp_path: Path) -> None:
    audio_path = tmp_path / "missing-sidecar.wav"
    audio_path.write_bytes(b"fake wav bytes")

    status, payload = _request(
        "POST",
        "/evaluate-audio",
        {"audio_path": str(audio_path), "language": "ru"},
    )

    assert status == "422 Unprocessable Entity"
    assert "Transcription sidecar file does not exist" in payload["error"]


def test_evaluate_audio_rejects_unsupported_audio_format(tmp_path: Path) -> None:
    audio_path = tmp_path / "call.txt"
    audio_path.write_text("not audio", encoding="utf-8")

    status, payload = _request(
        "POST",
        "/evaluate-audio",
        {"audio_path": str(audio_path), "language": "ru"},
    )

    assert status == "422 Unprocessable Entity"
    assert "Unsupported audio format" in payload["error"]


def test_evaluate_audio_rejects_unsupported_language(tmp_path: Path) -> None:
    audio_path = tmp_path / "english.wav"
    audio_path.write_bytes(b"fake wav bytes")

    status, payload = _request(
        "POST",
        "/evaluate-audio",
        {"audio_path": str(audio_path), "language": "en"},
    )

    assert status == "422 Unprocessable Entity"
    assert payload["error"] == "Unsupported language: en. Supported language: ru."


def test_evaluate_audio_rejects_invalid_sidecar_content(tmp_path: Path) -> None:
    audio_path = tmp_path / "invalid-sidecar.wav"
    audio_path.write_bytes(b"fake wav bytes")
    audio_path.with_name("invalid-sidecar.transcript.txt").write_text(
        "просто текст без speaker prefix",
        encoding="utf-8",
    )

    status, payload = _request(
        "POST",
        "/evaluate-audio",
        {"audio_path": str(audio_path), "language": "ru"},
    )

    assert status == "422 Unprocessable Entity"
    assert "Each transcription sidecar line must use 'speaker: text' format." in payload["error"]


def test_evaluate_audio_passes_provider_selection_to_transcription(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    def fake_transcribe_path(  # type: ignore[no-untyped-def]
        path,
        language="ru",
        *,
        call_id=None,
        provider=None,
        provider_name=None,
        vosk_model_path=None,
    ):
        captured["path"] = path
        captured["language"] = language
        captured["call_id"] = call_id
        captured["provider_name"] = provider_name
        captured["vosk_model_path"] = vosk_model_path
        from calleval_ai.domain import SpeakerRole, Transcript, TranscriptTurn

        return Transcript(
            call_id="api-real-asr",
            language="ru",
            source=str(path),
            turns=(TranscriptTurn(speaker=SpeakerRole.UNKNOWN, text="здравствуйте"),),
        )

    monkeypatch.setattr("calleval_ai.api.transcribe_path", fake_transcribe_path)

    status, payload = _request(
        "POST",
        "/evaluate-audio",
        {
            "audio_path": "C:/tmp/sample.wav",
            "language": "ru",
            "call_id": "api-real-asr",
            "transcription_provider": "vosk",
            "transcription_model_path": "C:/models/vosk-ru",
        },
    )

    assert status == "200 OK"
    assert payload["call_id"] == "api-real-asr"
    assert captured == {
        "path": "C:/tmp/sample.wav",
        "language": "ru",
        "call_id": "api-real-asr",
        "provider_name": "vosk",
        "vosk_model_path": "C:/models/vosk-ru",
    }
