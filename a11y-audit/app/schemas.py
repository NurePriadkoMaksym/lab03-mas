"""Контракти даних мультиагентної системи аудиту доступності (Pydantic).

Кожен LLM-агент має output_schema з цього модуля; числові межі (max_length,
кількість елементів) обмежують розмір відповіді моделі.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

MAX_AUDITOR_VIOLATIONS = 8
MAX_REPORT_VIOLATIONS = 20

Severity = Literal["critical", "serious", "moderate", "minor"]
Level = Literal["A", "AA", "AAA"]


class Violation(BaseModel):
    """Одне порушення WCAG 2.2, знайдене на екрані."""

    criterion: str = Field(
        description="Номер критерію успіху WCAG 2.2 у форматі X.Y.Z, напр. 1.4.3",
        max_length=8,
    )
    criterion_name: str = Field(
        description="Англійська назва критерію, напр. 'Contrast (Minimum)'",
        max_length=80,
    )
    level: Level = Field(description="Рівень відповідності критерію: A, AA або AAA")
    element: str = Field(
        description="Елемент екрана, де знайдено проблему (селектор або опис)",
        max_length=150,
    )
    issue: str = Field(description="Суть порушення, 1-2 речення", max_length=350)
    fix: str = Field(description="Конкретна рекомендація з виправлення", max_length=350)
    severity: Severity = Field(description="Серйозність для користувача")


class AuditorFindings(BaseModel):
    """Результат одного аудитора за його принципом WCAG."""

    principle: Literal["perceivable", "operable", "understandable"] = Field(
        description="Принцип WCAG, за який відповідає аудитор"
    )
    violations: list[Violation] = Field(
        default_factory=list,
        description=f"Знайдені порушення, не більше {MAX_AUDITOR_VIOLATIONS}",
        max_length=MAX_AUDITOR_VIOLATIONS,
    )
    passed: list[str] = Field(
        default_factory=list,
        description="Номери критеріїв X.Y.Z, які перевірено і виконано (до 10)",
        max_length=10,
    )
    notes: str = Field(
        default="",
        description="Що неможливо перевірити з опису (до 300 символів)",
        max_length=300,
    )


class AuditReport(BaseModel):
    """Зведений звіт аудиту доступності екрана."""

    screen_title: str = Field(description="Коротка назва екрана", max_length=100)
    summary: str = Field(
        description="Загальний висновок про доступність, 2-4 речення", max_length=700
    )
    violations: list[Violation] = Field(
        default_factory=list,
        description=(
            "Усі підтверджені порушення без дублікатів, від critical до minor, "
            f"не більше {MAX_REPORT_VIOLATIONS}"
        ),
        max_length=MAX_REPORT_VIOLATIONS,
    )
    priority_fixes: list[str] = Field(
        default_factory=list,
        description="До 5 першочергових виправлень, кожне до 200 символів",
        max_length=5,
    )
    conformance: Literal["fails_A", "fails_AA", "meets_AA", "unknown"] = Field(
        description=(
            "Оцінка відповідності: fails_A — є порушення рівня A; fails_AA — "
            "порушення лише рівня AA; meets_AA — порушень A/AA немає"
        )
    )


class Critique(BaseModel):
    """Рецензія критика на чернетку звіту."""

    verdict: Literal["approve", "revise"] = Field(
        description="approve — звіт можна публікувати; revise — потрібне доопрацювання"
    )
    issues: list[str] = Field(
        default_factory=list,
        description="До 5 конкретних зауважень до звіту, кожне до 250 символів",
        max_length=5,
    )
    score: int = Field(
        description="Оцінка якості звіту від 1 до 10", ge=1, le=10
    )


class RequestCheck(BaseModel):
    """Результат детермінованої перевірки вхідного запиту."""

    ok: bool
    reasons: list[str] = Field(default_factory=list)


class FinalReport(BaseModel):
    """Підсумковий результат, який формує детермінований вузол build_report."""

    status: Literal["approved", "max_rounds", "needs_human_review", "rejected"]
    rounds: int = Field(description="Кількість чернеток report_writer")
    report: AuditReport | None = None
    removed_violations: list[str] = Field(
        default_factory=list,
        description="Порушення, вилучені детермінованою перевіркою",
    )
    critic_issues: list[str] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
    markdown: str = ""
