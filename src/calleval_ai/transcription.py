"""Transcription layer built on top of audio ingestion."""

from __future__ import annotations

import importlib
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Protocol

from .audio_ingestion import AudioInputError, AudioInputMetadata, validate_audio_input
from .domain import SpeakerRole, Transcript, TranscriptTurn
from .evaluator import SUPPORTED_LANGUAGE

DEFAULT_SIDECAR_SUFFIX = ".transcript.txt"
DEFAULT_TRANSCRIPTION_PROVIDER = "sidecar"
VOSK_TRANSCRIPTION_PROVIDER = "vosk"
SUPPORTED_TRANSCRIPTION_PROVIDERS = frozenset(
    {DEFAULT_TRANSCRIPTION_PROVIDER, VOSK_TRANSCRIPTION_PROVIDER}
)
VOSK_MODEL_PATH_ENV_VAR = "CALLEVAL_AI_VOSK_MODEL_PATH"
DEFAULT_VOSK_SAMPLE_RATE = 16_000
DEFAULT_VOSK_CHUNK_SIZE = 4_000
DEFAULT_VOSK_SEGMENT_PAUSE_SECONDS = 0.5
DEFAULT_VOSK_SEGMENT_MAX_WORDS = 24
DEFAULT_VOSK_MIN_TURN_WORDS = 3

_SPEAKER_ALIASES = {
    "operator": SpeakerRole.OPERATOR,
    "manager": SpeakerRole.OPERATOR,
    "agent": SpeakerRole.OPERATOR,
    "оператор": SpeakerRole.OPERATOR,
    "менеджер": SpeakerRole.OPERATOR,
    "client": SpeakerRole.CLIENT,
    "customer": SpeakerRole.CLIENT,
    "caller": SpeakerRole.CLIENT,
    "клиент": SpeakerRole.CLIENT,
    "покупатель": SpeakerRole.CLIENT,
    "system": SpeakerRole.SYSTEM,
    "система": SpeakerRole.SYSTEM,
    "unknown": SpeakerRole.UNKNOWN,
    "неизвестно": SpeakerRole.UNKNOWN,
}

_VOSK_GARBAGE_TOKENS = frozenset(
    {
        "[unk]",
        "<unk>",
        "[noise]",
        "<noise>",
        "[silence]",
        "<silence>",
        "[spk]",
        "<spk>",
    }
)
_WHITESPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True, slots=True)
class _VoskWord:
    text: str
    start_seconds: float | None = None
    end_seconds: float | None = None
    confidence: float | None = None


@dataclass(frozen=True, slots=True)
class _VoskSegment:
    text: str
    words: tuple[_VoskWord, ...] = ()

    @property
    def start_seconds(self) -> float | None:
        for word in self.words:
            if word.start_seconds is not None:
                return word.start_seconds
        return None

    @property
    def end_seconds(self) -> float | None:
        for word in reversed(self.words):
            if word.end_seconds is not None:
                return word.end_seconds
        return None

    @property
    def confidence(self) -> float | None:
        confidences = [word.confidence for word in self.words if word.confidence is not None]
        if not confidences:
            return None
        return round(sum(confidences) / len(confidences), 3)


@dataclass(frozen=True, slots=True)
class TranscriptionResult:
    """Provider output before conversion into the public Transcript model."""

    turns: tuple[TranscriptTurn, ...]
    source: str
    provider: str

    def __post_init__(self) -> None:
        if not self.turns:
            raise AudioInputError("Transcription result must contain at least one turn.")
        for turn in self.turns:
            if not isinstance(turn, TranscriptTurn):
                raise TypeError("turns must contain TranscriptTurn instances.")
        if not isinstance(self.source, str) or not self.source.strip():
            raise AudioInputError("Transcription result source must be a non-empty string.")
        if not isinstance(self.provider, str) or not self.provider.strip():
            raise AudioInputError("Transcription result provider must be a non-empty string.")


class TranscriptionProvider(Protocol):
    """Boundary for concrete transcription adapters."""

    def transcribe(self, metadata: AudioInputMetadata) -> TranscriptionResult:
        """Produce a transcription result from validated audio metadata."""


class VoskBackend(Protocol):
    """Minimal runtime surface needed from the optional vosk package."""

    def Model(self, model_path: str) -> Any:  # noqa: N802 - external API shape
        """Load a Vosk model."""

    def KaldiRecognizer(self, model: Any, sample_rate: float) -> Any:  # noqa: N802
        """Create a recognizer bound to the loaded model."""

    def SetLogLevel(self, level: int) -> None:  # noqa: N802
        """Adjust Vosk logging verbosity."""


