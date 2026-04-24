"""Minimal local WSGI UI for transcript and audio submission."""

from __future__ import annotations

import html
import json
from typing import Any, Callable
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

from .api import ApiError, evaluate_audio_payload, evaluate_text_payload
from .evaluator import SUPPORTED_LANGUAGE
from .transcription import DEFAULT_TRANSCRIPTION_PROVIDER, VOSK_TRANSCRIPTION_PROVIDER

StartResponse = Callable[[str, list[tuple[str, str]]], Any]
WSGIEnvironment = dict[str, Any]
WSGIApplication = Callable[[WSGIEnvironment, StartResponse], list[bytes]]

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8080


def create_ui_app() -> WSGIApplication:
    """Create a dependency-light local UI app."""

    def app(
        environ: WSGIEnvironment,
        start_response: StartResponse,
    ) -> list[bytes]:
        method = environ.get("REQUEST_METHOD", "GET").upper()
        path = environ.get("PATH_INFO", "") or "/"

        if method == "GET" and path == "/":
            return _html_response(start_response, _render_page())
        if method == "POST" and path == "/evaluate-text":
            return _handle_text_submission(environ, start_response)
        if method == "POST" and path == "/evaluate-audio":
            return _handle_audio_submission(environ, start_response)

        return _html_response(
            start_response,
            _render_page(error=f"Страница не найдена: {method} {path}"),
            status="404 Not Found",
        )

    return app


def run_dev_server(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    app: WSGIApplication | None = None,
) -> None:
    """Run the local UI with the standard-library WSGI server."""

    active_app = app or create_ui_app()
    with make_server(host, port, active_app) as server:
        print(f"CallEval AI UI: http://{host}:{port}/")
        server.serve_forever()


def _handle_text_submission(
    environ: WSGIEnvironment,
    start_response: StartResponse,
) -> list[bytes]:
    form = _read_form_body(environ)
    payload = {
        "call_id": _form_value(form, "call_id"),
        "language": SUPPORTED_LANGUAGE,
        "transcript_text": _form_value(form, "transcript_text"),
        "source": "local-ui-text",
        "export_result_history": _form_checkbox(form, "export_result_history"),
    }
    return _render_pipeline_result(start_response, payload, evaluate_text_payload)


def _handle_audio_submission(
    environ: WSGIEnvironment,
    start_response: StartResponse,
) -> list[bytes]:
    form = _read_form_body(environ)
    payload: dict[str, Any] = {
        "audio_path": _form_value(form, "audio_path"),
        "language": SUPPORTED_LANGUAGE,
        "call_id": _form_value(form, "audio_call_id"),
        "transcription_provider": _form_value(form, "transcription_provider")
        or DEFAULT_TRANSCRIPTION_PROVIDER,
        "export_result_history": _form_checkbox(form, "export_result_history"),
    }
    vosk_model_path = _form_value(form, "transcription_model_path")
    if vosk_model_path:
        payload["transcription_model_path"] = vosk_model_path
    if not payload["call_id"]:
        payload.pop("call_id")

    return _render_pipeline_result(start_response, payload, evaluate_audio_payload)


def _render_pipeline_result(
    start_response: StartResponse,
    payload: dict[str, Any],
    evaluator: Callable[[dict[str, Any]], dict[str, Any]],
) -> list[bytes]:
    try:
        result = evaluator(payload)
    except ApiError as exc:
        return _html_response(start_response, _render_page(error=exc.message), status=exc.status)
    except Exception as exc:  # pragma: no cover
        return _html_response(
            start_response,
            _render_page(error=f"Внутренняя ошибка: {exc}"),
            status="500 Internal Server Error",
        )

    return _html_response(start_response, _render_page(result=result))


