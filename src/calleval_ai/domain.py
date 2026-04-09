"""Core domain schema for the text-first CallEval AI pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable, TypeVar


class SpeakerRole(str, Enum):
    """Supported speaker roles in a transcript."""

    OPERATOR = "operator"
    CLIENT = "client"
    SYSTEM = "system"
    UNKNOWN = "unknown"


class PiiEntityType(str, Enum):
    """Supported anonymization entity types."""

    NAME = "name"
    PHONE = "phone"
    EMAIL = "email"
    ADDRESS = "address"
    ORDER_NUMBER = "order_number"
    BRAND_MODEL = "brand_model"
    LOCATION = "location"
    OTHER = "other"


class CriterionStatus(str, Enum):
    """Outcome status for a single evaluation criterion."""

    PASSED = "passed"
    PARTIAL = "partial"
    FAILED = "failed"
    NOT_APPLICABLE = "not_applicable"


class OverallStatus(str, Enum):
    """High-level summary status for manager-facing reports."""

    EXCELLENT = "excellent"
    SATISFACTORY = "satisfactory"
    NEEDS_ATTENTION = "needs_attention"
    CRITICAL = "critical"


EnumT = TypeVar("EnumT", bound=Enum)


def _normalize_text(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a string.")
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must not be empty.")
    return normalized


def _validate_probability(value: float | None, field_name: str) -> None:
    if value is None:
        return
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{field_name} must be between 0.0 and 1.0.")


def _validate_non_negative(value: float | int | None, field_name: str) -> None:
    if value is None:
        return
    if value < 0:
        raise ValueError(f"{field_name} must be non-negative.")


def _coerce_enum(value: EnumT | str, enum_type: type[EnumT], field_name: str) -> EnumT:
    if isinstance(value, enum_type):
        return value
    if isinstance(value, str):
        try:
            return enum_type(value)
        except ValueError as exc:
            raise ValueError(
                f"{field_name} must be one of: "
                + ", ".join(member.value for member in enum_type)
                + "."
            ) from exc
    raise TypeError(f"{field_name} must be a {enum_type.__name__} or valid string value.")


def _normalize_text_collection(
    values: Iterable[str], field_name: str, item_field_name: str
) -> tuple[str, ...]:
    if isinstance(values, str):
        raise TypeError(f"{field_name} must be an iterable of strings, not a single string.")
    return tuple(_normalize_text(item, item_field_name) for item in values)


@dataclass(frozen=True, slots=True)
class TranscriptTurn:
    speaker: SpeakerRole
    text: str
    start_seconds: float | None = None
    end_seconds: float | None = None
    confidence: float | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "speaker", _coerce_enum(self.speaker, SpeakerRole, "speaker")
        )
        object.__setattr__(self, "text", _normalize_text(self.text, "text"))
        _validate_non_negative(self.start_seconds, "start_seconds")
        _validate_non_negative(self.end_seconds, "end_seconds")
        _validate_probability(self.confidence, "confidence")
        if (
            self.start_seconds is not None
            and self.end_seconds is not None
            and self.end_seconds < self.start_seconds
        ):
            raise ValueError("end_seconds must be greater than or equal to start_seconds.")


@dataclass(frozen=True, slots=True)
class Transcript:
    call_id: str
    language: str
    turns: tuple[TranscriptTurn, ...]
    source: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "call_id", _normalize_text(self.call_id, "call_id"))
        object.__setattr__(self, "language", _normalize_text(self.language, "language"))
        if not self.turns:
            raise ValueError("turns must contain at least one turn.")
        for turn in self.turns:
            if not isinstance(turn, TranscriptTurn):
                raise TypeError("turns must contain TranscriptTurn instances.")
        if self.source is not None:
            object.__setattr__(self, "source", _normalize_text(self.source, "source"))


@dataclass(frozen=True, slots=True)
class PiiEntity:
    entity_type: PiiEntityType
    placeholder: str
    raw_value: str | None = None
    start_offset: int | None = None
    end_offset: int | None = None
    confidence: float | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "entity_type",
            _coerce_enum(self.entity_type, PiiEntityType, "entity_type"),
        )
        object.__setattr__(
            self, "placeholder", _normalize_text(self.placeholder, "placeholder")
        )
        if self.raw_value is not None:
            object.__setattr__(self, "raw_value", _normalize_text(self.raw_value, "raw_value"))
        _validate_non_negative(self.start_offset, "start_offset")
        _validate_non_negative(self.end_offset, "end_offset")
        _validate_probability(self.confidence, "confidence")
        if (
            self.start_offset is not None
            and self.end_offset is not None
            and self.end_offset < self.start_offset
        ):
            raise ValueError("end_offset must be greater than or equal to start_offset.")


@dataclass(frozen=True, slots=True)
class EvaluationCriterion:
    criterion_id: str
    title: str
    description: str
    max_score: float
    critical: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "criterion_id", _normalize_text(self.criterion_id, "criterion_id")
        )
        object.__setattr__(self, "title", _normalize_text(self.title, "title"))
        object.__setattr__(self, "description", _normalize_text(self.description, "description"))
        if self.max_score <= 0:
            raise ValueError("max_score must be greater than 0.")


@dataclass(frozen=True, slots=True)
class Evidence:
    turn_index: int
    quote: str
    speaker: SpeakerRole
    start_seconds: float | None = None
    end_seconds: float | None = None

    def __post_init__(self) -> None:
        if self.turn_index < 0:
            raise ValueError("turn_index must be non-negative.")
        object.__setattr__(self, "quote", _normalize_text(self.quote, "quote"))
        _validate_non_negative(self.start_seconds, "start_seconds")
        _validate_non_negative(self.end_seconds, "end_seconds")
        if (
            self.start_seconds is not None
            and self.end_seconds is not None
            and self.end_seconds < self.start_seconds
        ):
            raise ValueError("end_seconds must be greater than or equal to start_seconds.")


@dataclass(frozen=True, slots=True)
class CriterionResult:
    criterion_id: str
    score: float
    max_score: float
    status: CriterionStatus
    evidence: tuple[Evidence, ...] = ()
    missing_elements: tuple[str, ...] = ()
    comment: str | None = None
    confidence: float | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "criterion_id", _normalize_text(self.criterion_id, "criterion_id")
        )
        object.__setattr__(self, "status", _coerce_enum(self.status, CriterionStatus, "status"))
        if self.max_score <= 0:
            raise ValueError("max_score must be greater than 0.")
        if self.score < 0:
            raise ValueError("score must be non-negative.")
        if self.score > self.max_score:
            raise ValueError("score must not exceed max_score.")
        _validate_probability(self.confidence, "confidence")
        for item in self.evidence:
            if not isinstance(item, Evidence):
                raise TypeError("evidence must contain Evidence instances.")
        normalized_missing = _normalize_text_collection(
            self.missing_elements,
            "missing_elements",
            "missing_elements item",
        )
        object.__setattr__(self, "missing_elements", normalized_missing)
        if self.comment is not None:
            object.__setattr__(self, "comment", _normalize_text(self.comment, "comment"))

    @property
    def percentage(self) -> float:
        return round((self.score / self.max_score) * 100, 2)


@dataclass(frozen=True, slots=True)
class CallEvaluationResult:
    call_id: str
    criterion_results: tuple[CriterionResult, ...]
    risk_flags: tuple[str, ...] = ()
    recommendations: tuple[str, ...] = ()
    total_score: float = field(init=False)
    max_score: float = field(init=False)
    percentage: float = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "call_id", _normalize_text(self.call_id, "call_id"))
        if not self.criterion_results:
            raise ValueError("criterion_results must contain at least one result.")
        for item in self.criterion_results:
            if not isinstance(item, CriterionResult):
                raise TypeError("criterion_results must contain CriterionResult instances.")
        total_score = sum(item.score for item in self.criterion_results)
        max_score = sum(item.max_score for item in self.criterion_results)
        if max_score <= 0:
            raise ValueError("criterion_results must provide a positive max_score total.")
        object.__setattr__(self, "total_score", round(total_score, 2))
        object.__setattr__(self, "max_score", round(max_score, 2))
        object.__setattr__(self, "percentage", round((total_score / max_score) * 100, 2))
        object.__setattr__(
            self,
            "risk_flags",
            _normalize_text_collection(
                self.risk_flags,
                "risk_flags",
                "risk_flags item",
            ),
        )
        object.__setattr__(
            self,
            "recommendations",
            _normalize_text_collection(
                self.recommendations,
                "recommendations",
                "recommendations item",
            ),
        )


@dataclass(frozen=True, slots=True)
class ReportSummary:
    call_id: str
    overall_status: OverallStatus
    short_summary: str
    strengths: tuple[str, ...] = ()
    weaknesses: tuple[str, ...] = ()
    next_actions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "call_id", _normalize_text(self.call_id, "call_id"))
        object.__setattr__(
            self,
            "overall_status",
            _coerce_enum(self.overall_status, OverallStatus, "overall_status"),
        )
        object.__setattr__(
            self, "short_summary", _normalize_text(self.short_summary, "short_summary")
        )
        object.__setattr__(
            self,
            "strengths",
            _normalize_text_collection(self.strengths, "strengths", "strengths item"),
        )
        object.__setattr__(
            self,
            "weaknesses",
            _normalize_text_collection(self.weaknesses, "weaknesses", "weaknesses item"),
        )
        object.__setattr__(
            self,
            "next_actions",
            _normalize_text_collection(
                self.next_actions,
                "next_actions",
                "next_actions item",
            ),
        )
