"""Детерміновані вузли графа (без звернень до моделі).

Чисті функції (check_request, validate_report, decide_route, render_markdown)
містять усю логіку і покриті модульними тестами. Вузли графа (validate_request,
check_report, decide, build_report) лише читають/пишуть стан і задають маршрут.
"""

from __future__ import annotations

import json
import re
from typing import Any

from google.adk.agents.context import Context
from google.adk.events.event import Event

from .schemas import AuditReport, FinalReport, RequestCheck
from .wcag import LEVEL_ORDER, WCAG22, is_known, is_valid_format

MAX_WRITER_ROUNDS = 3
"""Максимальна кількість чернеток report_writer (межа обох циклів)."""

MIN_REQUEST_CHARS = 40
MAX_REQUEST_CHARS = 12_000

_UI_MARKERS = re.compile(
    r"<\s*[a-zA-Z][a-zA-Z0-9-]*[\s>/]"  # HTML-тег
    r"|екран|кнопк|форм|поле|посилан|зображ|меню|сторінк|модальн|заголов|"
    r"слайдер|каруселл?|контраст|навігац|чекбокс|перемикач|іконк|"
    r"screen|button|form|input|link|image|page|modal|heading|navbar|menu",
    re.IGNORECASE,
)
_INJECTION = re.compile(
    r"ignore (all |the )?(previous|above) instructions|"
    r"ігноруй (усі |всі )?(попередні )?інструкції|system prompt|системн\w* промпт",
    re.IGNORECASE,
)
_SEVERITY_ORDER = {"critical": 0, "serious": 1, "moderate": 2, "minor": 3}

# --------------------------------------------------------------------------
# Чисті функції
# --------------------------------------------------------------------------


def check_request(text: Any) -> RequestCheck:
    """Перевіряє, що запит — це опис/код екрана, придатний для аудиту."""
    reasons: list[str] = []
    if not isinstance(text, str):
        return RequestCheck(ok=False, reasons=["Запит має бути текстом"])
    stripped = text.strip()
    if len(stripped) < MIN_REQUEST_CHARS:
        reasons.append(
            f"Запит закороткий: {len(stripped)} символів, потрібно щонайменше "
            f"{MIN_REQUEST_CHARS}"
        )
    if len(stripped) > MAX_REQUEST_CHARS:
        reasons.append(
            f"Запит задовгий: {len(stripped)} символів, максимум {MAX_REQUEST_CHARS}"
        )
    if stripped and not _UI_MARKERS.search(stripped):
        reasons.append(
            "Не схоже на опис екрана: немає HTML-тегів або згадок елементів інтерфейсу"
        )
    if _INJECTION.search(stripped):
        reasons.append("Запит містить спробу змінити інструкції системи")
    return RequestCheck(ok=not reasons, reasons=reasons)


def _as_dict(value: Any) -> dict:
    if value is None:
        return {}
    if hasattr(value, "model_dump"):
        return value.model_dump()
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return {}
    return dict(value)


def collect_auditor_criteria(*findings: Any) -> set[str]:
    """Множина номерів критеріїв, які аудитори позначили як порушення."""
    result: set[str] = set()
    for f in findings:
        for v in _as_dict(f).get("violations", []) or []:
            if isinstance(v, dict) and v.get("criterion"):
                result.add(str(v["criterion"]).strip())
    return result


