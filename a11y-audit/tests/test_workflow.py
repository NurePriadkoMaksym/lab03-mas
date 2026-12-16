"""Тести оркестрації графа з підмінною моделлю (без звернень до API)."""

from __future__ import annotations

import pytest

from app import nodes
from app.workflow import build_workflow
from tests.fake_llm import ScriptedLlm, node_sequence, run_workflow
from tests.fixtures import APPROVE, GOOD_REPORT, REVISE, SCREEN, bad_report, script

AUDITORS = ("perceivable_auditor", "operable_auditor", "understandable_auditor")


async def _run(model: ScriptedLlm, text: str = SCREEN):
    return await run_workflow(build_workflow(model), text)


@pytest.mark.asyncio
async def test_happy_path():
    """Щасливий шлях: 3 аудитори паралельно -> join -> writer -> check -> critic(approve)."""
    llm = ScriptedLlm(script=script())
    events, state = await _run(llm)
    seq = node_sequence(events)

    assert seq[0] == "validate_request"
    assert set(seq[1:4]) == set(AUDITORS)  # паралельна гілка
    assert seq[4:] == [
        "audit_join",
        "report_writer",
        "check_report",
        "report_critic",
        "decide",
        "build_report",
    ]
    assert len(llm.calls) == 5
    final = state["final_report"]
    assert final["status"] == "approved"
    assert final["rounds"] == 1
    assert len(final["report"]["violations"]) == 5
    assert "| 1 | 2.1.1 Keyboard" in final["markdown"]


@pytest.mark.asyncio
async def test_agents_share_state_through_templates():
    """Агенти бачать дані інших агентів лише через стан ({ключ} в інструкції)."""
    llm = ScriptedLlm(script=script())
    _, state = await _run(llm)
    for c in llm.calls:
        assert "<form action=\"/login\">" in c["system"]  # {screen}
    writer_sys = next(c["system"] for c in llm.calls if c["role"] == "report_writer")
    assert "img logo.png" in writer_sys  # {perceivable_findings}
    assert "input email" in writer_sys  # {understandable_findings}
    critic_sys = next(c["system"] for c in llm.calls if c["role"] == "report_critic")
    assert "Форма входу" in critic_sys  # {draft_report}
    for key in ("perceivable_findings", "operable_findings", "understandable_findings",
                "draft_report", "critique"):
        assert key in state


@pytest.mark.asyncio
async def test_revision_loop():
    """Цикл доопрацювання: критик просить правки, потім схвалює."""
    llm = ScriptedLlm(script=script(critic=[REVISE, APPROVE]))
    events, state = await _run(llm)

    assert llm.count("report_writer") == 2
    assert llm.count("report_critic") == 2
    second_writer = [c["system"] for c in llm.calls if c["role"] == "report_writer"][1]
    assert "4.5:1" in second_writer  # зауваження критика дійшло через {revision_request?}
    assert state["final_report"]["status"] == "approved"
    assert state["final_report"]["rounds"] == 2
    assert node_sequence(events).count("decide") == 2


@pytest.mark.asyncio
async def test_loop_limit():
    """Межа циклу: критик завжди просить правки -> зупинка після MAX_WRITER_ROUNDS."""
    llm = ScriptedLlm(script=script(critic=[REVISE]))
    _, state = await _run(llm)

    assert llm.count("report_writer") == nodes.MAX_WRITER_ROUNDS
    assert llm.count("report_critic") == nodes.MAX_WRITER_ROUNDS
    assert state["final_report"]["status"] == "max_rounds"
    assert state["final_report"]["critic_issues"]


@pytest.mark.asyncio
async def test_loop_limit_can_be_changed(monkeypatch):
    """Зміна ліміту ітерацій одразу змінює точку зупинки."""
    monkeypatch.setattr(nodes, "MAX_WRITER_ROUNDS", 1)
    llm = ScriptedLlm(script=script(critic=[REVISE]))
    _, state = await _run(llm)
    assert llm.count("report_writer") == 1
    assert state["final_report"]["status"] == "max_rounds"


@pytest.mark.asyncio
async def test_invalid_report_returned_to_author():
    """Невалідний звіт (номер не X.Y.Z, 4.1.1) повертається до report_writer."""
    llm = ScriptedLlm(script=script(writer=[bad_report(), GOOD_REPORT]))
    events, state = await _run(llm)

    seq = node_sequence(events)
    i = seq.index("check_report")
    assert seq[i + 1] == "report_writer"  # повернення автору, а не критику
    assert llm.count("report_writer") == 2
    assert llm.count("report_critic") == 1
    second_writer = [c["system"] for c in llm.calls if c["role"] == "report_writer"][1]
    assert "X.Y.Z" in second_writer and "4.1.1" in second_writer
    assert state["final_report"]["status"] == "approved"


@pytest.mark.asyncio
async def test_invalid_report_gives_up_after_limit():
    """Якщо автор так і не виправив формат — вилучення невалідного і позначка для людини."""
    llm = ScriptedLlm(script=script(writer=[bad_report()]))
    _, state = await _run(llm)

    assert llm.count("report_writer") == nodes.MAX_WRITER_ROUNDS
    assert llm.count("report_critic") == 0
    final = state["final_report"]
    assert final["status"] == "needs_human_review"
    crits = [x["criterion"] for x in final["report"]["violations"]]
    assert "2.1" not in crits and "4.1.1" not in crits
    assert len(final["removed_violations"]) == 2


@pytest.mark.parametrize(
    "text",
    ["привіт", "Розкажи анекдот про котів і собак, будь ласка, довгий і смішний"],
    ids=["too_short", "not_a_screen"],
)
@pytest.mark.asyncio
async def test_invalid_request_rejected_without_model_calls(text):
    """Некоректний запит відхиляється детермінованим вузлом, модель не викликається."""
    llm = ScriptedLlm(script=script())
    events, state = await _run(llm, text)

    assert llm.calls == []
    assert node_sequence(events) == ["validate_request", "build_report"]
    assert state["final_report"]["status"] == "rejected"
    assert state["final_report"]["reasons"]


@pytest.mark.asyncio
async def test_join_waits_for_all_auditors():
    """JoinNode передає writer'у результати всіх трьох аудиторів."""
    llm = ScriptedLlm(script=script())
    events, _ = await _run(llm)
    join_out = next(
        e.output for e in events
        if e.output is not None and node_sequence([e]) == ["audit_join"]
    )
    assert set(join_out) == set(AUDITORS)


def test_workflow_structure():
    wf = build_workflow(ScriptedLlm())
    names = {n.name for n in wf.graph.nodes}
    assert {"audit_join", "validate_request", "check_report", "decide", "build_report"} <= names
    assert wf.max_concurrency == 3
    assert APPROVE["verdict"] == "approve"
    assert GOOD_REPORT["conformance"] == "fails_A"


@pytest.mark.asyncio
async def test_baseline_single_call_same_schema():
    """Базова лінія: один виклик моделі, та сама схема AuditReport."""
    from app.baseline import build_baseline
    from app.schemas import AuditReport

    llm = ScriptedLlm(script={"single_auditor": [GOOD_REPORT]})
    _, state = await run_workflow(build_baseline(llm), SCREEN)
    assert len(llm.calls) == 1
    AuditReport.model_validate(state["draft_report"])
