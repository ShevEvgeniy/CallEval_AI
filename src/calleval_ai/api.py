"""Minimal WSGI API for the text-first CallEval AI MVP."""

from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from enum import Enum
from typing import Any, Callable

from .anonymization import anonymize_transcript
from .audio_ingestion import AudioInputError
from .domain import Transcript, TranscriptTurn
from .evaluator import SUPPORTED_LANGUAGE, evaluate_transcript
from .reporting import build_report_summary, render_manager_report
from .transcription import transcribe_path

JsonDict = dict[str, Any]
StartResponse = Callable[[str, list[tuple[str, str]]], Any]
WSGIEnvironment = dict[str, Any]
WSGIApplication = Callable[[WSGIEnvironment, StartResponse], list[bytes]]

_SPEAKER_ALIASES = {
    "operator": "operator",
    "manager": "operator",
    "agent": "operator",
    "оператор": "operator",
    "менеджер": "operator",
    "client": "client",
    "customer": "client",
    "caller": "client",
    "клиент": "client",
    "покупатель": "client",
    "system": "system",
    "система": "system",
    "unknown": "unknown",
    "неизвестно": "unknown",
}


def create_app() -> WSGIApplication:
    """Create the MVP WSGI app."""

    def app(
        environ: WSGIEnvironment,
        start_response: StartResponse,
    ) -> list[bytes]:
        method = environ.get("REQUEST_METHOD", "GET").upper()
        path = environ.get("PATH_INFO", "")

        try:
            if method == "GET" and path == "/health":
                return _json_response(
                    start_response,
                    "200 OK",
                    {
                        "status": "ok",
                        "service": "calleval-ai-api",
                        "supported_language": SUPPORTED_LANGUAGE,
                    },
                )
            if method == "POST" and path == "/evaluate-text":
                payload = _read_json_body(environ)
                response = evaluate_text_payload(payload)
                return _json_response(start_response, "200 OK", response)
            if method == "POST" and path == "/evaluate-audio":
                payload = _read_json_body(environ)
                response = evaluate_audio_payload(payload)
                return _json_response(start_response, "200 OK", response)
            return _json_response(
                start_response,
                "404 Not Found",
                {"error": "Not found.", "path": path, "method": method},
            )
        except ApiError as exc:
            return _json_response(start_response, exc.status, {"error": exc.message})
        except Exception as exc:  # pragma: no cover
            return _json_response(
                start_response,
                "500 Internal Server Error",
                {"error": f"Internal server error: {exc}"},
            )

    return app


def evaluate_text_payload(payload: JsonDict) -> JsonDict:
    """Run the accepted text-first pipeline from a request payload."""

    if not isinstance(payload, dict):
        raise ApiError("400 Bad Request", "Request body must be a JSON object.")

    call_id = _require_non_empty_string(payload, "call_id")
    language = _require_non_empty_string(payload, "language")
    transcript_text = _require_non_empty_string(payload, "transcript_text")
    source = payload.get("source")
    if source is not None and not isinstance(source, str):
        raise ApiError("400 Bad Request", "Field 'source' must be a string when provided.")

    if language != SUPPORTED_LANGUAGE:
        raise ApiError(
            "422 Unprocessable Entity",
            f"Unsupported language: {language}. Supported language: {SUPPORTED_LANGUAGE}.",
        )

    transcript = Transcript(
        call_id=call_id,
        language=language,
        source=source,
        turns=_parse_transcript_text(transcript_text),
    )
    return _build_pipeline_response(transcript)


def evaluate_audio_payload(payload: JsonDict) -> JsonDict:
    """Run the accepted audio -> transcript -> evaluation pipeline from a request payload."""

    if not isinstance(payload, dict):
        raise ApiError("400 Bad Request", "Request body must be a JSON object.")

    audio_path = _require_non_empty_string(payload, "audio_path")
    language = _require_non_empty_string(payload, "language")
    call_id = payload.get("call_id")
    if call_id is not None:
        if not isinstance(call_id, str) or not call_id.strip():
            raise ApiError("400 Bad Request", "Field 'call_id' must be a non-empty string when provided.")
        call_id = call_id.strip()

    transcription_provider = payload.get("transcription_provider")
    if transcription_provider is not None:
        if not isinstance(transcription_provider, str) or not transcription_provider.strip():
            raise ApiError(
                "400 Bad Request",
                "Field 'transcription_provider' must be a non-empty string when provided.",
            )
        transcription_provider = transcription_provider.strip()

    vosk_model_path = payload.get("transcription_model_path")
    if vosk_model_path is not None:
        if not isinstance(vosk_model_path, str) or not vosk_model_path.strip():
            raise ApiError(
                "400 Bad Request",
                "Field 'transcription_model_path' must be a non-empty string when provided.",
            )
        vosk_model_path = vosk_model_path.strip()

    try:
        transcript = transcribe_path(
            audio_path,
            language=language,
            call_id=call_id,
            provider_name=transcription_provider,
            vosk_model_path=vosk_model_path,
        )
    except AudioInputError as exc:
        raise ApiError("422 Unprocessable Entity", str(exc)) from exc

    return _build_pipeline_response(transcript)