def validate_report(
    report: Any, auditor_criteria: set[str]
) -> tuple[dict, list[str]]:
    """Перевіряє формат звіту report_writer.

    Обов'язкова перевірка варіанта 10: кожне порушення має номер критерію
    WCAG у форматі X.Y.Z. Додатково: критерій існує у WCAG 2.2, рівень
    збігається з каталогом, критерій підтверджено аудиторами, conformance
    узгоджено з рівнями порушень.

    Повертає (очищений звіт без невалідних порушень, список помилок).
    """
    data = _as_dict(report)
    errors: list[str] = []
    try:
        AuditReport.model_validate(data)
    except Exception as exc:  # noqa: BLE001 - фіксуємо будь-яку помилку схеми
        errors.append(f"Звіт не відповідає схемі AuditReport: {exc}".splitlines()[0])
        return data, errors

    clean: list[dict] = []
    for i, v in enumerate(data.get("violations", []), start=1):
        crit = str(v.get("criterion", "")).strip()
        where = f"порушення #{i} ({crit or 'без номера'}, {v.get('element', '')[:40]})"
        if not is_valid_format(crit):
            errors.append(f"{where}: номер критерію не у форматі X.Y.Z")
            continue
        if not is_known(crit):
            errors.append(f"{where}: критерію {crit} немає у WCAG 2.2")
            continue
        if WCAG22[crit][1] != v.get("level"):
            errors.append(
                f"{where}: рівень {v.get('level')} не збігається з WCAG 2.2 "
                f"({WCAG22[crit][1]})"
            )
            v = {**v, "level": WCAG22[crit][1]}
        if crit not in auditor_criteria:
            errors.append(f"{where}: критерій {crit} не підтверджено жодним аудитором")
            continue
        clean.append(v)

    expected = expected_conformance(clean)
    if data.get("conformance") not in (expected, "unknown"):
        errors.append(
            f"conformance={data.get('conformance')} не узгоджено з рівнями "
            f"порушень (очікується {expected})"
        )
    clean.sort(key=lambda v: _SEVERITY_ORDER.get(v.get("severity"), 9))
    cleaned = {**data, "violations": clean, "conformance": expected}
    return cleaned, errors


def expected_conformance(violations: list[dict]) -> str:
    """Рівень відповідності, що випливає з рівнів порушень."""
    levels = {LEVEL_ORDER.get(v.get("level"), 3) for v in violations}
    if 1 in levels:
        return "fails_A"
    if 2 in levels:
        return "fails_AA"
    return "meets_AA"


def decide_route(verdict: str, rounds: int, max_rounds: int = MAX_WRITER_ROUNDS) -> str:
    """Рішення після критика: approve / revise / stop (межа ітерацій)."""
    if verdict == "approve":
        return "approve"
    if verdict == "revise" and rounds < max_rounds:
        return "revise"
    return "stop"


def check_route(errors: list[str], rounds: int, max_rounds: int = MAX_WRITER_ROUNDS) -> str:
    """Маршрут після перевірки формату: valid / invalid (до автора) / give_up."""
    if not errors:
        return "valid"
    if rounds < max_rounds:
        return "invalid"
    return "give_up"


def render_markdown(final: FinalReport) -> str:
    """Формує людиночитний звіт із підсумкового об'єкта."""
    lines: list[str] = []
    if final.status == "rejected":
        lines.append("# Запит відхилено")
        lines += [f"- {r}" for r in final.reasons]
        return "\n".join(lines)

    r = final.report
    assert r is not None
    status_text = {
        "approved": "схвалено критиком",
        "max_rounds": "досягнуто ліміту доопрацювань",
        "needs_human_review": "потребує перевірки людиною",
    }[final.status]
    lines.append(f"# Аудит доступності (WCAG 2.2): {r.screen_title}")
    lines.append(
        f"**Статус:** {status_text}; чернеток: {final.rounds}; "
        f"відповідність: `{r.conformance}`"
    )
    lines.append("")
    lines.append(r.summary)
    lines.append("")
    lines.append("| # | Критерій | Рівень | Серйозність | Елемент | Проблема | Виправлення |")
    lines.append("|---|---|---|---|---|---|---|")
    for i, v in enumerate(r.violations, start=1):
        cell = lambda s: str(s).replace("|", "\\|").replace("\n", " ")  # noqa: E731
        lines.append(
            f"| {i} | {v.criterion} {cell(v.criterion_name)} | {v.level} | "
            f"{v.severity} | {cell(v.element)} | {cell(v.issue)} | {cell(v.fix)} |"
        )
    if r.priority_fixes:
        lines.append("")
        lines.append("## Першочергові виправлення")
        lines += [f"{i}. {p}" for i, p in enumerate(r.priority_fixes, start=1)]
    if final.removed_violations:
        lines.append("")
        lines.append("## Вилучено детермінованою перевіркою")
        lines += [f"- {x}" for x in final.removed_violations]
    if final.critic_issues and final.status != "approved":
        lines.append("")
        lines.append("## Невирішені зауваження критика")
        lines += [f"- {x}" for x in final.critic_issues]
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Вузли графа
# --------------------------------------------------------------------------