class SidecarTranscriptTranscriber:
    """Read deterministic transcript sidecars placed next to local audio files."""

    def __init__(
        self,
        *,
        sidecar_suffix: str = DEFAULT_SIDECAR_SUFFIX,
        provider_name: str = "sidecar_text",
    ) -> None:
        normalized_suffix = sidecar_suffix.strip()
        if not normalized_suffix:
            raise ValueError("sidecar_suffix must not be empty.")
        self._sidecar_suffix = normalized_suffix
        self._provider_name = provider_name.strip() or "sidecar_text"

    def get_sidecar_path(self, metadata: AudioInputMetadata) -> Path:
        return metadata.path.with_name(f"{metadata.path.stem}{self._sidecar_suffix}")

    def transcribe(self, metadata: AudioInputMetadata) -> TranscriptionResult:
        sidecar_path = self.get_sidecar_path(metadata)
        if not sidecar_path.exists():
            raise AudioInputError(
                "Transcription sidecar file does not exist: "
                f"{sidecar_path}."
            )
        if not sidecar_path.is_file():
            raise AudioInputError(
                "Transcription sidecar path must point to a file: "
                f"{sidecar_path}."
            )

        text = sidecar_path.read_text(encoding="utf-8").strip()
        if not text:
            raise AudioInputError(
                f"Transcription sidecar is empty: {sidecar_path}."
            )

        turns = _parse_sidecar_text(text, source_path=sidecar_path)
        return TranscriptionResult(
            turns=turns,
            source=str(sidecar_path),
            provider=self._provider_name,
        )


class VoskTranscriptTranscriber:
    """Offline ASR adapter backed by the optional local Vosk runtime."""

    def __init__(
        self,
        *,
        model_path: str | Path | None = None,
        provider_name: str = VOSK_TRANSCRIPTION_PROVIDER,
        sample_rate: int = DEFAULT_VOSK_SAMPLE_RATE,
        chunk_size: int = DEFAULT_VOSK_CHUNK_SIZE,
        segment_pause_seconds: float = DEFAULT_VOSK_SEGMENT_PAUSE_SECONDS,
        segment_max_words: int = DEFAULT_VOSK_SEGMENT_MAX_WORDS,
        min_turn_words: int = DEFAULT_VOSK_MIN_TURN_WORDS,
        backend_loader: Callable[[], VoskBackend] | None = None,
        audio_decoder: Callable[[Path, int], bytes] | None = None,
    ) -> None:
        if sample_rate <= 0:
            raise ValueError("sample_rate must be greater than 0.")
        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than 0.")
        if segment_pause_seconds < 0:
            raise ValueError("segment_pause_seconds must be non-negative.")
        if segment_max_words <= 0:
            raise ValueError("segment_max_words must be greater than 0.")
        if min_turn_words <= 0:
            raise ValueError("min_turn_words must be greater than 0.")

        self._provider_name = provider_name.strip() or VOSK_TRANSCRIPTION_PROVIDER
        self._model_path = Path(model_path).expanduser() if model_path is not None else None
        self._sample_rate = sample_rate
        self._chunk_size = chunk_size
        self._segment_pause_seconds = segment_pause_seconds
        self._segment_max_words = segment_max_words
        self._min_turn_words = min_turn_words
        self._backend_loader = backend_loader or _load_vosk_backend
        self._audio_decoder = audio_decoder or _decode_audio_with_ffmpeg
        self._model: Any | None = None

    def transcribe(self, metadata: AudioInputMetadata) -> TranscriptionResult:
        if metadata.language != SUPPORTED_LANGUAGE:
            raise AudioInputError(
                f"Unsupported language: {metadata.language}. "
                f"Supported language: {SUPPORTED_LANGUAGE}."
            )

        backend = self._backend_loader()
        model_path = self._resolve_model_path()
        try:
            backend.SetLogLevel(-1)
        except AttributeError:
            pass
        model = self._get_or_load_model(backend, model_path)
        audio_bytes = self._audio_decoder(metadata.path, self._sample_rate)

        try:
            recognizer = backend.KaldiRecognizer(model, float(self._sample_rate))
        except Exception as exc:
            raise AudioInputError(f"Failed to initialize Vosk recognizer: {exc}") from exc
        _configure_vosk_recognizer(recognizer)

        raw_segments = _run_vosk_recognition(
            recognizer,
            audio_bytes,
            chunk_size=self._chunk_size,
        )
        turns = _build_vosk_turns(
            raw_segments,
            segment_pause_seconds=self._segment_pause_seconds,
            segment_max_words=self._segment_max_words,
            min_turn_words=self._min_turn_words,
        )
        if not turns:
            raise AudioInputError(
                f"Vosk ASR produced empty text for audio file: {metadata.path}."
            )

        return TranscriptionResult(
            turns=turns,
            source=str(metadata.path),
            provider=self._provider_name,
        )

    def _resolve_model_path(self) -> Path:
        candidate = self._model_path
        if candidate is None:
            env_value = os.getenv(VOSK_MODEL_PATH_ENV_VAR, "").strip()
            if env_value:
                candidate = Path(env_value).expanduser()
        if candidate is None:
            raise AudioInputError(
                "Vosk model path is not configured. "
                f"Set {VOSK_MODEL_PATH_ENV_VAR} or pass vosk_model_path explicitly."
            )
        if not candidate.exists() or not candidate.is_dir():
            raise AudioInputError(f"Vosk model directory does not exist: {candidate}.")
        return candidate

    def _get_or_load_model(self, backend: VoskBackend, model_path: Path) -> Any:
        if self._model is None:
            try:
                self._model = backend.Model(str(model_path))
            except Exception as exc:
                raise AudioInputError(
                    f"Failed to load Vosk model from {model_path}: {exc}"
                ) from exc
        return self._model


