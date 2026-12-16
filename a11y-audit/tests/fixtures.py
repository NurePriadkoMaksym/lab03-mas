"""Тестові дані: екран, знахідки аудиторів, звіти, рецензії."""

from __future__ import annotations

import copy

SCREEN = """<form action="/login">
  <img src="logo.png">
  <input type="text" placeholder="Email">
  <input type="password" placeholder="Пароль">
  <div class="btn" onclick="login()" style="color:#aaa;background:#fff">Увійти</div>
  <p style="color:red">Невірний пароль</p>
</form>"""


def v(criterion, name, level, element, severity="serious"):
    return {
        "criterion": criterion,
        "criterion_name": name,
        "level": level,
        "element": element,
        "issue": f"Проблема з {element}",
        "fix": f"Виправити {element}",
        "severity": severity,
    }


PERCEIVABLE = {
    "principle": "perceivable",
    "violations": [
        v("1.1.1", "Non-text Content", "A", "img logo.png", "serious"),
        v("1.4.3", "Contrast (Minimum)", "AA", "div.btn", "serious"),
    ],
    "passed": ["1.4.4"],
    "notes": "",
}
OPERABLE = {
    "principle": "operable",
    "violations": [v("2.1.1", "Keyboard", "A", "div.btn", "critical")],
    "passed": [],
    "notes": "",
}
UNDERSTANDABLE = {
    "principle": "understandable",
    "violations": [
        v("3.3.2", "Labels or Instructions", "A", "input email", "serious"),
        v("4.1.2", "Name, Role, Value", "A", "div.btn", "critical"),
    ],
    "passed": [],
    "notes": "",
}

GOOD_REPORT = {
    "screen_title": "Форма входу",
    "summary": "Форма має критичні бар'єри для клавіатури і скрінрідерів.",
    "violations": [
        v("2.1.1", "Keyboard", "A", "div.btn", "critical"),
        v("4.1.2", "Name, Role, Value", "A", "div.btn", "critical"),
        v("1.1.1", "Non-text Content", "A", "img logo.png", "serious"),
        v("1.4.3", "Contrast (Minimum)", "AA", "div.btn", "serious"),
        v("3.3.2", "Labels or Instructions", "A", "input email", "serious"),
    ],
    "priority_fixes": ["Замінити div.btn на <button>"],
    "conformance": "fails_A",
}


def bad_report():
    """Звіт з порушенням без формату X.Y.Z і неіснуючим у WCAG 2.2 критерієм."""
    r = copy.deepcopy(GOOD_REPORT)
    r["violations"][0]["criterion"] = "2.1"
    r["violations"][1]["criterion"] = "4.1.1"
    return r


APPROVE = {"verdict": "approve", "issues": [], "score": 9}
REVISE = {
    "verdict": "revise",
    "issues": ["Для 1.4.3 вкажіть необхідне співвідношення 4.5:1"],
    "score": 6,
}


def script(writer=None, critic=None):
    return {
        "perceivable_auditor": [PERCEIVABLE],
        "operable_auditor": [OPERABLE],
        "understandable_auditor": [UNDERSTANDABLE],
        "report_writer": writer or [GOOD_REPORT],
        "report_critic": critic or [APPROVE],
    }
