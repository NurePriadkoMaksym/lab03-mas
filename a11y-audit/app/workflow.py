"""Граф робочого процесу аудиту доступності (Google ADK 2.x Workflow).

START -> validate_request
           |-- invalid --> build_report
           '-- valid --> (perceivable_auditor || operable_auditor || understandable_auditor)
                           -> audit_join (JoinNode) -> report_writer -> check_report
check_report: invalid -> report_writer | valid -> report_critic | give_up -> build_report
report_critic -> decide: revise -> report_writer | approve/stop -> build_report
"""

from __future__ import annotations

from google.adk.models.base_llm import BaseLlm
from google.adk.workflow import START, JoinNode, Workflow

from .agents import build_agents
from .nodes import build_report, check_report, decide, validate_request

MAX_CONCURRENCY = 3


def build_workflow(model: str | BaseLlm) -> Workflow:
    """Будує граф системи з переданою моделлю."""
    ag = build_agents(model)
    audit_join = JoinNode(name="audit_join")
    return Workflow(
        name="a11y_audit",
        description="Мультиагентний аудит доступності екрана за WCAG 2.2",
        edges=[
            (START, validate_request),
            (validate_request, {"valid": ag.auditors, "invalid": build_report}),
            (ag.auditors, audit_join),
            (audit_join, ag.report_writer, check_report),
            (
                check_report,
                {
                    "valid": ag.report_critic,
                    "invalid": ag.report_writer,
                    "give_up": build_report,
                },
            ),
            (ag.report_critic, decide),
            (
                decide,
                {
                    "revise": ag.report_writer,
                    "approve": build_report,
                    "stop": build_report,
                },
            ),
        ],
        max_concurrency=MAX_CONCURRENCY,
    )
