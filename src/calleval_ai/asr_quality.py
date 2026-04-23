"""Deterministic helpers for measuring ASR transcript quality."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_NON_WORD_RE = re.compile(r"[^\w\s]", flags=re.UNICODE)
_UNDERSCORE_RE = re.compile(r"_+")
_WHITESPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True, slots=True)
class AsrQualitySampleMetadata:
    """Metadata contract for an approved local ASR quality sample."""

    sample_id: str
    audio_path: str
    expected_transcript_path: str
    language: str
    provider: str
    model_path: str | None
    consent_safety_note: str
    quality_notes: str
    sample_file_committed: bool

    @classmethod
    def from_mapping(cls, payload: dict[str, Any]) -> "AsrQualitySampleMetadata":
        required_string_fields = (
            "sample_id",
            "audio_path",
            "expected_transcript_path",
            "language",
            "provider",
            "consent_safety_note",
            "quality_notes",
        )
        values: dict[str, Any] = {}
        for field_name in required_string_fields:
            value = payload.get(field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"ASR sample metadata field '{field_name}' must be a non-empty string.")
            values[field_name] = value.strip()

        model_path = payload.get("model_path")
        if model_path is not None:
            if not isinstance(model_path, str) or not model_path.strip():
                raise ValueError("ASR sample metadata field 'model_path' must be null or a non-empty string.")
            model_path = model_path.strip()

        sample_file_committed = payload.get("sample_file_committed")
        if not isinstance(sample_file_committed, bool):
            raise ValueError("ASR sample metadata field 'sample_file_committed' must be a boolean.")

        return cls(
            model_path=model_path,
            sample_file_committed=sample_file_committed,
            **values,
        )


@dataclass(frozen=True, slots=True)
class AsrQualityMetrics:
    """Computed quality metrics for one expected/recognized transcript pair."""

    normalized_expected: str
    normalized_recognized: str
    character_error_rate: float
    word_error_rate: float
    exact_match: bool
    expected_in_recognized: bool
    recognized_in_expected: bool


def load_sample_metadata(path: str | Path) -> tuple[AsrQualitySampleMetadata, ...]:
    """Load sample metadata from a UTF-8 JSON manifest."""

    manifest_path = Path(path)
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("ASR sample manifest must be a JSON object.")
    samples = payload.get("samples")
    if not isinstance(samples, list):
        raise ValueError("ASR sample manifest must contain a 'samples' list.")
    coerced_samples = tuple(_coerce_sample(item) for item in samples)
    _ensure_unique_sample_ids(coerced_samples)
    return coerced_samples


def compare_transcripts(expected: str, recognized: str) -> AsrQualityMetrics:
    """Compare expected and recognized transcript text after stable normalization."""

    normalized_expected = normalize_transcript_text(expected)
    normalized_recognized = normalize_transcript_text(recognized)
    return AsrQualityMetrics(
        normalized_expected=normalized_expected,
        normalized_recognized=normalized_recognized,
        character_error_rate=character_error_rate(expected, recognized),
        word_error_rate=word_error_rate(expected, recognized),
        exact_match=normalized_expected == normalized_recognized,
        expected_in_recognized=(
            bool(normalized_expected)
            and normalized_expected in normalized_recognized
        ),
        recognized_in_expected=(
            bool(normalized_recognized)
            and normalized_recognized in normalized_expected
        ),
    )


def character_error_rate(expected: str, recognized: str) -> float:
    """Return Levenshtein distance over normalized characters divided by expected length."""

    normalized_expected = normalize_transcript_text(expected)
    normalized_recognized = normalize_transcript_text(recognized)
    if not normalized_expected:
        return 0.0 if not normalized_recognized else 1.0

    distance = _levenshtein_distance(
        tuple(normalized_expected),
        tuple(normalized_recognized),
    )
    return distance / len(normalized_expected)


def word_error_rate(expected: str, recognized: str) -> float:
    """Return Levenshtein distance over normalized word tokens divided by expected word count."""

    expected_words = normalize_transcript_text(expected).split()
    recognized_words = normalize_transcript_text(recognized).split()
    if not expected_words:
        return 0.0 if not recognized_words else 1.0

    distance = _levenshtein_distance(tuple(expected_words), tuple(recognized_words))
    return distance / len(expected_words)


def normalize_transcript_text(text: str) -> str:
    """Normalize transcript text for deterministic ASR quality comparison."""

    if not isinstance(text, str):
        raise TypeError("text must be a string.")

    normalized = text.casefold().replace("ё", "е")
    normalized = _NON_WORD_RE.sub(" ", normalized)
    normalized = _UNDERSCORE_RE.sub(" ", normalized)
    normalized = _WHITESPACE_RE.sub(" ", normalized).strip()
    return normalized


def _coerce_sample(item: Any) -> AsrQualitySampleMetadata:
    if not isinstance(item, dict):
        raise ValueError("Each ASR sample manifest entry must be a JSON object.")
    return AsrQualitySampleMetadata.from_mapping(item)


def _ensure_unique_sample_ids(samples: tuple[AsrQualitySampleMetadata, ...]) -> None:
    seen_sample_ids: set[str] = set()
    for sample in samples:
        if sample.sample_id in seen_sample_ids:
            raise ValueError(f"ASR sample manifest contains duplicate sample_id: {sample.sample_id}.")
        seen_sample_ids.add(sample.sample_id)


def _levenshtein_distance(left: tuple[str, ...], right: tuple[str, ...]) -> int:
    if left == right:
        return 0
    if not left:
        return len(right)
    if not right:
        return len(left)

    previous = list(range(len(right) + 1))
    for left_index, left_item in enumerate(left, start=1):
        current = [left_index]
        for right_index, right_item in enumerate(right, start=1):
            substitution_cost = 0 if left_item == right_item else 1
            current.append(
                min(
                    previous[right_index] + 1,
                    current[right_index - 1] + 1,
                    previous[right_index - 1] + substitution_cost,
                )
            )
        previous = current
    return previous[-1]


__all__ = [
    "AsrQualityMetrics",
    "AsrQualitySampleMetadata",
    "character_error_rate",
    "compare_transcripts",
    "load_sample_metadata",
    "normalize_transcript_text",
    "word_error_rate",
]
