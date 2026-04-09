import pytest

from calleval_ai.domain import (
    CallEvaluationResult,
    CriterionResult,
    CriterionStatus,
    Evidence,
    PiiEntity,
    PiiEntityType,
    OverallStatus,
    ReportSummary,
    SpeakerRole,
    Transcript,
    TranscriptTurn,
)


def test_transcript_rejects_empty_turns() -> None:
    with pytest.raises(ValueError, match="at least one turn"):
        Transcript(call_id="call-1", language="ru", turns=())


def test_transcript_turn_rejects_empty_text() -> None:
    with pytest.raises(ValueError, match="text must not be empty"):
        TranscriptTurn(speaker=SpeakerRole.OPERATOR, text="   ")


def test_enum_fields_coerce_valid_strings_consistently() -> None:
    turn = TranscriptTurn(speaker="operator", text="Hello")
    pii = PiiEntity(entity_type="phone", placeholder="[PHONE]")
    criterion_result = CriterionResult(
        criterion_id="greeting",
        score=5,
        max_score=5,
        status="passed",
    )
    summary = ReportSummary(
        call_id="call-1",
        overall_status="satisfactory",
        short_summary="Stable call handling.",
    )

    assert turn.speaker is SpeakerRole.OPERATOR
    assert pii.entity_type is PiiEntityType.PHONE
    assert criterion_result.status is CriterionStatus.PASSED
    assert summary.overall_status is OverallStatus.SATISFACTORY


def test_enum_field_rejects_invalid_plain_string() -> None:
    with pytest.raises(ValueError, match="speaker must be one of"):
        TranscriptTurn(speaker="manager", text="Hello")


def test_score_cannot_exceed_max_score() -> None:
    with pytest.raises(ValueError, match="must not exceed max_score"):
        CriterionResult(
            criterion_id="greeting",
            score=6,
            max_score=5,
            status=CriterionStatus.PASSED,
        )


def test_call_evaluation_percentage_is_calculated() -> None:
    result = CallEvaluationResult(
        call_id="call-42",
        criterion_results=(
            CriterionResult(
                criterion_id="greeting",
                score=4,
                max_score=5,
                status=CriterionStatus.PASSED,
            ),
            CriterionResult(
                criterion_id="closing",
                score=3,
                max_score=5,
                status=CriterionStatus.PARTIAL,
            ),
        ),
    )

    assert result.total_score == 7
    assert result.max_score == 10
    assert result.percentage == 70.0


def test_evidence_keeps_quote_and_turn_index() -> None:
    evidence = Evidence(
        turn_index=2,
        quote="Thank you for calling.",
        speaker=SpeakerRole.OPERATOR,
    )

    assert evidence.turn_index == 2
    assert evidence.quote == "Thank you for calling."


@pytest.mark.parametrize(
    ("factory", "field_name"),
    [
        (
            lambda: CriterionResult(
                criterion_id="greeting",
                score=5,
                max_score=5,
                status=CriterionStatus.PASSED,
                missing_elements="script greeting",
            ),
            "missing_elements",
        ),
        (
            lambda: CallEvaluationResult(
                call_id="call-1",
                criterion_results=(
                    CriterionResult(
                        criterion_id="greeting",
                        score=5,
                        max_score=5,
                        status=CriterionStatus.PASSED,
                    ),
                ),
                risk_flags="missing pii audit",
            ),
            "risk_flags",
        ),
        (
            lambda: CallEvaluationResult(
                call_id="call-1",
                criterion_results=(
                    CriterionResult(
                        criterion_id="greeting",
                        score=5,
                        max_score=5,
                        status=CriterionStatus.PASSED,
                    ),
                ),
                recommendations="mask phone numbers",
            ),
            "recommendations",
        ),
        (
            lambda: ReportSummary(
                call_id="call-1",
                overall_status=OverallStatus.SATISFACTORY,
                short_summary="Stable call handling.",
                strengths="Clear explanation",
            ),
            "strengths",
        ),
        (
            lambda: ReportSummary(
                call_id="call-1",
                overall_status=OverallStatus.SATISFACTORY,
                short_summary="Stable call handling.",
                weaknesses="No closing phrase",
            ),
            "weaknesses",
        ),
        (
            lambda: ReportSummary(
                call_id="call-1",
                overall_status=OverallStatus.SATISFACTORY,
                short_summary="Stable call handling.",
                next_actions="Use standard closing",
            ),
            "next_actions",
        ),
    ],
)
def test_string_collection_fields_reject_plain_string(factory, field_name: str) -> None:
    with pytest.raises(TypeError, match=field_name):
        factory()


def test_minimal_valid_evaluation_result_can_be_created() -> None:
    result = CallEvaluationResult(
        call_id="call-100",
        criterion_results=(
            CriterionResult(
                criterion_id="need-discovery",
                score=5,
                max_score=5,
                status=CriterionStatus.PASSED,
                evidence=(
                    Evidence(
                        turn_index=0,
                        quote="Please describe the issue in detail.",
                        speaker=SpeakerRole.OPERATOR,
                    ),
                ),
                comment="Need captured clearly.",
                confidence=0.93,
            ),
        ),
        risk_flags=("missing pii audit",),
        recommendations=("mask phone numbers before external review",),
    )

    summary = ReportSummary(
        call_id=result.call_id,
        overall_status=OverallStatus.SATISFACTORY,
        short_summary="The operator identified the request and asked a clarifying question.",
        strengths=("Clear need discovery.",),
        weaknesses=("PII masking was not yet confirmed.",),
        next_actions=("Add anonymization before any external analysis.",),
    )

    assert result.percentage == 100.0
    assert summary.call_id == "call-100"
    assert summary.overall_status is OverallStatus.SATISFACTORY
