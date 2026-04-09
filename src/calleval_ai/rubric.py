"""Evaluation rubric catalog for the text-first CallEval AI MVP."""

from __future__ import annotations

from dataclasses import dataclass

from .domain import EvaluationCriterion


def _normalize_text(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a string.")
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must not be empty.")
    return normalized


def _normalize_text_collection(
    values: tuple[str, ...] | list[str], field_name: str, item_field_name: str
) -> tuple[str, ...]:
    if isinstance(values, str):
        raise TypeError(f"{field_name} must be an iterable of strings, not a single string.")
    return tuple(_normalize_text(item, item_field_name) for item in values)


@dataclass(frozen=True, slots=True)
class CriterionGuidance:
    """Deterministic scoring guidance for one evaluation criterion."""

    criterion_id: str
    full_score: tuple[str, ...]
    partial_score: tuple[str, ...]
    zero_score: tuple[str, ...]
    not_applicable_when: tuple[str, ...] = ()
    evaluator_notes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "criterion_id", _normalize_text(self.criterion_id, "criterion_id")
        )
        object.__setattr__(
            self,
            "full_score",
            _normalize_text_collection(self.full_score, "full_score", "full_score item"),
        )
        object.__setattr__(
            self,
            "partial_score",
            _normalize_text_collection(
                self.partial_score, "partial_score", "partial_score item"
            ),
        )
        object.__setattr__(
            self,
            "zero_score",
            _normalize_text_collection(self.zero_score, "zero_score", "zero_score item"),
        )
        object.__setattr__(
            self,
            "not_applicable_when",
            _normalize_text_collection(
                self.not_applicable_when,
                "not_applicable_when",
                "not_applicable_when item",
            ),
        )
        object.__setattr__(
            self,
            "evaluator_notes",
            _normalize_text_collection(
                self.evaluator_notes,
                "evaluator_notes",
                "evaluator_notes item",
            ),
        )
        if not self.full_score:
            raise ValueError("full_score must contain at least one guideline.")
        if not self.partial_score:
            raise ValueError("partial_score must contain at least one guideline.")
        if not self.zero_score:
            raise ValueError("zero_score must contain at least one guideline.")


@dataclass(frozen=True, slots=True)
class RubricCriterion:
    """Rubric entry that combines a domain criterion and guidance notes."""

    criterion: EvaluationCriterion
    guidance: CriterionGuidance

    def __post_init__(self) -> None:
        if not isinstance(self.criterion, EvaluationCriterion):
            raise TypeError("criterion must be an EvaluationCriterion instance.")
        if not isinstance(self.guidance, CriterionGuidance):
            raise TypeError("guidance must be a CriterionGuidance instance.")
        if self.criterion.criterion_id != self.guidance.criterion_id:
            raise ValueError("criterion_id must match between criterion and guidance.")

    @property
    def criterion_id(self) -> str:
        return self.criterion.criterion_id

    @property
    def title(self) -> str:
        return self.criterion.title

    @property
    def max_score(self) -> float:
        return self.criterion.max_score

    @property
    def critical(self) -> bool:
        return self.criterion.critical


@dataclass(frozen=True, slots=True)
class EvaluationRubric:
    """Reusable rubric catalog for later deterministic and LLM-backed evaluation."""

    rubric_id: str
    title: str
    criteria: tuple[RubricCriterion, ...]
    description: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "rubric_id", _normalize_text(self.rubric_id, "rubric_id"))
        object.__setattr__(self, "title", _normalize_text(self.title, "title"))
        if self.description is not None:
            object.__setattr__(self, "description", _normalize_text(self.description, "description"))
        if not self.criteria:
            raise ValueError("criteria must contain at least one rubric criterion.")
        criterion_ids = []
        for item in self.criteria:
            if not isinstance(item, RubricCriterion):
                raise TypeError("criteria must contain RubricCriterion instances.")
            criterion_ids.append(item.criterion_id)
        duplicates = {criterion_id for criterion_id in criterion_ids if criterion_ids.count(criterion_id) > 1}
        if duplicates:
            duplicate_list = ", ".join(sorted(duplicates))
            raise ValueError(f"criteria contains duplicate criterion ids: {duplicate_list}")

    @property
    def total_max_score(self) -> float:
        return round(sum(item.max_score for item in self.criteria), 2)

    @property
    def critical_criteria(self) -> tuple[RubricCriterion, ...]:
        return tuple(item for item in self.criteria if item.critical)

    def get_criterion_by_id(self, criterion_id: str) -> RubricCriterion | None:
        normalized_id = _normalize_text(criterion_id, "criterion_id")
        for item in self.criteria:
            if item.criterion_id == normalized_id:
                return item
        return None


