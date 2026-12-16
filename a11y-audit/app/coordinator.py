"""Просунутий крок 12: та сама задача як координатор з експертами.

Координатор (LlmAgent) сам вирішує, яких експертів викликати; експерти —
ті самі три аудитори, підключені як sub_agents з mode="single_turn" (ADK
перетворює їх на інструменти). Екран експертам передає координатор у запиті,
а не через стан сесії.
"""

from __future__ import annotations

from google.adk.agents import LlmAgent
from google.adk.models.base_llm import BaseLlm

from .agents import (
    OPERABLE_INSTRUCTION,
    PERCEIVABLE_INSTRUCTION,
    UNDERSTANDABLE_INSTRUCTION,
)
from .schemas import MAX_REPORT_VIOLATIONS, AuditorFindings, AuditReport

_SCREEN_BLOCK = "<<<\n{screen}\n>>>"
_FROM_REQUEST = "(повний текст екрана передано у вхідному повідомленні координатора)"

COORDINATOR_INSTRUCTION = f"""ROLE: audit_coordinator — координатор аудиту доступності екрана за WCAG 2.2.

У тебе є три експерти-інструменти: perceivable_auditor (1.x.x),
operable_auditor (2.x.x), understandable_auditor (3.x.x і 4.1.x).

ПОРЯДОК:
1. Виклич КОЖНОГО з трьох експертів рівно один раз, передавши повний текст
   екрана з повідомлення користувача без змін.
2. Склади зведений звіт лише з порушень, які повернули експерти; об'єднай
   дублікати; номер критерію у форматі X.Y.Z; не більше {MAX_REPORT_VIOLATIONS}
   порушень, від critical до minor.
3. conformance: fails_A, якщо є порушення рівня A; fails_AA, якщо лише AA/AAA;
   meets_AA, якщо порушень A/AA немає. summary — 2-4 речення українською.
"""


def build_coordinator(model: str | BaseLlm) -> LlmAgent:
    experts = [
        LlmAgent(
            name=name,
            model=model,
            description=desc,
            instruction=instr.replace(_SCREEN_BLOCK, _FROM_REQUEST),
            output_schema=AuditorFindings,
            mode="single_turn",
        )
        for name, desc, instr in [
            ("perceivable_auditor", "Аудит Perceivable (1.x.x) для переданого екрана", PERCEIVABLE_INSTRUCTION),
            ("operable_auditor", "Аудит Operable (2.x.x) для переданого екрана", OPERABLE_INSTRUCTION),
            ("understandable_auditor", "Аудит Understandable і Robust (3.x.x, 4.1.x)", UNDERSTANDABLE_INSTRUCTION),
        ]
    ]
    return LlmAgent(
        name="audit_coordinator",
        model=model,
        description="Координатор з експертами-аудиторами",
        instruction=COORDINATOR_INSTRUCTION,
        sub_agents=experts,
        output_schema=AuditReport,
        output_key="draft_report",
    )
