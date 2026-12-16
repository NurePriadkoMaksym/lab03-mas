"""LLM-агенти системи аудиту доступності екрана (WCAG 2.2).

Кожен агент має одну роль, output_schema, output_key і числові межі відповіді.
Агенти обмінюються даними лише через стан сесії: аудитори пишуть у
*_findings, report_writer читає їх через шаблони {ключ} і пише draft_report,
report_critic читає draft_report і пише critique.
"""

from __future__ import annotations

from dataclasses import dataclass

from google.adk.agents import LlmAgent
from google.adk.models.base_llm import BaseLlm

from .schemas import (
    MAX_AUDITOR_VIOLATIONS,
    MAX_REPORT_VIOLATIONS,
    AuditorFindings,
    AuditReport,
    Critique,
)

_COMMON_AUDITOR_RULES = f"""
ВХІД: опис або HTML-фрагмент одного екрана інтерфейсу:
<<<
{{screen}}
>>>

ПРАВИЛА:
1. Перевіряй ЛИШЕ критерії свого принципу (див. ROLE). Інші принципи ігноруй.
2. Кожне порушення прив'язуй до одного критерію WCAG 2.2 у форматі X.Y.Z
   (наприклад 1.4.3). Не вигадуй номерів; критерій 4.1.1 у WCAG 2.2 вилучено.
3. Фіксуй лише те, що прямо випливає з опису чи коду. Якщо даних бракує —
   напиши про це в notes, а не в violations.
4. Не більше {MAX_AUDITOR_VIOLATIONS} порушень; поле issue — 1-2 речення,
   fix — одна конкретна дія. У passed — до 10 номерів перевірених і
   виконаних критеріїв.
5. Пиши українською; назви критеріїв (criterion_name) — англійською, як у WCAG.
"""

PERCEIVABLE_INSTRUCTION = (
    """ROLE: perceivable_auditor — аудитор принципу 1 «Perceivable» WCAG 2.2
(критерії 1.x.x: текстові альтернативи, мультимедіа, адаптивність і
структура, розрізнюваність — контраст, колір, масштабування, reflow).
Поле principle = "perceivable".
"""
    + _COMMON_AUDITOR_RULES
)

OPERABLE_INSTRUCTION = (
    """ROLE: operable_auditor — аудитор принципу 2 «Operable» WCAG 2.2
(критерії 2.x.x: клавіатура, час, судоми, навігація і фокус, способи
введення, розмір цілей 2.5.8, перетягування 2.5.7, фокус не перекрито 2.4.11).
Поле principle = "operable".
"""
    + _COMMON_AUDITOR_RULES
)

UNDERSTANDABLE_INSTRUCTION = (
    """ROLE: understandable_auditor — аудитор принципів 3 «Understandable» і
4 «Robust» WCAG 2.2 (критерії 3.x.x: мова, передбачуваність, допомога при
введенні, 3.3.7 Redundant Entry, 3.3.8 Accessible Authentication; а також
4.1.2 Name, Role, Value і 4.1.3 Status Messages).
Поле principle = "understandable".
"""
    + _COMMON_AUDITOR_RULES
)

REPORT_WRITER_INSTRUCTION = f"""ROLE: report_writer — укладач зведеного звіту аудиту доступності.

ЕКРАН:
<<<
{{screen}}
>>>

ЗНАХІДКИ АУДИТОРІВ (JSON):
- perceivable: {{perceivable_findings}}
- operable: {{operable_findings}}
- understandable/robust: {{understandable_findings}}

ЗАПИТ НА ДООПРАЦЮВАННЯ (порожньо для першої чернетки):
{{revision_request?}}

ПРАВИЛА:
1. Включай ЛИШЕ порушення зі знахідок аудиторів; нових критеріїв не додавай.
2. Об'єднай дублікати (той самий критерій і той самий елемент).
3. Номер criterion строго у форматі X.Y.Z; level — як у WCAG 2.2.
4. Впорядкуй violations від critical до minor; не більше {MAX_REPORT_VIOLATIONS}.
5. priority_fixes — до 5 дій, що найбільше покращать доступність.
6. conformance: fails_A, якщо є хоч одне порушення рівня A; fails_AA, якщо
   порушення лише рівня AA (та/або AAA); meets_AA, якщо порушень A/AA немає.
7. summary — 2-4 речення українською. screen_title — до 100 символів.
8. Якщо є запит на доопрацювання — виправ саме вказані в ньому проблеми.
"""

REPORT_CRITIC_INSTRUCTION = """ROLE: report_critic — рецензент звіту аудиту доступності.

ЕКРАН:
<<<
{screen}
>>>

ЗНАХІДКИ АУДИТОРІВ:
- perceivable: {perceivable_findings}
- operable: {operable_findings}
- understandable/robust: {understandable_findings}

ЧЕРНЕТКА ЗВІТУ (JSON):
{draft_report}

ЗАВДАННЯ: оціни, чи звіт (а) не пропускає суттєвих порушень зі знахідок,
(б) правильно визначає серйозність, (в) дає конкретні виконувані fix,
(г) має узгоджений conformance і корисні priority_fixes.

ПРАВИЛА:
1. verdict = "approve", якщо звіт можна віддати розробнику без змін по суті;
   інакше "revise".
2. issues — до 5 конкретних зауважень, кожне до 250 символів, з посиланням
   на критерій X.Y.Z, якого стосується. Для approve issues можуть бути порожні.
3. score — ціле від 1 до 10.
4. Не переписуй звіт сам і не вимагай критеріїв поза знахідками аудиторів.
"""


@dataclass(frozen=True)
class Agents:
    """Набір LLM-агентів системи."""

    perceivable_auditor: LlmAgent
    operable_auditor: LlmAgent
    understandable_auditor: LlmAgent
    report_writer: LlmAgent
    report_critic: LlmAgent

    @property
    def auditors(self) -> tuple[LlmAgent, LlmAgent, LlmAgent]:
        return (
            self.perceivable_auditor,
            self.operable_auditor,
            self.understandable_auditor,
        )


def build_agents(model: str | BaseLlm) -> Agents:
    """Створює всіх LLM-агентів з переданою моделлю (у тестах — підмінною)."""
    perceivable = LlmAgent(
        name="perceivable_auditor",
        model=model,
        description="Аудит принципу Perceivable (WCAG 2.2, 1.x.x)",
        instruction=PERCEIVABLE_INSTRUCTION,
        output_schema=AuditorFindings,
        output_key="perceivable_findings",
    )
    operable = LlmAgent(
        name="operable_auditor",
        model=model,
        description="Аудит принципу Operable (WCAG 2.2, 2.x.x)",
        instruction=OPERABLE_INSTRUCTION,
        output_schema=AuditorFindings,
        output_key="operable_findings",
    )
    understandable = LlmAgent(
        name="understandable_auditor",
        model=model,
        description="Аудит принципів Understandable і Robust (WCAG 2.2, 3.x.x, 4.1.x)",
        instruction=UNDERSTANDABLE_INSTRUCTION,
        output_schema=AuditorFindings,
        output_key="understandable_findings",
    )
    writer = LlmAgent(
        name="report_writer",
        model=model,
        description="Зводить знахідки аудиторів у звіт",
        instruction=REPORT_WRITER_INSTRUCTION,
        output_schema=AuditReport,
        output_key="draft_report",
    )
    critic = LlmAgent(
        name="report_critic",
        model=model,
        description="Рецензує чернетку звіту",
        instruction=REPORT_CRITIC_INSTRUCTION,
        output_schema=Critique,
        output_key="critique",
    )
    return Agents(perceivable, operable, understandable, writer, critic)