def create_transcription_provider(
    provider_name: str | None = None,
    *,
    sidecar_suffix: str = DEFAULT_SIDECAR_SUFFIX,
    vosk_model_path: str | Path | None = None,
) -> TranscriptionProvider:
    """Build a concrete provider from a narrow provider name selector."""

    normalized_name = (provider_name or DEFAULT_TRANSCRIPTION_PROVIDER).strip().lower()
    if normalized_name == DEFAULT_TRANSCRIPTION_PROVIDER:
        return SidecarTranscriptTranscriber(sidecar_suffix=sidecar_suffix)
    if normalized_name == VOSK_TRANSCRIPTION_PROVIDER:
        return VoskTranscriptTranscriber(model_path=vosk_model_path)

    supported = ", ".join(sorted(SUPPORTED_TRANSCRIPTION_PROVIDERS))
    raise AudioInputError(
        f"Unsupported transcription provider: {provider_name}. "
        f"Supported providers: {supported}."
    )


def transcribe_metadata(
    metadata: AudioInputMetadata,
    *,
    provider: TranscriptionProvider | None = None,
    provider_name: str | None = None,
    vosk_model_path: str | Path | None = None,
) -> Transcript:
    """Convert validated audio metadata into the public Transcript model."""

    if not isinstance(metadata, AudioInputMetadata):
        raise TypeError("metadata must be an AudioInputMetadata instance.")
    if metadata.language != SUPPORTED_LANGUAGE:
        raise AudioInputError(
            f"Unsupported language: {metadata.language}. "
            f"Supported language: {SUPPORTED_LANGUAGE}."
        )

    if provider is not None and provider_name is not None:
        raise ValueError("provider and provider_name cannot be used together.")

    active_provider = provider or create_transcription_provider(
        provider_name,
        vosk_model_path=vosk_model_path,
    )
    result = active_provider.transcribe(metadata)
    if not result.turns:
        raise AudioInputError("Transcription provider returned no transcript turns.")

    return Transcript(
        call_id=metadata.call_id,
        language=metadata.language,
        turns=result.turns,
        source=result.source,
    )


def transcribe_path(
    path: str | Path,
    language: str = SUPPORTED_LANGUAGE,
    *,
    call_id: str | None = None,
    provider: TranscriptionProvider | None = None,
    provider_name: str | None = None,
    vosk_model_path: str | Path | None = None,
) -> Transcript:
    """Validate a local audio file path and transcribe it through a concrete provider."""

    metadata = validate_audio_input(path, language=language, call_id=call_id)
    return transcribe_metadata(
        metadata,
        provider=provider,
        provider_name=provider_name,
        vosk_model_path=vosk_model_path,
    )


def _parse_sidecar_text(text: str, *, source_path: Path) -> tuple[TranscriptTurn, ...]:
    turns: list[TranscriptTurn] = []

    for line_number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        if ":" not in stripped:
            raise AudioInputError(
                "Each transcription sidecar line must use 'speaker: text' format. "
                f"Invalid line {line_number} in {source_path}."
            )

        raw_speaker, raw_text = stripped.split(":", 1)
        speaker_key = raw_speaker.strip().lower()
        speaker = _SPEAKER_ALIASES.get(speaker_key)
        if speaker is None:
            supported = ", ".join(sorted(_SPEAKER_ALIASES))
            raise AudioInputError(
                f"Unsupported speaker label '{raw_speaker.strip()}' in {source_path}. "
                f"Supported labels: {supported}."
            )

        turn_text = raw_text.strip()
        if not turn_text:
            raise AudioInputError(
                f"Transcript turn text must not be empty in {source_path} at line {line_number}."
            )

        turns.append(TranscriptTurn(speaker=speaker, text=turn_text))

    if not turns:
        raise AudioInputError(f"Transcription sidecar produced no transcript turns: {source_path}.")

    return tuple(turns)