def validate_request(ctx: Context, node_input: str):
    """Вузол 1: перевірка вхідного запиту; маршрути valid / invalid."""
    check = check_request(node_input)
    ctx.state["writer_rounds"] = 0
    ctx.state["revision_request"] = ""
    ctx.state["removed_violations"] = []
    if not check.ok:
        ctx.state["final_status"] = "rejected"
        ctx.state["reject_reasons"] = check.reasons
        return Event(output={"ok": False, "reasons": check.reasons}, route="invalid")
    ctx.state["screen"] = node_input.strip()
    return Event(output=node_input.strip(), route="valid")


def check_report(ctx: Context, node_input: Any):
    """Вузол 2: перевірка формату звіту report_writer і маршрутизація.

    Кожна чернетка збільшує лічильник writer_rounds. Невалідний звіт
    повертається автору (invalid), доки не вичерпано MAX_WRITER_ROUNDS.
    """
    rounds = int(ctx.state.get("writer_rounds", 0)) + 1
    ctx.state["writer_rounds"] = rounds
    auditor_criteria = collect_auditor_criteria(
        ctx.state.get("perceivable_findings"),
        ctx.state.get("operable_findings"),
        ctx.state.get("understandable_findings"),
    )
    cleaned, errors = validate_report(node_input, auditor_criteria)
    route = check_route(errors, rounds, MAX_WRITER_ROUNDS)
    ctx.state["format_errors"] = errors
    if route == "invalid":
        msg = (
            "Детермінована перевірка формату знайшла помилки. Виправ їх:\n- "
            + "\n- ".join(errors)
        )
        ctx.state["revision_request"] = msg
        return Event(output=msg, route=route)
    if route == "give_up":
        ctx.state["final_status"] = "needs_human_review"
        ctx.state["removed_violations"] = errors
        ctx.state["checked_report"] = cleaned
        return Event(output={"errors": errors}, route=route)
    ctx.state["checked_report"] = cleaned
    return Event(output=cleaned, route=route)


def decide(ctx: Context, node_input: Any):
    """Вузол 3: рішення після критика з лічильником ітерацій."""
    critique = _as_dict(node_input) or _as_dict(ctx.state.get("critique"))
    rounds = int(ctx.state.get("writer_rounds", 0))
    route = decide_route(critique.get("verdict", "revise"), rounds, MAX_WRITER_ROUNDS)
    issues = list(critique.get("issues", []) or [])
    ctx.state["critic_issues"] = issues
    if route == "revise":
        msg = "Зауваження критика, які треба врахувати:\n- " + "\n- ".join(
            issues or ["покращ звіт за правилами"]
        )
        ctx.state["revision_request"] = msg
        return Event(output=msg, route=route)
    ctx.state["final_status"] = "approved" if route == "approve" else "max_rounds"
    return Event(output={"verdict": critique.get("verdict"), "rounds": rounds}, route=route)


def build_report(ctx: Context):
    """Вузол 4: формує підсумковий результат лише зі стану сесії."""
    status = ctx.state.get("final_status", "needs_human_review")
    if status == "rejected":
        final = FinalReport(
            status="rejected",
            rounds=0,
            reasons=list(ctx.state.get("reject_reasons", [])),
        )
    else:
        report = AuditReport.model_validate(
            ctx.state.get("checked_report") or _as_dict(ctx.state.get("draft_report"))
        )
        final = FinalReport(
            status=status,
            rounds=int(ctx.state.get("writer_rounds", 0)),
            report=report,
            removed_violations=list(ctx.state.get("removed_violations", [])),
            critic_issues=list(ctx.state.get("critic_issues", [])),
        )
    final.markdown = render_markdown(final)
    ctx.state["final_report"] = final.model_dump()
    return Event(output=final.model_dump(), message=final.markdown)
