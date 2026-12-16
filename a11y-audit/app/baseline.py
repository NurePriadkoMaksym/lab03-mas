"""Базова лінія: один LLM-агент з тією самою вихідною схемою AuditReport."""

from __future__ import annotations

from google.adk.agents import LlmAgent
from google.adk.models.base_llm import BaseLlm

from .schemas import MAX_REPORT_VIOLATIONS, AuditReport

BASELINE_INSTRUCTION = f"""ROLE: single_auditor — експерт з цифрової доступності, який сам
виконує повний аудит екрана за WCAG 2.2 (усі чотири принципи: Perceivable,
Operable, Understandable, Robust) і складає звіт.

ВХІД: опис або HTML-фрагмент екрана у повідомленні користувача.

ПРАВИЛА:
1. Кожне порушення прив'язуй до одного критерію WCAG 2.2 у форматі X.Y.Z
   (критерій 4.1.1 у WCAG 2.2 вилучено). Не вигадуй номерів.
2. Фіксуй лише те, що прямо випливає з опису чи коду.
3. Об'єднуй дублікати; впорядкуй від critical до minor; не більше
   {MAX_REPORT_VIOLATIONS} порушень. issue — 1-2 речення, fix — одна дія.
4. priority_fixes — до 5 дій. conformance: fails_A, якщо є порушення рівня A;
   fails_AA, якщо лише AA/AAA; meets_AA, якщо порушень A/AA немає.
5. summary — 2-4 речення українською; назви критеріїв — англійською.
"""


def build_baseline(model: str | BaseLlm) -> LlmAgent:
    return LlmAgent(
        name="single_auditor",
        model=model,
        description="Один агент: повний аудит WCAG 2.2",
        instruction=BASELINE_INSTRUCTION,
        output_schema=AuditReport,
        output_key="draft_report",
    )