DEFAULT_EVALUATION_RUBRIC = EvaluationRubric(
    rubric_id="default-call-quality-v1",
    title="Default Telephone Conversation Quality Rubric",
    description=(
        "Text-first MVP rubric for operator quality, sales process discipline, and "
        "basic compliance-safe phrasing."
    ),
    criteria=(
        RubricCriterion(
            criterion=EvaluationCriterion(
                criterion_id="greeting_identification",
                title="Greeting and Identification",
                description=(
                    "The operator opens the call professionally, identifies themselves or "
                    "the company, and frames the purpose of the call."
                ),
                max_score=10,
                critical=True,
            ),
            guidance=CriterionGuidance(
                criterion_id="greeting_identification",
                full_score=(
                    "The first operator turn includes a greeting and clear identification.",
                    "The operator establishes the conversation purpose without confusion.",
                ),
                partial_score=(
                    "A greeting is present, but identification or purpose framing is incomplete.",
                    "Identification happens later, after unnecessary back-and-forth.",
                ),
                zero_score=(
                    "The call starts abruptly with no greeting.",
                    "The operator never identifies themselves or the company when expected.",
                ),
                evaluator_notes=(
                    "Use operator turns near the start of the transcript as primary evidence.",
                ),
            ),
        ),
        RubricCriterion(
            criterion=EvaluationCriterion(
                criterion_id="need_discovery",
                title="Need Discovery",
                description=(
                    "The operator clarifies the customer request, context, or problem before "
                    "moving into recommendations."
                ),
                max_score=15,
                critical=True,
            ),
            guidance=CriterionGuidance(
                criterion_id="need_discovery",
                full_score=(
                    "The operator asks clarifying questions and confirms the core need.",
                    "The recommendation or response is grounded in the client's stated context.",
                ),
                partial_score=(
                    "The operator asks only one shallow question or assumes part of the need.",
                    "The need is partially understood, but key details remain unconfirmed.",
                ),
                zero_score=(
                    "The operator jumps to an offer or answer without clarifying the request.",
                    "The operator misunderstands the need and never corrects it.",
                ),
                evaluator_notes=(
                    "Reward explicit restatement of the client's problem or goal.",
                ),
            ),
        ),
        RubricCriterion(
            criterion=EvaluationCriterion(
                criterion_id="explanation_clarity",
                title="Clarity of Explanation",
                description=(
                    "The operator explains products, policies, or next actions in clear and "
                    "understandable language."
                ),
                max_score=15,
                critical=False,
            ),
            guidance=CriterionGuidance(
                criterion_id="explanation_clarity",
                full_score=(
                    "Explanations are concise, logically ordered, and easy to follow.",
                    "The operator answers the client's question directly without avoidable jargon.",
                ),
                partial_score=(
                    "The explanation is mostly correct but verbose, vague, or incomplete.",
                    "The client needs follow-up clarification because the first explanation was unclear.",
                ),
                zero_score=(
                    "The explanation is confusing, contradictory, or materially incomplete.",
                    "The operator gives information that does not address the client's request.",
                ),
                evaluator_notes=(
                    "Use client confusion markers as negative evidence when they clearly respond to unclear wording.",
                ),
            ),
        ),
        RubricCriterion(
            criterion=EvaluationCriterion(
                criterion_id="politeness_tone",
                title="Politeness and Tone",
                description=(
                    "The operator maintains a respectful, calm, and professional tone "
                    "throughout the call."
                ),
                max_score=10,
                critical=True,
            ),
            guidance=CriterionGuidance(
                criterion_id="politeness_tone",
                full_score=(
                    "The operator uses polite forms and stays composed throughout the call.",
                    "The wording supports trust and does not sound dismissive or irritated.",
                ),
                partial_score=(
                    "The overall tone is acceptable, but one phrase sounds abrupt or mechanical.",
                    "Polite phrases are present, but empathy or professionalism is inconsistent.",
                ),
                zero_score=(
                    "The operator uses rude, dismissive, or confrontational wording.",
                    "The operator argues with the client or shows visible irritation in the transcript.",
                ),
                evaluator_notes=(
                    "Do not infer tone from punctuation alone; use wording and conversational context.",
                ),
            ),
        ),
        RubricCriterion(
            criterion=EvaluationCriterion(
                criterion_id="objection_handling",
                title="Objection Handling",
                description=(
                    "The operator acknowledges objections, resolves concerns, or redirects the "
                    "conversation constructively."
                ),
                max_score=10,
                critical=False,
            ),
            guidance=CriterionGuidance(
                criterion_id="objection_handling",
                full_score=(
                    "The operator acknowledges the concern and addresses it with relevant information.",
                    "The operator keeps control of the conversation without pressuring the client.",
                ),
                partial_score=(
                    "The operator responds to the objection, but only partially resolves it.",
                    "The operator uses a generic answer that misses part of the client's concern.",
                ),
                zero_score=(
                    "A clear objection is ignored or dismissed.",
                    "The operator escalates tension or repeats the same answer without addressing the concern.",
                ),
                not_applicable_when=(
                    "The client raises no meaningful objection or hesitation in the transcript.",
                ),
                evaluator_notes=(
                    "Mark as not applicable only when the conversation genuinely contains no objection scenario.",
                ),
            ),
        ),
        RubricCriterion(
            criterion=EvaluationCriterion(
                criterion_id="next_steps_closing",
                title="Next Steps and Closing",
                description=(
                    "The operator summarizes the outcome, states the next step, and closes the "
                    "conversation in a professional way."
                ),
                max_score=10,
                critical=True,
            ),
            guidance=CriterionGuidance(
                criterion_id="next_steps_closing",
                full_score=(
                    "The operator confirms what happens next and gives a clear closing phrase.",
                    "The client leaves the call with no obvious ambiguity about the outcome.",
                ),
                partial_score=(
                    "A closing exists, but next steps are vague or incomplete.",
                    "The operator states next actions but ends the call abruptly.",
                ),
                zero_score=(
                    "The call ends without a clear outcome or closing phrase.",
                    "The operator leaves responsibility, timing, or follow-up unclear.",
                ),
                evaluator_notes=(
                    "Prefer evidence from the final third of the conversation.",
                ),
            ),
        ),
        RubricCriterion(
            criterion=EvaluationCriterion(
                criterion_id="script_checklist_compliance",
                title="Script and Checklist Compliance",
                description=(
                    "The operator follows required business steps, mandatory wording, and key "
                    "process checkpoints for the call type."
                ),
                max_score=20,
                critical=True,
            ),
            guidance=CriterionGuidance(
                criterion_id="script_checklist_compliance",
                full_score=(
                    "All mandatory call steps visible in the rubric are covered.",
                    "Required wording or checkpoints appear without material omissions.",
                ),
                partial_score=(
                    "Most required steps are covered, but one important checkpoint is missing.",
                    "The operator follows the script loosely but skips secondary checklist items.",
                ),
                zero_score=(
                    "Multiple required steps are absent.",
                    "The operator skips a mandatory checkpoint that makes the process non-compliant.",
                ),
                evaluator_notes=(
                    "This criterion should later align with call-type-specific checklists.",
                    "For the MVP, score against the default checklist only.",
                ),
            ),
        ),
        RubricCriterion(
            criterion=EvaluationCriterion(
                criterion_id="pii_compliance_safe_phrasing",
                title="PII and Compliance-Safe Phrasing",
                description=(
                    "The operator uses cautious wording around personal data and avoids risky "
                    "or unnecessary repetition of sensitive details."
                ),
                max_score=10,
                critical=True,
            ),
            guidance=CriterionGuidance(
                criterion_id="pii_compliance_safe_phrasing",
                full_score=(
                    "Sensitive details are requested or confirmed only when relevant to the task.",
                    "Phone numbers, names, addresses, or identifiers are handled with stable, minimal phrasing.",
                ),
                partial_score=(
                    "Sensitive data handling is mostly acceptable, but wording is more verbose than necessary.",
                    "The operator repeats personal details more than needed without obvious risk escalation.",
                ),
                zero_score=(
                    "The operator requests unnecessary personal data.",
                    "The operator repeats or exposes sensitive details in a risky or non-standard way.",
                ),
                not_applicable_when=(
                    "The call requires no collection, confirmation, or discussion of personal data.",
                ),
                evaluator_notes=(
                    "This is transcript-level phrasing guidance, not the anonymization engine itself.",
                    "Flag potential 152-FZ or internal compliance risk when unnecessary PII repetition appears.",
                ),
            ),
        ),
    ),
)


def get_default_rubric() -> EvaluationRubric:
    """Return the default MVP rubric catalog."""

    return DEFAULT_EVALUATION_RUBRIC


def get_criterion_by_id(criterion_id: str) -> RubricCriterion | None:
    """Look up a rubric criterion in the default catalog by its stable id."""

    return DEFAULT_EVALUATION_RUBRIC.get_criterion_by_id(criterion_id)


__all__ = [
    "CriterionGuidance",
    "DEFAULT_EVALUATION_RUBRIC",
    "EvaluationRubric",
    "RubricCriterion",
    "get_criterion_by_id",
    "get_default_rubric",
]