def _render_page(
    *,
    result: dict[str, Any] | None = None,
    error: str | None = None,
) -> str:
    result_html = _render_result(result) if result is not None else ""
    error_html = (
        f'<section class="notice error"><h2>Ошибка</h2><p>{_escape(error)}</p></section>'
        if error
        else ""
    )
    provider_options = "\n".join(
        [
            _option(DEFAULT_TRANSCRIPTION_PROVIDER, "sidecar"),
            _option(VOSK_TRANSCRIPTION_PROVIDER, "vosk"),
        ]
    )

    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>CallEval AI</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f6f7f9;
      --panel: #ffffff;
      --text: #1f2933;
      --muted: #5d6b7a;
      --border: #d8dee6;
      --accent: #1f7a64;
      --accent-dark: #155947;
      --error-bg: #fff1f2;
      --error-border: #e11d48;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: Arial, Helvetica, sans-serif;
      line-height: 1.45;
    }}
    main {{
      width: min(1180px, calc(100% - 32px));
      margin: 0 auto;
      padding: 24px 0 40px;
    }}
    header {{ margin-bottom: 18px; }}
    h1 {{ margin: 0 0 6px; font-size: 28px; }}
    h2 {{ margin: 0 0 14px; font-size: 20px; }}
    h3 {{ margin: 18px 0 8px; font-size: 16px; }}
    p {{ margin: 0 0 12px; color: var(--muted); }}
    .forms {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: 16px;
      align-items: start;
    }}
    section {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 18px;
    }}
    label {{
      display: block;
      margin: 12px 0 6px;
      font-weight: 700;
    }}
    .checkbox {{
      display: flex;
      align-items: center;
      gap: 10px;
      margin-top: 14px;
      font-weight: 600;
    }}
    .checkbox input {{
      width: auto;
      margin: 0;
    }}
    input, select, textarea {{
      width: 100%;
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 10px 12px;
      color: var(--text);
      font: inherit;
      background: #fff;
    }}
    textarea {{
      min-height: 220px;
      resize: vertical;
    }}
    button {{
      margin-top: 14px;
      border: 0;
      border-radius: 6px;
      padding: 10px 14px;
      background: var(--accent);
      color: #fff;
      font: inherit;
      font-weight: 700;
      cursor: pointer;
    }}
    button:hover {{ background: var(--accent-dark); }}
    .notice {{ margin: 16px 0; }}
    .error {{
      background: var(--error-bg);
      border-color: var(--error-border);
    }}
    .info {{
      background: #f2fbf7;
      border-color: #7cc9a5;
    }}
    .result {{
      margin-top: 18px;
      display: grid;
      gap: 16px;
    }}
    .summary-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 10px;
    }}
    .metric {{
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 10px;
      background: #fbfcfd;
    }}
    .metric strong {{ display: block; margin-bottom: 4px; }}
    pre {{
      margin: 0;
      white-space: pre-wrap;
      overflow-wrap: anywhere;
      background: #f3f5f7;
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 12px;
      font-family: Consolas, Monaco, monospace;
      font-size: 13px;
    }}
    @media (max-width: 860px) {{
      main {{ width: min(100% - 20px, 720px); padding-top: 16px; }}
      .forms, .summary-grid {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <main>
    <header>
      <h1>CallEval AI</h1>
      <p>Локальная форма для проверки расшифровки или аудиофайла через текущий пайплайн оценки.</p>
    </header>

    <div class="forms">
      <section>
        <h2>Расшифровка</h2>
        <form method="post" action="/evaluate-text">
          <label for="call_id">ID звонка</label>
          <input id="call_id" name="call_id" value="ui-text-check" required>

          <label for="transcript_text">Текст диалога</label>
          <textarea id="transcript_text" name="transcript_text" required>Оператор: Здравствуйте, меня зовут Анна, компания Гипер. Чем могу помочь?
Клиент: Меня зовут Иван Петров, мой номер +7 999 123-45-67. Хочу уточнить сроки поставки.
Оператор: Подскажите, пожалуйста, когда вам удобно получить доставку?
Клиент: Желательно завтра утром.
Оператор: Я отправлю подтверждение сегодня. Спасибо за звонок, до свидания.</textarea>

          <label class="checkbox" for="export_result_history_text">
            <input id="export_result_history_text" name="export_result_history" type="checkbox" value="1">
            <span>Экспортировать в history bundle</span>
          </label>

          <button type="submit">Оценить расшифровку</button>
        </form>
      </section>

      <section>
        <h2>Аудио по локальному пути</h2>
        <form method="post" action="/evaluate-audio">
          <label for="audio_call_id">ID звонка</label>
          <input id="audio_call_id" name="audio_call_id" placeholder="Можно оставить пустым">

          <label for="audio_path">Путь к аудиофайлу</label>
          <input id="audio_path" name="audio_path" placeholder="C:\\calls\\sample.wav" required>

          <label for="transcription_provider">Провайдер транскрибации</label>
          <select id="transcription_provider" name="transcription_provider">{provider_options}</select>

          <label for="transcription_model_path">Путь к модели Vosk</label>
          <input id="transcription_model_path" name="transcription_model_path" placeholder="Заполняется только для vosk">

          <label class="checkbox" for="export_result_history_audio">
            <input id="export_result_history_audio" name="export_result_history" type="checkbox" value="1">
            <span>Экспортировать в history bundle</span>
          </label>

          <button type="submit">Оценить аудио</button>
        </form>
      </section>
    </div>

    {error_html}
    {result_html}
  </main>
</body>
</html>"""


def _render_result(result: dict[str, Any]) -> str:
    summary = result.get("report_summary", {})
    evaluation = result.get("evaluation_result", {})
    entities = result.get("detected_entities", [])
    anonymized_text = result.get("anonymized_transcript", {}).get("text", "")
    rendered_report = result.get("rendered_manager_report", "")
    entity_summary = _summarize_entities(entities)
    export_html = _render_export_result(result.get("result_history_export"))

    return f"""<section class="result">
  <h2>Результат оценки</h2>
  <div class="summary-grid">
    <div class="metric"><strong>ID звонка</strong>{_escape(result.get("call_id", ""))}</div>
    <div class="metric"><strong>Статус</strong>{_escape(summary.get("overall_status", ""))}</div>
    <div class="metric"><strong>Балл</strong>{_escape(_score_text(evaluation))}</div>
  </div>

  <div>
    <h3>Обнаруженные сущности</h3>
    <pre>{_escape(entity_summary)}</pre>
  </div>

  <div>
    <h3>Обезличенная расшифровка</h3>
    <pre>{_escape(anonymized_text)}</pre>
  </div>

  <div>
    <h3>Отчет для руководителя</h3>
    <pre>{_escape(rendered_report)}</pre>
  </div>

  {export_html}
</section>"""


def _read_form_body(environ: WSGIEnvironment) -> dict[str, list[str]]:
    try:
        content_length = int(environ.get("CONTENT_LENGTH") or 0)
    except ValueError:
        return {}

    body_stream = environ.get("wsgi.input")
    raw_body = body_stream.read(content_length) if body_stream and content_length > 0 else b""
    return parse_qs(raw_body.decode("utf-8", errors="replace"), keep_blank_values=True)


def _form_value(form: dict[str, list[str]], key: str) -> str:
    values = form.get(key, [""])
    return values[0].strip() if values else ""


def _form_checkbox(form: dict[str, list[str]], key: str) -> bool:
    return bool(form.get(key))


def _html_response(
    start_response: StartResponse,
    body: str,
    *,
    status: str = "200 OK",
) -> list[bytes]:
    encoded = body.encode("utf-8")
    start_response(
        status,
        [
            ("Content-Type", "text/html; charset=utf-8"),
            ("Content-Length", str(len(encoded))),
        ],
    )
    return [encoded]


def _option(value: str, label: str) -> str:
    return f'<option value="{_escape(value)}">{_escape(label)}</option>'


def _summarize_entities(entities: Any) -> str:
    if not entities:
        return "Сущности не обнаружены."
    return json.dumps(entities, ensure_ascii=False, indent=2)


def _score_text(evaluation: dict[str, Any]) -> str:
    total = evaluation.get("total_score", "")
    maximum = evaluation.get("max_score", "")
    percentage = evaluation.get("percentage", "")
    return f"{total}/{maximum} ({percentage}%)"


def _render_export_result(export_result: Any) -> str:
    if not isinstance(export_result, dict) or not export_result.get("requested"):
        return ""

    if export_result.get("succeeded"):
        export_body = "\n".join(
            [
                f"bundle_dir: {export_result.get('bundle_dir', '')}",
                f"manifest_path: {export_result.get('manifest_path', '')}",
                f"manager_report_path: {export_result.get('manager_report_path', '')}",
            ]
        )
        css_class = "notice info"
        title = "Экспорт result history"
    else:
        export_body = export_result.get("error", "Неизвестная ошибка экспорта.")
        css_class = "notice error"
        title = "Экспорт result history не удался"

    return f"""<section class="{css_class}">
  <h3>{_escape(title)}</h3>
  <pre>{_escape(export_body)}</pre>
</section>"""


def _escape(value: Any) -> str:
    return html.escape(str(value), quote=True)


app = create_ui_app()

__all__ = ["app", "create_ui_app", "run_dev_server"]


if __name__ == "__main__":  # pragma: no cover
    run_dev_server()
