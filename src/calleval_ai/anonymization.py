"""Deterministic anonymization helpers for the Russian text-first MVP."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .domain import PiiEntity, PiiEntityType, Transcript, TranscriptTurn

_PHONE_PLACEHOLDER = "[PHONE]"
_EMAIL_PLACEHOLDER = "[EMAIL]"
_ADDRESS_PLACEHOLDER = "[ADDRESS]"
_ORDER_NUMBER_PLACEHOLDER = "[ORDER_NUMBER]"
_NAME_PLACEHOLDER = "[NAME]"


@dataclass(frozen=True, slots=True)
class _Candidate:
    start: int
    end: int
    entity_type: PiiEntityType
    placeholder: str
    raw_value: str
    confidence: float


_EMAIL_RE = re.compile(
    r"(?P<value>\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}\b)"
)

_PHONE_RE = re.compile(
    r"(?P<value>(?:\+7|8)\s*(?:\(?\d{3}\)?[\s\-]*)\d{3}[\s\-]*\d{2}[\s\-]*\d{2})"
)

_ORDER_RE = re.compile(
    r"(?P<prefix>\b(?:номер(?:а)?\s+заказ(?:а|у|ом|е)?|номер(?:а)?\s+заявк(?:и|е|у|ой)|"
    r"заказ(?:а|у|ом|е)\s*(?:№|#)|заявк(?:а|и|е|у|ой)\s*(?:№|#)|id\s*[:#]?)\s*)"
    r"(?P<value>[A-Za-zА-Яа-я0-9][A-Za-zА-Яа-я0-9\-]{2,})",
    re.IGNORECASE,
)

_ADDRESS_RE = re.compile(
    r"(?P<prefix>\b(?:адрес(?:\s+доставки)?|доставка\s+по\s+адресу)\s*(?:[:\-]\s*)?)"
    r"(?P<value>"
    r"(?:г\.\s*[А-ЯЁ][а-яё\-]+,\s*)?"
    r"(?:ул\.|улица|проспект|пр-т|переулок|пер\.|шоссе|бульвар|бул\.|"
    r"набережная|наб\.|площадь|пл\.)"
    r"[^.!?\n,]*(?:,\s*(?:д\.|дом)\s*\d+[А-Яа-яA-Za-z0-9\-]*)?"
    r"(?:,\s*(?:кв\.|квартира|офис|оф\.)\s*[A-Za-zА-Яа-я0-9\-]+)?"
    r")",
    re.IGNORECASE,
)

_NAME_PATTERNS = (
    re.compile(
        r"(?P<prefix>\bменя\s+зовут\s+)(?P<value>[А-ЯЁ][а-яё]+(?:\s+[А-ЯЁ][а-яё]+)?)"
    ),
    re.compile(
        r"(?P<prefix>\bмо[её]\s+имя\s+)(?P<value>[А-ЯЁ][а-яё]+(?:\s+[А-ЯЁ][а-яё]+)?)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?P<prefix>\bобращайтесь\s+ко\s+мне\s+)(?P<value>[А-ЯЁ][а-яё]+)",
        re.IGNORECASE,
    ),
)


def anonymize_text(text: str) -> tuple[str, tuple[PiiEntity, ...]]:
    """Mask a conservative set of Russian PII entities in free text."""

    if not isinstance(text, str):
        raise TypeError("text must be a string.")

    candidates = _collect_candidates(text)
    entities = tuple(
        PiiEntity(
            entity_type=item.entity_type,
            placeholder=item.placeholder,
            raw_value=item.raw_value,
            start_offset=item.start,
            end_offset=item.end,
            confidence=item.confidence,
        )
        for item in candidates
    )
    anonymized = _apply_candidates(text, candidates)
    return anonymized, entities


def anonymize_transcript(transcript: Transcript) -> tuple[Transcript, tuple[PiiEntity, ...]]:
    """Mask PII inside transcript turns while preserving transcript structure."""

    if not isinstance(transcript, Transcript):
        raise TypeError("transcript must be a Transcript instance.")

    anonymized_turns: list[TranscriptTurn] = []
    entities: list[PiiEntity] = []

    for turn in transcript.turns:
        anonymized_text, turn_entities = anonymize_text(turn.text)
        anonymized_turns.append(
            TranscriptTurn(
                speaker=turn.speaker,
                text=anonymized_text,
                start_seconds=turn.start_seconds,
                end_seconds=turn.end_seconds,
                confidence=turn.confidence,
            )
        )
        entities.extend(turn_entities)

    anonymized_transcript = Transcript(
        call_id=transcript.call_id,
        language=transcript.language,
        turns=tuple(anonymized_turns),
        source=transcript.source,
    )
    return anonymized_transcript, tuple(entities)


def _collect_candidates(text: str) -> tuple[_Candidate, ...]:
    selected: list[_Candidate] = []

    for match in _EMAIL_RE.finditer(text):
        _add_candidate(
            selected,
            _candidate_from_value_match(
                match,
                PiiEntityType.EMAIL,
                _EMAIL_PLACEHOLDER,
                confidence=0.99,
            ),
        )

    for match in _PHONE_RE.finditer(text):
        _add_candidate(
            selected,
            _candidate_from_value_match(
                match,
                PiiEntityType.PHONE,
                _PHONE_PLACEHOLDER,
                confidence=0.99,
            ),
        )

    for match in _ORDER_RE.finditer(text):
        value = match.group("value")
        if not _looks_like_identifier(value):
            continue
        _add_candidate(
            selected,
            _candidate_from_group(
                match,
                "value",
                PiiEntityType.ORDER_NUMBER,
                _ORDER_NUMBER_PLACEHOLDER,
                confidence=0.92,
            ),
        )

    for match in _ADDRESS_RE.finditer(text):
        _add_candidate(
            selected,
            _candidate_from_group(
                match,
                "value",
                PiiEntityType.ADDRESS,
                _ADDRESS_PLACEHOLDER,
                confidence=0.9,
            ),
        )

    for pattern in _NAME_PATTERNS:
        for match in pattern.finditer(text):
            _add_candidate(
                selected,
                _candidate_from_group(
                    match,
                    "value",
                    PiiEntityType.NAME,
                    _NAME_PLACEHOLDER,
                    confidence=0.78,
                ),
            )

    selected.sort(key=lambda item: item.start)
    return tuple(selected)


def _candidate_from_value_match(
    match: re.Match[str],
    entity_type: PiiEntityType,
    placeholder: str,
    confidence: float,
) -> _Candidate:
    return _candidate_from_group(match, "value", entity_type, placeholder, confidence)


def _candidate_from_group(
    match: re.Match[str],
    group_name: str,
    entity_type: PiiEntityType,
    placeholder: str,
    confidence: float,
) -> _Candidate:
    return _Candidate(
        start=match.start(group_name),
        end=match.end(group_name),
        entity_type=entity_type,
        placeholder=placeholder,
        raw_value=match.group(group_name),
        confidence=confidence,
    )


def _add_candidate(selected: list[_Candidate], candidate: _Candidate) -> None:
    for existing in selected:
        if candidate.start < existing.end and existing.start < candidate.end:
            return
    selected.append(candidate)


def _apply_candidates(text: str, candidates: tuple[_Candidate, ...]) -> str:
    if not candidates:
        return text

    parts: list[str] = []
    cursor = 0
    for candidate in candidates:
        parts.append(text[cursor : candidate.start])
        parts.append(candidate.placeholder)
        cursor = candidate.end
    parts.append(text[cursor:])
    return "".join(parts)


def _looks_like_identifier(value: str) -> bool:
    has_digit = any(char.isdigit() for char in value)
    has_letter = any(char.isalpha() for char in value)
    has_separator = "-" in value
    return has_digit and (has_letter or has_separator)


__all__ = ["anonymize_text", "anonymize_transcript"]
