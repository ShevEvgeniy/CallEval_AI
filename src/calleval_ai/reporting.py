"""Deterministic report generation for manager-facing call evaluation output."""

from __future__ import annotations

from .domain import (
    CallEvaluationResult,
    CriterionResult,
    CriterionStatus,
    OverallStatus,
    ReportSummary,
    Transcript,
)
from .evaluator import evaluate_transcript, evaluate_with_rubric
from .rubric import EvaluationRubric, RubricCriterion, get_default_rubric

OVERALL_STATUS_LABELS = {
    OverallStatus.EXCELLENT: "отлично",
    OverallStatus.SATISFACTORY: "удовлетворительно",
    OverallStatus.NEEDS_ATTENTION: "требует внимания",
    OverallStatus.CRITICAL: "критично",
}

CRITERION_STATUS_LABELS = {
    CriterionStatus.PASSED: "выполнено",
    CriterionStatus.FAILED: "не выполнено",
    CriterionStatus.PARTIAL: "частично выполнено",
    CriterionStatus.NOT_APPLICABLE: "не применимо",
}

CRITERION_TITLE_LABELS = {
    "greeting_identification": "Приветствие и представление",
    "need_discovery": "Выявление потребности",
    "explanation_clarity": "Понятность объяснения",
    "politeness_tone": "Вежливость и тон",
    "objection_handling": "Работа с возражением",
    "next_steps_closing": "Следующие шаги и завершение",
    "script_checklist_compliance": "Соблюдение скрипта и чек-листа",
    "pii_compliance_safe_phrasing": "Безопасная работа с персональными данными",
}


def derive_overall_status(
    evaluation: CallEvaluationResult,
    rubric: EvaluationRubric | None = None,
) -> OverallStatus:
    """Derive a conservative overall status from criterion outcomes and risks."""

    active_rubric = rubric or get_default_rubric()
    criterion_map = {
        item.criterion_id: item
        for item in active_rubric.criteria
    }
    failed_results = tuple(
        item for item in evaluation.criterion_results if item.status == CriterionStatus.FAILED
    )
    critical_failures = tuple(
        item
        for item in failed_results
        if _is_critical(item, criterion_map)
    )
    critical_partials = tuple(
        item
        for item in evaluation.criterion_results
        if item.status == CriterionStatus.PARTIAL and _is_critical(item, criterion_map)
    )

    if critical_failures or evaluation.percentage < 50 or len(evaluation.risk_flags) >= 3:
        return OverallStatus.CRITICAL
    if (
        critical_partials
        or len(failed_results) >= 2
        or evaluation.risk_flags
        or evaluation.percentage < 75
    ):
        return OverallStatus.NEEDS_ATTENTION
    if (
        evaluation.percentage >= 90
        and not failed_results
        and not evaluation.risk_flags
    ):
        return OverallStatus.EXCELLENT
    return OverallStatus.SATISFACTORY


def build_report_summary(
    evaluation: CallEvaluationResult,
    rubric: EvaluationRubric | None = None,
) -> ReportSummary:
    """Convert a structured evaluation into a compact manager-facing summary."""

    active_rubric = rubric or get_default_rubric()
    criterion_map = {
        item.criterion_id: item
        for item in active_rubric.criteria
    }
    overall_status = derive_overall_status(evaluation, active_rubric)
    strengths = _build_strengths(evaluation, criterion_map)
    weaknesses = _build_weaknesses(evaluation, criterion_map)
    next_actions = _build_next_actions(evaluation, criterion_map)
    short_summary = _build_short_summary(
        evaluation=evaluation,
        overall_status=overall_status,
        weaknesses=weaknesses,
    )
    return ReportSummary(
        call_id=evaluation.call_id,
        overall_status=overall_status,
        short_summary=short_summary,
        strengths=strengths,
        weaknesses=weaknesses,
        next_actions=next_actions,
    )


def render_manager_report(
    evaluation: CallEvaluationResult,
    summary: ReportSummary | None = None,
    rubric: EvaluationRubric | None = None,
) -> str:
    """Render a manager-facing Markdown report from an evaluation result."""

    active_rubric = rubric or get_default_rubric()
    criterion_map = {
        item.criterion_id: item
        for item in active_rubric.criteria
    }
    active_summary = summary or build_report_summary(evaluation, active_rubric)

    lines = [
        f"# Отчет по оценке звонка: {evaluation.call_id}",
        "",
        "## Общая сводка",
        f"- ID звонка: {evaluation.call_id}",
        f"- Общий статус: {_overall_status_label(active_summary.overall_status)}",
        f"- Итоговый балл: {evaluation.total_score}/{evaluation.max_score} ({evaluation.percentage}%)",
        f"- Краткий вывод: {active_summary.short_summary}",
        "",
        "## Сильные стороны",
        *_render_bullets(active_summary.strengths, empty_message="Явные сильные стороны не выявлены."),
        "",
        "## Зоны роста",
        *_render_bullets(active_summary.weaknesses, empty_message="Существенные проблемы не выявлены."),
        "",
        "## Рекомендованные действия",
        *_render_bullets(active_summary.next_actions, empty_message="Срочных действий не требуется."),
    ]

    if evaluation.risk_flags:
        lines.extend(
            [
                "",
                "## Флаги риска",
                *_render_bullets(evaluation.risk_flags, empty_message=""),
            ]
        )

    lines.extend(
        [
            "",
            "## Разбор по критериям",
            "| Критерий | Статус | Балл | Комментарий |",
            "| --- | --- | --- | --- |",
        ]
    )
    for result in evaluation.criterion_results:
        lines.append(
            "| "
            + " | ".join(
                (
                    _criterion_title(result, criterion_map),
                    _criterion_status_label(result.status),
                    f"{result.score}/{result.max_score}",
                    _criterion_notes(result),
                )
            )
            + " |"
        )

    return "\n".join(lines)