def _load_vosk_backend() -> VoskBackend:
    try:
        backend = importlib.import_module("vosk")
    except ModuleNotFoundError as exc:
        raise AudioInputError(
            "Vosk ASR backend is not installed. Install the 'vosk' package to use "
            "the real transcription provider."
        ) from exc
    return backend  # type: ignore[return-value]


def _decode_audio_with_ffmpeg(path: Path, sample_rate: int) -> bytes:
    command = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-i",
        str(path),
        "-ar",
        str(sample_rate),
        "-ac",
        "1",
        "-f",
        "s16le",
        "-",
    ]
    try:
        completed = subprocess.run(
            command,
            check=True,
            capture_output=True,
        )
    except FileNotFoundError as exc:
        raise AudioInputError(
            "ffmpeg is required for the Vosk transcription provider but was not found "
            "in PATH."
        ) from exc
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.decode("utf-8", errors="replace").strip()
        details = stderr or "ffmpeg could not decode the audio input."
        raise AudioInputError(f"ffmpeg failed to decode audio file {path}: {details}") from exc

    if not completed.stdout:
        raise AudioInputError(f"ffmpeg produced empty decoded audio for file: {path}.")
    return completed.stdout


def _configure_vosk_recognizer(recognizer: Any) -> None:
    for method_name, value in (("SetWords", True), ("SetPartialWords", False)):
        method = getattr(recognizer, method_name, None)
        if callable(method):
            try:
                method(value)
            except Exception:
                continue


def _run_vosk_recognition(
    recognizer: Any,
    audio_bytes: bytes,
    *,
    chunk_size: int,
) -> tuple[_VoskSegment, ...]:
    parts: list[_VoskSegment] = []

    for start in range(0, len(audio_bytes), chunk_size):
        chunk = audio_bytes[start:start + chunk_size]
        if recognizer.AcceptWaveform(chunk):
            partial_segment = _extract_vosk_segment(recognizer.Result())
            if partial_segment.text:
                parts.append(partial_segment)

    final_segment = _extract_vosk_segment(recognizer.FinalResult())
    if final_segment.text:
        parts.append(final_segment)

    return tuple(parts)


def _extract_vosk_segment(raw_payload: str) -> _VoskSegment:
    payload = _load_vosk_payload(raw_payload)
    text = payload.get("text", "")
    if not isinstance(text, str):
        raise AudioInputError("Vosk ASR payload field 'text' must be a string.")
    words = _extract_vosk_words(payload.get("result"))
    normalized_text = _normalize_vosk_text(text)
    if not normalized_text and words:
        normalized_text = " ".join(word.text for word in words)
    return _VoskSegment(text=normalized_text, words=words)


def _load_vosk_payload(raw_payload: str) -> dict[str, Any]:
    try:
        payload = json.loads(raw_payload)
    except json.JSONDecodeError as exc:
        raise AudioInputError(f"Vosk ASR returned invalid JSON: {raw_payload}") from exc
    if not isinstance(payload, dict):
        raise AudioInputError("Vosk ASR returned an unexpected payload type.")
    return payload


def _extract_vosk_words(raw_words: Any) -> tuple[_VoskWord, ...]:
    if raw_words is None:
        return ()
    if not isinstance(raw_words, list):
        raise AudioInputError("Vosk ASR payload field 'result' must be a list when present.")

    words: list[_VoskWord] = []
    for item in raw_words:
        if not isinstance(item, dict):
            raise AudioInputError("Vosk ASR word entries must be JSON objects.")
        raw_word = item.get("word", "")
        if not isinstance(raw_word, str):
            raise AudioInputError("Vosk ASR word field 'word' must be a string.")
        word = _normalize_vosk_text(raw_word)
        if not word:
            continue
        start_seconds = _coerce_optional_non_negative_number(item.get("start"), "start")
        end_seconds = _coerce_optional_non_negative_number(item.get("end"), "end")
        confidence = _coerce_optional_probability(item.get("conf"), "conf")
        words.append(
            _VoskWord(
                text=word,
                start_seconds=start_seconds,
                end_seconds=end_seconds,
                confidence=confidence,
            )
        )
    return tuple(words)


