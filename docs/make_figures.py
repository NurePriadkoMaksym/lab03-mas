"""Рисунки для звіту: граф системи і вивід pytest.

Запуск (з каталогу a11y-audit, щоб pytest бачив проєкт):
  uv run --with matplotlib --with pillow python ../docs/make_figures.py
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

IMG = Path(__file__).parent / "img"
IMG.mkdir(exist_ok=True)

LLM = "#dbeafe"
FUNC = "#e5e7eb"
JOIN = "#fde68a"
EDGE = "#374151"


def graph() -> None:
    fig, ax = plt.subplots(figsize=(9, 11.5))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 13)
    ax.axis("off")
    nodes = {
        "START": (5, 12.4, "#f3f4f6", "START"),
        "validate": (5, 11.2, FUNC, "validate_request\n(функція)"),
        "perc": (2, 9.6, LLM, "perceivable_auditor\n(LLM)"),
        "oper": (5, 9.6, LLM, "operable_auditor\n(LLM)"),
        "und": (8, 9.6, LLM, "understandable_auditor\n(LLM)"),
        "join": (5, 8.1, JOIN, "audit_join\n(JoinNode)"),
        "writer": (5, 6.6, LLM, "report_writer\n(LLM)"),
        "check": (5, 5.1, FUNC, "check_report\n(функція, лічильник)"),
        "critic": (5, 3.6, LLM, "report_critic\n(LLM)"),
        "decide": (5, 2.1, FUNC, "decide\n(функція, лічильник)"),
        "build": (8.6, 0.7, FUNC, "build_report\n(функція)"),
    }
    w, h = 2.7, 0.85
    for x, y, color, label in nodes.values():
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                    boxstyle="round,pad=0.05,rounding_size=0.15",
                                    fc=color, ec=EDGE, lw=1.2))
        ax.text(x, y, label, ha="center", va="center", fontsize=9.5)

    def arrow(a, b, label="", rad=0.0, start=None, end=None, lx=0.0, ly=0.0):
        xa, ya = start or (nodes[a][0], nodes[a][1] - h / 2)
        xb, yb = end or (nodes[b][0], nodes[b][1] + h / 2)
        ax.add_patch(FancyArrowPatch((xa, ya), (xb, yb), arrowstyle="-|>", mutation_scale=14,
                                     color=EDGE, lw=1.1, connectionstyle=f"arc3,rad={rad}"))
        if label:
            ax.text((xa + xb) / 2 + lx, (ya + yb) / 2 + ly, label, fontsize=8.5, color="#1d4ed8",
                    ha="center", va="center",
                    bbox=dict(fc="white", ec="none", pad=0.5))

    arrow("START", "validate")
    for n in ("perc", "oper", "und"):
        arrow("validate", n, "valid" if n == "oper" else "")
        arrow(n, "join")
    arrow("join", "writer")
    arrow("writer", "check")
    arrow("check", "critic", "valid")
    arrow("critic", "decide")
    # цикли назад до writer
    arrow("check", "writer", "invalid", rad=-0.9,
          start=(nodes["check"][0] - w / 2, nodes["check"][1]),
          end=(nodes["writer"][0] - w / 2, nodes["writer"][1]), lx=-0.75)
    arrow("decide", "writer", "revise", rad=-0.55,
          start=(nodes["decide"][0] - w / 2, nodes["decide"][1]),
          end=(nodes["writer"][0] - w / 2 + 0.2, nodes["writer"][1] - h / 2), lx=-1.6)
    # виходи до build_report
    arrow("decide", "build", "approve / stop",
          start=(nodes["decide"][0] + w / 2, nodes["decide"][1]),
          end=(nodes["build"][0] - 0.4, nodes["build"][1] + h / 2), ly=0.2)
    arrow("check", "build", "give_up", rad=-0.25,
          start=(nodes["check"][0] + w / 2, nodes["check"][1]),
          end=(nodes["build"][0], nodes["build"][1] + h / 2), lx=1.4)
    arrow("validate", "build", "invalid", rad=-0.35,
          start=(nodes["validate"][0] + w / 2, nodes["validate"][1]),
          end=(nodes["build"][0] + 0.6, nodes["build"][1] + h / 2), lx=1.75, ly=-0.6)
    ax.text(0.2, 0.15, "Ліміти: MAX_WRITER_ROUNDS = 3, max_concurrency = 3", fontsize=9)
    fig.savefig(IMG / "graph.png", dpi=160, bbox_inches="tight")
    print("saved", IMG / "graph.png")


def pytest_image() -> None:
    env = dict(os.environ, GEMINI_API_KEY="", PYTHONIOENCODING="utf-8")
    out = subprocess.run(
        [sys.executable, "-m", "pytest", "-v", "-p", "no:warnings", "--no-header"],
        capture_output=True, text=True, encoding="utf-8", env=env,
    ).stdout
    lines = [ln.replace("tests/", "tests/") for ln in out.splitlines() if ln.strip()]
    (IMG / "pytest.txt").write_text(out, encoding="utf-8")
    font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 15)
    lh = 20
    width = max(font.getlength(ln) for ln in lines) + 40
    img = Image.new("RGB", (int(width), lh * len(lines) + 30), "#0c0c0c")
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        color = "#e5e5e5"
        if "PASSED" in ln or " passed" in ln:
            color = "#4ade80"
        if "FAILED" in ln or "failed" in ln:
            color = "#f87171"
        d.text((20, 15 + i * lh), ln, font=font, fill=color)
    img.save(IMG / "pytest.png")
    print("saved", IMG / "pytest.png", "|", lines[-1])


if __name__ == "__main__":
    graph()
    pytest_image()