def evaluate_and_render_report(
    transcript: Transcript,
    rubric: EvaluationRubric | None = None,
) -> str:
    """Evaluate a transcript and render the manager-facing report."""

    active_rubric = rubric or get_default_rubric()
    if rubric is None:
        evaluation = evaluate_transcript(transcript)
    else:
        evaluation = evaluate_with_rubric(transcript, active_rubric)
    return render_manager_report(evaluation, rubric=active_rubric)


def _build_strengths(
    evaluation: CallEvaluationResult,
    criterion_map: dict[str, RubricCriterion],
) -> tuple[str, ...]:
    strengths = []
    for result in evaluation.criterion_results:
        if result.status != CriterionStatus.PASSED:
            continue
        evidence_quote = result.evidence[0].quote if result.evidence else ""
        note = result.comment or (
            f"Подтверждено фрагментом: {evidence_quote}"
            if evidence_quote
            else "Критерий выполнен и подтвержден."
        )
        strengths.append(f"{_criterion_title(result, criterion_map)}: {note}")
    return tuple(strengths)


def _build_weaknesses(
    evaluation: CallEvaluationResult,
    criterion_map: dict[str, RubricCriterion],
) -> tuple[str, ...]:
    weaknesses = []
    for result in evaluation.criterion_results:
        if result.status not in (CriterionStatus.FAILED, CriterionStatus.PARTIAL):
            continue
        note = _criterion_notes(result)
        weaknesses.append(f"{_criterion_title(result, criterion_map)}: {note}")
    return tuple(weaknesses)


def _build_next_actions(
    evaluation: CallEvaluationResult,
    criterion_map: dict[str, RubricCriterion],
) -> tuple[str, ...]:
    actions: list[str] = []
    seen: set[str] = set()

    for recommendation in evaluation.recommendations:
        _add_unique(actions, seen, recommendation)

    for result in evaluation.criterion_results:
        if result.status not in (CriterionStatus.FAILED, CriterionStatus.PARTIAL):
            continue
        if result.missing_elements:
            action = (
                f"Усилить критерий «{_criterion_title(result, criterion_map)}»: "
                + ", ".join(result.missing_elements)
            )
        elif result.comment:
            action = f"Усилить критерий «{_criterion_title(result, criterion_map)}»: {result.comment}"
        else:
            action = f"Проверить критерий «{_criterion_title(result, criterion_map)}»."
        _add_unique(actions, seen, action)

    if not actions and evaluation.risk_flags:
        for flag in evaluation.risk_flags:
            _add_unique(actions, seen, f"Проверить флаг риска: {flag}")

    return tuple(actions)


def _build_short_summary(
    evaluation: CallEvaluationResult,
    overall_status: OverallStatus,
    weaknesses: tuple[str, ...],
) -> str:
    lead = (
        f"Качество звонка оценено как «{_overall_status_label(overall_status)}»: "
        f"{evaluation.percentage}% ({evaluation.total_score}/{evaluation.max_score})."
    )
    if weaknesses:
        return f"{lead} Приоритетная зона для разбора: {weaknesses[0]}"
    return f"{lead} Критичных пробелов для коучинга не выявлено."


def _criterion_title(
    result: CriterionResult,
    criterion_map: dict[str, RubricCriterion],
) -> str:
    rubric_criterion = criterion_map.get(result.criterion_id)
    localized_title = CRITERION_TITLE_LABELS.get(result.criterion_id)
    if localized_title is not None:
        return localized_title
    if rubric_criterion is None:
        return result.criterion_id.replace("_", " ").title()
    return rubric_criterion.title


def _criterion_notes(result: CriterionResult) -> str:
    if result.missing_elements:
        return ", ".join(result.missing_elements)
    if result.comment:
        return result.comment
    if result.evidence:
        return f"Подтверждение: {result.evidence[0].quote}"
    return "Дополнительных комментариев нет."


def _overall_status_label(status: OverallStatus) -> str:
    return OVERALL_STATUS_LABELS.get(status, status.value)


def _criterion_status_label(status: CriterionStatus) -> str:
    return CRITERION_STATUS_LABELS.get(status, status.value)


def _is_critical(
    result: CriterionResult,
    criterion_map: dict[str, RubricCriterion],
) -> bool:
    rubric_criterion = criterion_map.get(result.criterion_id)
    return bool(rubric_criterion and rubric_criterion.critical)


def _add_unique(actions: list[str], seen: set[str], value: str) -> None:
    normalized = value.strip()
    if not normalized or normalized in seen:
        return
    seen.add(normalized)
    actions.append(normalized)


def _render_bullets(values: tuple[str, ...], empty_message: str) -> list[str]:
    if values:
        return [f"- {item}" for item in values]
    return [f"- {empty_message}"] if empty_message else []


__all__ = [
    "build_report_summary",
    "derive_overall_status",
    "evaluate_and_render_report",
    "render_manager_report",
]