def _build_pipeline_response(transcript: Transcript) -> JsonDict:
    anonymized_transcript, entities = anonymize_transcript(transcript)
    evaluation = evaluate_transcript(anonymized_transcript)
    report_summary = build_report_summary(evaluation)
    rendered_report = render_manager_report(evaluation, summary=report_summary)

    return {
        "call_id": transcript.call_id,
        "language": transcript.language,
        "anonymized_transcript": {
            "text": _render_transcript_text(anonymized_transcript),
            "turns": _to_jsonable(anonymized_transcript.turns),
        },
        "detected_entities": _to_jsonable(entities),
        "evaluation_result": _to_jsonable(evaluation),
        "report_summary": _to_jsonable(report_summary),
        "rendered_manager_report": rendered_report,
    }


def _read_json_body(environ: WSGIEnvironment) -> JsonDict:
    try:
        content_length = int(environ.get("CONTENT_LENGTH") or 0)
    except ValueError as exc:
        raise ApiError("400 Bad Request", "Invalid Content-Length header.") from exc

    body_stream = environ.get("wsgi.input")
    if body_stream is None:
        raise ApiError("400 Bad Request", "Request body is missing.")

    raw_body = body_stream.read(content_length) if content_length > 0 else b""
    if not raw_body:
        raise ApiError("400 Bad Request", "Request body must not be empty.")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ApiError("400 Bad Request", "Request body must be valid UTF-8 JSON.") from exc

    if not isinstance(payload, dict):
        raise ApiError("400 Bad Request", "Request body must be a JSON object.")
    return payload


def _parse_transcript_text(transcript_text: str) -> tuple[TranscriptTurn, ...]:
    turns: list[TranscriptTurn] = []

    for line in transcript_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        speaker, text = _parse_turn_line(stripped)
        turns.append(TranscriptTurn(speaker=speaker, text=text))

    if not turns:
        raise ApiError(
            "400 Bad Request",
            "Field 'transcript_text' must contain at least one non-empty speaker line.",
        )

    return tuple(turns)


def _parse_turn_line(line: str) -> tuple[str, str]:
    if ":" not in line:
        raise ApiError("400 Bad Request", "Each transcript line must use 'Speaker: text' format.")

    raw_speaker, raw_text = line.split(":", 1)
    speaker_key = raw_speaker.strip().lower()
    speaker = _SPEAKER_ALIASES.get(speaker_key)
    if speaker is None:
        raise ApiError("400 Bad Request", f"Unsupported speaker label: {raw_speaker.strip()}.")

    text = raw_text.strip()
    if not text:
        raise ApiError("400 Bad Request", "Transcript turn text must not be empty.")

    return speaker, text


def _render_transcript_text(transcript: Transcript) -> str:
    return "\n".join(f"{turn.speaker.value}: {turn.text}" for turn in transcript.turns)


def _require_non_empty_string(payload: JsonDict, key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ApiError("400 Bad Request", f"Field '{key}' must be a non-empty string.")
    return value.strip()


def _json_response(
    start_response: StartResponse,
    status: str,
    payload: JsonDict,
) -> list[bytes]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    start_response(
        status,
        [
            ("Content-Type", "application/json; charset=utf-8"),
            ("Content-Length", str(len(body))),
        ],
    )
    return [body]


def _to_jsonable(value: Any) -> Any:
    if is_dataclass(value):
        return _to_jsonable(asdict(value))
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, dict):
        return {key: _to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_jsonable(item) for item in value]
    return value


class ApiError(Exception):
    """Structured API error with an HTTP status."""

    def __init__(self, status: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


app = create_app()

__all__ = ["app", "create_app", "evaluate_audio_payload", "evaluate_text_payload"]
