from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from calleval_ai.domain import SpeakerRole, Transcript, TranscriptTurn


@dataclass(frozen=True, slots=True)
class ReportFixture:
    name: str
    call_id: str
    turns: tuple[tuple[SpeakerRole, str], ...]
    golden_report_path: Path

    def build_transcript(self) -> Transcript:
        return Transcript(
            call_id=self.call_id,
            language="ru",
            turns=tuple(
                TranscriptTurn(speaker=speaker, text=text)
                for speaker, text in self.turns
            ),
        )

    def read_golden_report(self) -> str:
        return self.golden_report_path.read_text(encoding="utf-8").rstrip("\n")


FIXTURES_ROOT = Path(__file__).parent / "fixtures" / "reports"

REPORT_FIXTURES: tuple[ReportFixture, ...] = (
    ReportFixture(
        name="strong",
        call_id="fixture-strong",
        turns=(
            (
                SpeakerRole.OPERATOR,
                "Здравствуйте, меня зовут Анна, компания Гипер. "
                "Звоню по вашему запросу. Подскажите, пожалуйста, "
                "какое количество столов вам нужно и когда нужна доставка?",
            ),
            (
                SpeakerRole.CLIENT,
                "Добрый день. Нам нужно десять столов к следующей неделе.",
            ),
            (
                SpeakerRole.OPERATOR,
                "Если я правильно понимаю, вам нужно десять столов к следующей неделе. "
                "Сначала подготовлю расчет, затем отправлю его сегодня на почту. "
                "Спасибо за звонок, до свидания.",
            ),
        ),
        golden_report_path=FIXTURES_ROOT / "strong.md",
    ),
    ReportFixture(
        name="weak",
        call_id="fixture-weak",
        turns=(
            (
                SpeakerRole.OPERATOR,
                "По вашему запросу могу сразу назвать цену.",
            ),
            (
                SpeakerRole.CLIENT,
                "Мне нужно понять сроки поставки.",
            ),
            (
                SpeakerRole.OPERATOR,
                "Доставка будет завтра.",
            ),
        ),
        golden_report_path=FIXTURES_ROOT / "weak.md",
    ),
    ReportFixture(
        name="critical",
        call_id="fixture-critical",
        turns=(
            (
                SpeakerRole.OPERATOR,
                "Слушайте, говорите быстрее, у меня мало времени.",
            ),
            (
                SpeakerRole.CLIENT,
                "Мне нужно оборудование для офиса, но это слишком дорого.",
            ),
            (
                SpeakerRole.OPERATOR,
                "Я уже сказал цену. Если не хотите, тогда все.",
            ),
        ),
        golden_report_path=FIXTURES_ROOT / "critical.md",
    ),
)


def get_report_fixture(name: str) -> ReportFixture:
    for fixture in REPORT_FIXTURES:
        if fixture.name == name:
            return fixture
    raise KeyError(f"Unknown report fixture: {name}")