def _coerce_optional_non_negative_number(value: Any, field_name: str) -> float | None:
    if value is None:
        return None
    if not isinstance(value, (int, float)):
        raise AudioInputError(f"Vosk ASR word field '{field_name}' must be numeric.")
    numeric = float(value)
    if numeric < 0:
        raise AudioInputError(f"Vosk ASR word field '{field_name}' must be non-negative.")
    return numeric


def _coerce_optional_probability(value: Any, field_name: str) -> float | None:
    numeric = _coerce_optional_non_negative_number(value, field_name)
    if numeric is None:
        return None
    if numeric > 1:
        raise AudioInputError(f"Vosk ASR word field '{field_name}' must be between 0 and 1.")
    return numeric


def _normalize_vosk_text(text: str) -> str:
    normalized = _WHITESPACE_RE.sub(" ", text.replace("\n", " ").strip())
    if not normalized:
        return ""
    cleaned_words = [
        word
        for word in normalized.split(" ")
        if word and word.lower() not in _VOSK_GARBAGE_TOKENS
    ]
    return " ".join(cleaned_words).strip()


def _build_vosk_turns(
    segments: tuple[_VoskSegment, ...],
    *,
    segment_pause_seconds: float,
    segment_max_words: int,
    min_turn_words: int,
) -> tuple[TranscriptTurn, ...]:
    cleaned_segments = [segment for segment in segments if segment.text]
    if not cleaned_segments:
        return ()

    turns: list[TranscriptTurn] = []
    current_segments: list[_VoskSegment] = []

    for segment in cleaned_segments:
        if not current_segments:
            current_segments.append(segment)
            continue

        current_text = _merge_segment_texts(current_segments)
        current_word_count = len(current_text.split())
        next_word_count = len(segment.text.split())
        previous_end = current_segments[-1].end_seconds
        current_gap = (
            None
            if previous_end is None or segment.start_seconds is None
            else segment.start_seconds - previous_end
        )
        should_break = (
            (current_gap is not None and current_gap >= segment_pause_seconds)
            or (current_word_count + next_word_count > segment_max_words)
        )

        if should_break and current_word_count >= min_turn_words:
            turns.append(_segments_to_turn(tuple(current_segments)))
            current_segments = [segment]
            continue

        current_segments.append(segment)

    if current_segments:
        turns.append(_segments_to_turn(tuple(current_segments)))

    return tuple(turn for turn in turns if turn.text)


def _segments_to_turn(segments: tuple[_VoskSegment, ...]) -> TranscriptTurn:
    text = _merge_segment_texts(list(segments))
    confidences = [
        segment.confidence for segment in segments if segment.confidence is not None
    ]
    start_seconds = next(
        (segment.start_seconds for segment in segments if segment.start_seconds is not None),
        None,
    )
    end_seconds = next(
        (segment.end_seconds for segment in reversed(segments) if segment.end_seconds is not None),
        None,
    )
    confidence = None
    if confidences:
        confidence = round(sum(confidences) / len(confidences), 3)
    return TranscriptTurn(
        speaker=SpeakerRole.UNKNOWN,
        text=text,
        start_seconds=start_seconds,
        end_seconds=end_seconds,
        confidence=confidence,
    )


def _merge_segment_texts(segments: list[_VoskSegment]) -> str:
    merged = ""
    for segment in segments:
        merged = _append_text_without_overlap(merged, segment.text)
    return merged.strip()


def _append_text_without_overlap(existing: str, new_text: str) -> str:
    if not existing:
        return new_text.strip()
    if not new_text:
        return existing.strip()

    existing_words = existing.split()
    new_words = new_text.split()
    max_overlap = min(8, len(existing_words), len(new_words))
    overlap = 0
    for size in range(max_overlap, 0, -1):
        if [word.lower() for word in existing_words[-size:]] == [
            word.lower() for word in new_words[:size]
        ]:
            overlap = size
            break

    appended_words = existing_words + new_words[overlap:]
    return " ".join(appended_words)


__all__ = [
    "DEFAULT_SIDECAR_SUFFIX",
    "DEFAULT_TRANSCRIPTION_PROVIDER",
    "SidecarTranscriptTranscriber",
    "SUPPORTED_TRANSCRIPTION_PROVIDERS",
    "TranscriptionProvider",
    "TranscriptionResult",
    "VOSK_MODEL_PATH_ENV_VAR",
    "VOSK_TRANSCRIPTION_PROVIDER",
    "VoskTranscriptTranscriber",
    "create_transcription_provider",
    "transcribe_metadata",
    "transcribe_path",
]
