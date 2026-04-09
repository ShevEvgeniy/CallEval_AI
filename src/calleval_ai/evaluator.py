"""Deterministic transcript evaluation engine for the Russian text-first MVP."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .domain import (
    CallEvaluationResult,
    CriterionResult,
    CriterionStatus,
    Evidence,
    SpeakerRole,
    Transcript,
    TranscriptTurn,
)
from .rubric import EvaluationRubric, RubricCriterion, get_default_rubric


@dataclass(frozen=True, slots=True)
class _TurnView:
    index: int
    turn: TranscriptTurn
    normalized_text: str


SUPPORTED_LANGUAGE = "ru"

# Keep Russian heuristics as normal UTF-8 Cyrillic literals.
GREETING_WORDS = ("здравствуйте", "добрый день", "доброе утро", "добрый вечер")
IDENTIFICATION_WORDS = ("меня зовут", "это", "компания", "служба", "отдел", "менеджер")
PURPOSE_WORDS = ("по поводу", "по вашему запросу", "чем могу помочь", "как могу помочь")
NEED_DISCOVERY_WORDS = (
    "какой",
    "какая",
    "какие",
    "когда",
    "где",
    "как",
    "уточните",
    "подскажите",
    "расскажите",
    "сколько",
)
EXPLANATION_STRUCTURING_WORDS = ("это значит", "сначала", "затем", "дальше", "следующий шаг", "поэтому")
CONFUSION_WORDS = (
    "не понимаю",
    "непонятно",
    "что вы имеете в виду",
    "можете объяснить",
    "повторите",
)
POLITE_WORDS = ("пожалуйста", "спасибо", "благодарю", "конечно", "будьте добры")
RUDE_WORDS = ("успокойтесь", "это не моя проблема", "я уже сказал", "слушайте")
OBJECTION_WORDS = (
    "дорого",
    "слишком дорого",
    "неинтересно",
    "не хочу",
    "нет времени",
    "позже",
    "уже есть",
    "неудобно",
)
OBJECTION_RESPONSE_WORDS = (
    "понимаю",
    "понимаю вас",
    "давайте",
    "могу предложить",
    "можем",
    "вариант",
    "альтернатива",
)
CLOSING_WORDS = ("до свидания", "хорошего дня", "спасибо за звонок", "всего доброго")
NEXT_STEP_WORDS = (
    "следующий шаг",
    "я отправлю",
    "мы отправим",
    "сегодня",
    "завтра",
    "перезвоню",
    "свяжусь",
    "направлю",
)
PII_WORDS = ("телефон", "номер", "почта", "email", "адрес", "фамилия", "паспорт")
SCRIPT_CHECKLIST_ITEMS = {
    "greeting": "профессиональное открытие разговора",
    "need": "уточнение потребности",
    "next_step": "понятный следующий шаг",
}


def evaluate_transcript(transcript: Transcript) -> CallEvaluationResult:
    """Evaluate a transcript against the default MVP rubric."""

    return evaluate_with_rubric(transcript, get_default_rubric())


def evaluate_with_rubric(
    transcript: Transcript, rubric: EvaluationRubric
) -> CallEvaluationResult:
    """Evaluate a transcript against a rubric using deterministic text heuristics."""

    if transcript.language != SUPPORTED_LANGUAGE:
        raise ValueError(
            f"Unsupported transcript language: {transcript.language}. "
            f"The MVP evaluator supports only '{SUPPORTED_LANGUAGE}'."
        )

    turn_views = _build_turn_views(transcript.turns)
    operator_turns = tuple(view for view in turn_views if view.turn.speaker == SpeakerRole.OPERATOR)
    client_turns = tuple(view for view in turn_views if view.turn.speaker == SpeakerRole.CLIENT)

    evaluators = {
        "greeting_identification": _evaluate_greeting_identification,
        "need_discovery": _evaluate_need_discovery,
        "explanation_clarity": _evaluate_explanation_clarity,
        "politeness_tone": _evaluate_politeness_tone,
        "objection_handling": _evaluate_objection_handling,
        "next_steps_closing": _evaluate_next_steps_closing,
        "script_checklist_compliance": _evaluate_script_checklist_compliance,
        "pii_compliance_safe_phrasing": _evaluate_pii_compliance_safe_phrasing,
    }

    results = []
    for rubric_criterion in rubric.criteria:
        evaluator = evaluators.get(rubric_criterion.criterion_id)
        if evaluator is None:
            results.append(
                CriterionResult(
                    criterion_id=rubric_criterion.criterion_id,
                    score=0.0,
                    max_score=rubric_criterion.max_score,
                    status=CriterionStatus.FAILED,
                    missing_elements=("детерминированное правило пока не реализовано",),
                    comment="Для этого критерия пока нет детерминированного правила.",
                    confidence=0.2,
                )
            )
            continue
        results.append(evaluator(rubric_criterion, turn_views, operator_turns, client_turns))

    risk_flags = _collect_risk_flags(results)
    recommendations = _collect_recommendations(results)
    return CallEvaluationResult(
        call_id=transcript.call_id,
        criterion_results=tuple(results),
        risk_flags=risk_flags,
        recommendations=recommendations,
    )


def _build_turn_views(turns: Iterable[TranscriptTurn]) -> tuple[_TurnView, ...]:
    return tuple(
        _TurnView(index=index, turn=turn, normalized_text=_normalize(turn.text))
        for index, turn in enumerate(turns)
    )


def _normalize(text: str) -> str:
    return " ".join(text.lower().split())


def _contains_any(text: str, phrases: Iterable[str]) -> bool:
    return any(phrase in text for phrase in phrases)


def _question_count(turns: Iterable[_TurnView]) -> int:
    return sum(1 for view in turns if "?" in view.turn.text or _contains_any(view.normalized_text, NEED_DISCOVERY_WORDS))


def _evidence_from_turn(view: _TurnView) -> Evidence:
    return Evidence(
        turn_index=view.index,
        quote=view.turn.text,
        speaker=view.turn.speaker,
        start_seconds=view.turn.start_seconds,
        end_seconds=view.turn.end_seconds,
    )


def _score_result(
    criterion: RubricCriterion,
    status: CriterionStatus,
    evidence: tuple[Evidence, ...] = (),
    missing_elements: tuple[str, ...] = (),
    comment: str | None = None,
    confidence: float | None = None,
) -> CriterionResult:
    if status == CriterionStatus.PASSED:
        score = criterion.max_score
    elif status == CriterionStatus.PARTIAL:
        score = round(criterion.max_score * 0.5, 2)
    elif status == CriterionStatus.NOT_APPLICABLE:
        # Conservative rule: a missing scenario should not inflate totals.
        score = 0.0
    else:
        score = 0.0
    return CriterionResult(
        criterion_id=criterion.criterion_id,
        score=score,
        max_score=criterion.max_score,
        status=status,
        evidence=evidence,
        missing_elements=missing_elements,
        comment=comment,
        confidence=confidence,
    )


def _evaluate_greeting_identification(
    criterion: RubricCriterion,
    turn_views: tuple[_TurnView, ...],
    operator_turns: tuple[_TurnView, ...],
    client_turns: tuple[_TurnView, ...],
) -> CriterionResult:
    del client_turns
    opening_turns = operator_turns[:2]
    greeting_turn = next(
        (view for view in opening_turns if _contains_any(view.normalized_text, GREETING_WORDS)),
        None,
    )
    identification_turn = next(
        (view for view in opening_turns if _contains_any(view.normalized_text, IDENTIFICATION_WORDS)),
        None,
    )
    purpose_turn = next(
        (view for view in opening_turns if _contains_any(view.normalized_text, PURPOSE_WORDS)),
        None,
    )

    evidence = tuple(
        _evidence_from_turn(view)
        for view in (greeting_turn, identification_turn, purpose_turn)
        if view is not None
    )
    if greeting_turn and identification_turn and purpose_turn:
        return _score_result(
            criterion,
            CriterionStatus.PASSED,
            evidence=evidence,
            comment="В начале разговора есть приветствие, представление и обозначение цели.",
            confidence=0.94,
        )
    missing = []
    if greeting_turn and (identification_turn or purpose_turn):
        if not identification_turn:
            missing.append("четкое представление оператора или компании")
        if not purpose_turn:
            missing.append("обозначение цели разговора в начале")
        return _score_result(
            criterion,
            CriterionStatus.PARTIAL,
            evidence=evidence,
            missing_elements=tuple(missing),
            comment="Начало разговора присутствует, но оформлено неполно.",
            confidence=0.78,
        )
    return _score_result(
        criterion,
        CriterionStatus.FAILED,
        evidence=evidence,
        missing_elements=(
            "профессиональное приветствие в начале разговора",
            "четкое представление оператора или компании",
            "обозначение цели разговора в начале",
        ),
        comment="Разговор начинается без полноценного профессионального вступления.",
        confidence=0.88,
    )


def _evaluate_need_discovery(
    criterion: RubricCriterion,
    turn_views: tuple[_TurnView, ...],
    operator_turns: tuple[_TurnView, ...],
    client_turns: tuple[_TurnView, ...],
) -> CriterionResult:
    del turn_views
    early_operator_turns = operator_turns[:4]
    question_turns = tuple(
        view
        for view in early_operator_turns
        if "?" in view.turn.text or _contains_any(view.normalized_text, NEED_DISCOVERY_WORDS)
    )
    restatement_turn = next(
        (
            view
            for view in operator_turns
            if _contains_any(view.normalized_text, ("вам нужно", "вы хотите", "если я правильно понимаю", "то есть вам"))
        ),
        None,
    )
    evidence = tuple(_evidence_from_turn(view) for view in (*question_turns[:2],) if view is not None)
    if restatement_turn is not None and restatement_turn not in question_turns[:2]:
        evidence += (_evidence_from_turn(restatement_turn),)
    if len(question_turns) >= 1 and restatement_turn is not None:
        return _score_result(
            criterion,
            CriterionStatus.PASSED,
            evidence=evidence,
            comment="Оператор задает уточняющие вопросы и подтверждает потребность клиента.",
            confidence=0.9,
        )
    if len(question_turns) >= 1:
        return _score_result(
            criterion,
            CriterionStatus.PARTIAL,
            evidence=evidence,
            missing_elements=("более глубокое уточнение или явное подтверждение потребности",),
            comment="Уточнение потребности есть, но оно поверхностное.",
            confidence=0.72,
        )
    client_evidence = tuple(_evidence_from_turn(view) for view in client_turns[:1])
    return _score_result(
        criterion,
        CriterionStatus.FAILED,
        evidence=client_evidence,
        missing_elements=(
            "уточняющие вопросы до предложения решения",
            "явное подтверждение потребности клиента",
        ),
        comment="Оператор не показывает явного уточнения запроса клиента.",
        confidence=0.84,
    )


def _evaluate_explanation_clarity(
    criterion: RubricCriterion,
    turn_views: tuple[_TurnView, ...],
    operator_turns: tuple[_TurnView, ...],
    client_turns: tuple[_TurnView, ...],
) -> CriterionResult:
    del turn_views
    explanation_turns = tuple(
        view
        for view in operator_turns
        if _contains_any(view.normalized_text, EXPLANATION_STRUCTURING_WORDS)
        or len(view.turn.text.split()) >= 8
    )
    confusion_turn = next(
        (view for view in client_turns if _contains_any(view.normalized_text, CONFUSION_WORDS)),
        None,
    )
    if explanation_turns and confusion_turn is None:
        return _score_result(
            criterion,
            CriterionStatus.PASSED,
            evidence=tuple(_evidence_from_turn(view) for view in explanation_turns[:2]),
            comment="В разговоре есть структурное объяснение и нет явного маркера непонимания.",
            confidence=0.68,
        )
    if explanation_turns:
        evidence = tuple(_evidence_from_turn(view) for view in explanation_turns[:1])
        if confusion_turn is not None:
            evidence += (_evidence_from_turn(confusion_turn),)
        return _score_result(
            criterion,
            CriterionStatus.PARTIAL,
            evidence=evidence,
            missing_elements=("более ясное объяснение с первой попытки",),
            comment="Объяснение есть, но клиенту требуется дополнительное уточнение.",
            confidence=0.66,
        )
    evidence = tuple(_evidence_from_turn(view) for view in client_turns[:1])
    return _score_result(
        criterion,
        CriterionStatus.FAILED,
        evidence=evidence,
        missing_elements=("прямое объяснение решения, продукта или следующего шага",),
        comment="Явное объяснение в речи оператора не обнаружено.",
        confidence=0.55,
    )


def _evaluate_politeness_tone(
    criterion: RubricCriterion,
    turn_views: tuple[_TurnView, ...],
    operator_turns: tuple[_TurnView, ...],
    client_turns: tuple[_TurnView, ...],
) -> CriterionResult:
    del turn_views, client_turns
    rude_turn = next(
        (view for view in operator_turns if _contains_any(view.normalized_text, RUDE_WORDS)),
        None,
    )
    polite_turns = tuple(
        view for view in operator_turns if _contains_any(view.normalized_text, POLITE_WORDS)
    )
    if rude_turn is not None:
        return _score_result(
            criterion,
            CriterionStatus.FAILED,
            evidence=(_evidence_from_turn(rude_turn),),
            missing_elements=("стабильно уважительная формулировка",),
            comment="В речи оператора есть формулировка, звучащая резко или конфликтно.",
            confidence=0.87,
        )
    if len(polite_turns) >= 2:
        return _score_result(
            criterion,
            CriterionStatus.PASSED,
            evidence=tuple(_evidence_from_turn(view) for view in polite_turns[:2]),
            comment="Вежливые формулировки встречаются на протяжении разговора.",
            confidence=0.8,
        )
    if polite_turns:
        return _score_result(
            criterion,
            CriterionStatus.PARTIAL,
            evidence=(_evidence_from_turn(polite_turns[0]),),
            missing_elements=("более последовательная вежливая формулировка по ходу разговора",),
            comment="Тон приемлемый, но подтвержден слабо.",
            confidence=0.63,
        )
    return _score_result(
        criterion,
        CriterionStatus.PARTIAL,
        missing_elements=("явные маркеры вежливости, например спасибо или пожалуйста",),
        comment="Грубых формулировок нет, но подтверждение вежливого тона слабое.",
        confidence=0.52,
    )


def _evaluate_objection_handling(
    criterion: RubricCriterion,
    turn_views: tuple[_TurnView, ...],
    operator_turns: tuple[_TurnView, ...],
    client_turns: tuple[_TurnView, ...],
) -> CriterionResult:
    del turn_views
    objection_turn = next(
        (view for view in client_turns if _contains_any(view.normalized_text, OBJECTION_WORDS)),
        None,
    )
    if objection_turn is None:
        return _score_result(
            criterion,
            CriterionStatus.NOT_APPLICABLE,
            comment="В разговоре нет явного возражения или выраженного сомнения клиента.",
            confidence=0.93,
        )

    response_turn = next(
        (
            view
            for view in operator_turns
            if view.index > objection_turn.index
            and _contains_any(view.normalized_text, OBJECTION_RESPONSE_WORDS)
        ),
        None,
    )
    evidence = (_evidence_from_turn(objection_turn),)
    if response_turn is not None:
        evidence += (_evidence_from_turn(response_turn),)
        return _score_result(
            criterion,
            CriterionStatus.PASSED,
            evidence=evidence,
            comment="Оператор признает возражение и предлагает ответ по существу.",
            confidence=0.84,
        )
    return _score_result(
        criterion,
        CriterionStatus.FAILED,
        evidence=evidence,
        missing_elements=("признание возражения и ответ по существу",),
        comment="Возражение клиента есть, но конструктивный ответ оператора не обнаружен.",
        confidence=0.86,
    )


def _evaluate_next_steps_closing(
    criterion: RubricCriterion,
    turn_views: tuple[_TurnView, ...],
    operator_turns: tuple[_TurnView, ...],
    client_turns: tuple[_TurnView, ...],
) -> CriterionResult:
    del client_turns
    tail_start = max(len(turn_views) - max(3, len(turn_views) // 3), 0)
    final_operator_turns = tuple(view for view in operator_turns if view.index >= tail_start)
    next_step_turn = next(
        (view for view in final_operator_turns if _contains_any(view.normalized_text, NEXT_STEP_WORDS)),
        None,
    )
    closing_turn = next(
        (view for view in final_operator_turns if _contains_any(view.normalized_text, CLOSING_WORDS)),
        None,
    )
    evidence = tuple(
        _evidence_from_turn(view) for view in (next_step_turn, closing_turn) if view is not None
    )
    if next_step_turn and closing_turn:
        return _score_result(
            criterion,
            CriterionStatus.PASSED,
            evidence=evidence,
            comment="В завершении разговора есть и следующий шаг, и финальная закрывающая фраза.",
            confidence=0.92,
        )
    if next_step_turn or closing_turn:
        missing = []
        if not next_step_turn:
            missing.append("четкий следующий шаг перед завершением разговора")
        if not closing_turn:
            missing.append("профессиональная завершающая фраза")
        return _score_result(
            criterion,
            CriterionStatus.PARTIAL,
            evidence=evidence,
            missing_elements=tuple(missing),
            comment="Разговор завершен, но закрытие неполное.",
            confidence=0.8,
        )
    return _score_result(
        criterion,
        CriterionStatus.FAILED,
        missing_elements=("четкий следующий шаг", "профессиональная завершающая фраза"),
        comment="В финальной части разговора не хватает явной структуры закрытия.",
        confidence=0.87,
    )


def _evaluate_script_checklist_compliance(
    criterion: RubricCriterion,
    turn_views: tuple[_TurnView, ...],
    operator_turns: tuple[_TurnView, ...],
    client_turns: tuple[_TurnView, ...],
) -> CriterionResult:
    greeting = _evaluate_greeting_identification(
        criterion, turn_views, operator_turns, client_turns
    )
    need = _evaluate_need_discovery(criterion, turn_views, operator_turns, client_turns)
    closing = _evaluate_next_steps_closing(criterion, turn_views, operator_turns, client_turns)

    covered = {
        "greeting": greeting.status in (CriterionStatus.PASSED, CriterionStatus.PARTIAL),
        "need": need.status in (CriterionStatus.PASSED, CriterionStatus.PARTIAL),
        "next_step": closing.status in (CriterionStatus.PASSED, CriterionStatus.PARTIAL),
    }
    evidence = greeting.evidence[:1] + need.evidence[:1] + closing.evidence[:1]
    missing = tuple(label for key, label in SCRIPT_CHECKLIST_ITEMS.items() if not covered[key])
    if all(result.status == CriterionStatus.PASSED for result in (greeting, need, closing)):
        return _score_result(
            criterion,
            CriterionStatus.PASSED,
            evidence=evidence,
            comment="Все шаги базового MVP-чеклиста покрыты.",
            confidence=0.86,
        )
    if sum(1 for value in covered.values() if value) >= 2:
        return _score_result(
            criterion,
            CriterionStatus.PARTIAL,
            evidence=evidence,
            missing_elements=missing,
            comment="Большинство шагов базового чеклиста покрыто, но один шаг отсутствует или слабый.",
            confidence=0.78,
        )
    return _score_result(
        criterion,
        CriterionStatus.FAILED,
        evidence=evidence,
        missing_elements=missing,
        comment="В разговоре отсутствует несколько шагов базового чеклиста.",
        confidence=0.84,
    )


def _evaluate_pii_compliance_safe_phrasing(
    criterion: RubricCriterion,
    turn_views: tuple[_TurnView, ...],
    operator_turns: tuple[_TurnView, ...],
    client_turns: tuple[_TurnView, ...],
) -> CriterionResult:
    del client_turns
    pii_turns = tuple(
        view for view in operator_turns if _contains_any(view.normalized_text, PII_WORDS)
    )
    if not pii_turns:
        return _score_result(
            criterion,
            CriterionStatus.NOT_APPLICABLE,
            comment="В разговоре не видно сбора или подтверждения персональных данных со стороны оператора.",
            confidence=0.9,
        )
    repeated_turns = tuple(
        view for view in pii_turns if view.normalized_text.count("номер") >= 2 or len(view.turn.text.split()) >= 18
    )
    evidence = tuple(_evidence_from_turn(view) for view in pii_turns[:2])
    if repeated_turns:
        return _score_result(
            criterion,
            CriterionStatus.PARTIAL,
            evidence=evidence,
            missing_elements=("более короткая и минимальная формулировка при работе с персональными данными",),
            comment="Работа с персональными данными релевантна, но формулировка избыточна.",
            confidence=0.65,
        )
    if len(pii_turns) <= 2:
        return _score_result(
            criterion,
            CriterionStatus.PASSED,
            evidence=evidence,
            comment="Формулировки про персональные данные ограничены и привязаны к задаче.",
            confidence=0.72,
        )
    return _score_result(
        criterion,
        CriterionStatus.PARTIAL,
        evidence=evidence,
        missing_elements=("меньше повторов персональных данных",),
        comment="Персональные данные повторяются несколько раз, хотя явного рискованного раскрытия не видно.",
        confidence=0.61,
    )


def _collect_risk_flags(results: Iterable[CriterionResult]) -> tuple[str, ...]:
    flags = []
    for result in results:
        if result.status == CriterionStatus.FAILED:
            flags.append(f"{result.criterion_id}: failed")
    return tuple(flags)


def _collect_recommendations(results: Iterable[CriterionResult]) -> tuple[str, ...]:
    recommendations = []
    for result in results:
        if result.status in (CriterionStatus.FAILED, CriterionStatus.PARTIAL):
            if result.missing_elements:
                recommendations.append(
                    f"{result.criterion_id}: add " + ", ".join(result.missing_elements)
                )
            elif result.comment:
                recommendations.append(f"{result.criterion_id}: {result.comment}")
    return tuple(recommendations)


__all__ = ["evaluate_transcript", "evaluate_with_rubric"]
