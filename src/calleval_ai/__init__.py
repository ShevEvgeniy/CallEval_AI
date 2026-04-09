"""CallEval AI package."""

from .domain import (
    CallEvaluationResult,
    CriterionResult,
    CriterionStatus,
    EvaluationCriterion,
    Evidence,
    OverallStatus,
    PiiEntity,
    PiiEntityType,
    ReportSummary,
    SpeakerRole,
    Transcript,
    TranscriptTurn,
)
from .evaluator import evaluate_transcript, evaluate_with_rubric
from .rubric import (
    CriterionGuidance,
    DEFAULT_EVALUATION_RUBRIC,
    EvaluationRubric,
    RubricCriterion,
    get_criterion_by_id,
    get_default_rubric,
)
from .reporting import (
    build_report_summary,
    derive_overall_status,
    evaluate_and_render_report,
    render_manager_report,
)

__all__ = [
    "CallEvaluationResult",
    "CriterionResult",
    "CriterionStatus",
    "CriterionGuidance",
    "DEFAULT_EVALUATION_RUBRIC",
    "EvaluationCriterion",
    "EvaluationRubric",
    "Evidence",
    "OverallStatus",
    "PiiEntity",
    "PiiEntityType",
    "ReportSummary",
    "RubricCriterion",
    "SpeakerRole",
    "Transcript",
    "TranscriptTurn",
    "build_report_summary",
    "derive_overall_status",
    "evaluate_transcript",
    "evaluate_with_rubric",
    "evaluate_and_render_report",
    "get_criterion_by_id",
    "get_default_rubric",
    "render_manager_report",
]

__version__ = "0.1.0"
