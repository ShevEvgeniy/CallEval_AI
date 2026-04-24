import io
from pathlib import Path
from urllib.parse import urlencode

from calleval_ai.ui import app


def _request(method: str, path: str, form: dict[str, str] | None = None) -> tuple[str, str]:
    body = b""
    if form is not None:
        body = urlencode(form).encode("utf-8")

    captured: dict[str, object] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        captured["status"] = status
        captured["headers"] = headers

    response = app(
        {
            "REQUEST_METHOD": method,
            "PATH_INFO": path,
            "CONTENT_LENGTH": str(len(body)),
            "CONTENT_TYPE": "application/x-www-form-urlencoded",
            "wsgi.input": io.BytesIO(body),
        },
        start_response,
    )

    return captured["status"], b"".join(response).decode("utf-8")


def test_ui_page_renders_submission_forms() -> None:
    status, body = _request("GET", "/")

    assert status == "200 OK"
    assert "Расшифровка" in body
    assert 'action="/evaluate-text"' in body
    assert "Аудио по локальному пути" in body
    assert 'action="/evaluate-audio"' in body
    assert 'name="export_result_history"' in body
    assert "sidecar" in body
    assert "vosk" in body


def test_ui_text_submission_renders_pipeline_result() -> None:
    status, body = _request(
        "POST",
        "/evaluate-text",
        {
            "call_id": "ui-text-1",
            "transcript_text": "\n".join(
                (
                    "Оператор: Здравствуйте, меня зовут Анна, компания Гипер. Чем могу помочь?",
                    "Клиент: Меня зовут Иван Петров, мой номер +7 999 123-45-67. Хочу уточнить сроки поставки.",
                    "Оператор: Подскажите, пожалуйста, когда вам удобно получить доставку?",
                    "Клиент: Желательно завтра утром.",
                    "Оператор: Я отправлю подтверждение сегодня. Спасибо за звонок, до свидания.",
                )
            ),
        },
    )

    assert status == "200 OK"
    assert "Результат оценки" in body
    assert "ui-text-1" in body
    assert "[PHONE]" in body
    assert "Отчет для руководителя" in body


def test_ui_audio_submission_renders_sidecar_result(tmp_path: Path) -> None:
    audio_path = tmp_path / "ui-audio.wav"
    audio_path.write_bytes(b"fake wav bytes")
    audio_path.with_name("ui-audio.transcript.txt").write_text(
        "\n".join(
            (
                "оператор: Здравствуйте, меня зовут Анна, компания Гипер.",
                "клиент: Мой номер +7 999 123-45-67, хочу уточнить сроки поставки.",
                "оператор: Подскажите, пожалуйста, когда нужна доставка?",
                "оператор: Я отправлю подтверждение сегодня. Спасибо за звонок.",
            )
        ),
        encoding="utf-8",
    )

    status, body = _request(
        "POST",
        "/evaluate-audio",
        {
            "audio_call_id": "ui-audio-1",
            "audio_path": str(audio_path),
            "transcription_provider": "sidecar",
            "transcription_model_path": "",
        },
    )

    assert status == "200 OK"
    assert "Результат оценки" in body
    assert "ui-audio-1" in body
    assert "[PHONE]" in body
    assert "Обезличенная расшифровка" in body


def test_ui_displays_api_errors() -> None:
    status, body = _request(
        "POST",
        "/evaluate-text",
        {
            "call_id": "ui-error",
            "transcript_text": "Текст без метки спикера",
        },
    )

    assert status == "400 Bad Request"
    assert "Ошибка" in body
    assert "Each transcript line must use" in body


def test_ui_text_submission_surfaces_result_history_export_metadata(
    monkeypatch,
    tmp_path: Path,
) -> None:
    def fake_export_result_bundle(**kwargs):  # type: ignore[no-untyped-def]
        from calleval_ai.result_history import ResultExportPaths

        bundle_dir = tmp_path / "ui-export"
        return ResultExportPaths(
            bundle_dir=bundle_dir,
            manifest_path=bundle_dir / "manifest.json",
            anonymized_transcript_path=bundle_dir / "anonymized_transcript.txt",
            evaluation_result_path=bundle_dir / "evaluation_result.json",
            report_summary_path=bundle_dir / "report_summary.json",
            manager_report_path=bundle_dir / "manager_report.md",
        )

    monkeypatch.setattr("calleval_ai.api.export_result_bundle", fake_export_result_bundle)

    status, body = _request(
        "POST",
        "/evaluate-text",
        {
            "call_id": "ui-export-1",
            "transcript_text": "\n".join(
                (
                    "Оператор: Здравствуйте, меня зовут Анна.",
                    "Клиент: Мой номер +7 999 123-45-67, хочу уточнить сроки поставки.",
                )
            ),
            "export_result_history": "1",
        },
    )

    assert status == "200 OK"
    assert "Экспорт result history" in body
    assert str(tmp_path / "ui-export") in body


def test_ui_text_submission_shows_export_failure_without_losing_result(monkeypatch) -> None:
    def fake_export_result_bundle(**kwargs):  # type: ignore[no-untyped-def]
        raise OSError("disk is full")

    monkeypatch.setattr("calleval_ai.api.export_result_bundle", fake_export_result_bundle)

    status, body = _request(
        "POST",
        "/evaluate-text",
        {
            "call_id": "ui-export-fail",
            "transcript_text": "\n".join(
                (
                    "Оператор: Здравствуйте, меня зовут Анна.",
                    "Клиент: Мой номер +7 999 123-45-67, хочу уточнить сроки поставки.",
                )
            ),
            "export_result_history": "1",
        },
    )

    assert status == "200 OK"
    assert "ui-export-fail" in body
    assert "disk is full" in body
