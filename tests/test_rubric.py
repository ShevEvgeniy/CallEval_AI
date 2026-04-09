import pytest

from calleval_ai.domain import EvaluationCriterion
from calleval_ai.rubric import (
    DEFAULT_EVALUATION_RUBRIC,
    CriterionGuidance,
    EvaluationRubric,
    RubricCriterion,
    get_criterion_by_id,
    get_default_rubric,
)


def test_default_rubric_is_not_empty() -> None:
    rubric = get_default_rubric()

    assert rubric.criteria
    assert rubric.rubric_id == "default-call-quality-v1"


def test_default_rubric_criterion_ids_are_unique() -> None:
    rubric = get_default_rubric()
    criterion_ids = [item.criterion_id for item in rubric.criteria]

    assert len(criterion_ids) == len(set(criterion_ids))


def test_default_rubric_max_scores_are_positive() -> None:
    rubric = get_default_rubric()

    assert all(item.max_score > 0 for item in rubric.criteria)


def test_critical_criteria_are_exposed() -> None:
    critical_ids = {
        item.criterion_id for item in DEFAULT_EVALUATION_RUBRIC.critical_criteria
    }

    assert "greeting_identification" in critical_ids
    assert "script_checklist_compliance" in critical_ids
    assert "explanation_clarity" not in critical_ids


def test_get_criterion_by_id_returns_expected_entry() -> None:
    criterion = get_criterion_by_id("need_discovery")

    assert criterion is not None
    assert criterion.title == "Need Discovery"
    assert criterion.max_score == 15
    assert criterion.guidance.full_score


def test_missing_criterion_lookup_returns_none() -> None:
    assert get_criterion_by_id("missing") is None


def test_total_possible_score_is_derived_consistently() -> None:
    rubric = get_default_rubric()

    assert rubric.total_max_score == sum(item.max_score for item in rubric.criteria)
    assert rubric.total_max_score == 100


def test_rubric_rejects_duplicate_criterion_ids() -> None:
    duplicate = RubricCriterion(
        criterion=EvaluationCriterion(
            criterion_id="duplicate_id",
            title="Criterion A",
            description="First criterion.",
            max_score=5,
        ),
        guidance=CriterionGuidance(
            criterion_id="duplicate_id",
            full_score=("Present.",),
            partial_score=("Partial.",),
            zero_score=("Absent.",),
        ),
    )

    with pytest.raises(ValueError, match="duplicate criterion ids"):
        EvaluationRubric(
            rubric_id="duplicate-rubric",
            title="Duplicate Rubric",
            criteria=(duplicate, duplicate),
        )


def test_guidance_must_match_criterion_id() -> None:
    with pytest.raises(ValueError, match="must match"):
        RubricCriterion(
            criterion=EvaluationCriterion(
                criterion_id="greeting_identification",
                title="Greeting",
                description="Greeting criterion.",
                max_score=5,
            ),
            guidance=CriterionGuidance(
                criterion_id="other_id",
                full_score=("Present.",),
                partial_score=("Partial.",),
                zero_score=("Absent.",),
            ),
        )
