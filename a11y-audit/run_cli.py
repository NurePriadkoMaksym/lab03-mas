"""Запуск системи з термінала зі збереженням трасування.

Приклади:
  uv run python run_cli.py "<опис або HTML екрана>"
  uv run python run_cli.py --file samples/q1_login.html --trace traces/trace_login.json
  uv run python run_cli.py --system baseline --file samples/q1_login.html
  uv run python run_cli.py --system coordinator --file samples/q1_login.html
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

load_dotenv()

from app.agent import MODEL_NAME, make_model  # noqa: E402
from app.baseline import build_baseline  # noqa: E402
from app.coordinator import build_coordinator  # noqa: E402
from app.nodes import validate_report  # noqa: E402
from app.wcag import WCAG22  # noqa: E402
from app.workflow import build_workflow  # noqa: E402

RUNS_DIR = Path("runs")


def _short(value: Any, limit: int = 300) -> Any:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    return text if len(text) <= limit else text[:limit] + "…"


def _node_name(path: str) -> str:
    return path.split("/")[-1].split("@")[0] if path else ""


def build_system(kind: str, model):
    if kind == "mas":
        return build_workflow(model)
    if kind == "baseline":
        return build_baseline(model)
    if kind == "coordinator":
        return build_coordinator(model)
    raise ValueError(kind)


async def run_system(kind: str, text: str, model_name: str = MODEL_NAME) -> dict:
    """Виконує одну систему на одному запиті; повертає трасування і метрики."""
    node = build_system(kind, make_model(model_name))
    ss = InMemorySessionService()
    runner = Runner(node=node, app_name="app", session_service=ss)
    session = await ss.create_session(app_name="app", user_id="cli")
    trace: list[dict] = []
    model_calls = 0
    tokens = {"prompt": 0, "output": 0, "total": 0}
    t0 = time.perf_counter()
    async for ev in runner.run_async(
        user_id="cli",
        session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part(text=text)]),
    ):
        entry: dict[str, Any] = {
            "t": round(time.perf_counter() - t0, 2),
            "node": _node_name(ev.node_info.path if ev.node_info else ""),
            "path": ev.node_info.path if ev.node_info else "",
            "author": ev.author,
        }
        if ev.usage_metadata is not None:
            model_calls += 1
            u = ev.usage_metadata
            tokens["prompt"] += u.prompt_token_count or 0
            tokens["output"] += (u.candidates_token_count or 0) + (u.thoughts_token_count or 0)
            tokens["total"] += u.total_token_count or 0
            entry["model_call"] = True
            entry["tokens"] = u.total_token_count
        if ev.actions and ev.actions.route is not None:
            entry["route"] = ev.actions.route
        fcs = ev.get_function_calls()
        if fcs:
            entry["function_calls"] = [fc.name for fc in fcs]
        if ev.output is not None:
            entry["output"] = _short(ev.output)
        elif ev.content and ev.content.parts and ev.content.parts[0].text:
            entry["text"] = _short(ev.content.parts[0].text)
        if ev.error_message:
            entry["error"] = ev.error_message
        trace.append(entry)
    elapsed = round(time.perf_counter() - t0, 2)
    session = await ss.get_session(app_name="app", user_id="cli", session_id=session.id)
    state = dict(session.state)

    if kind == "mas":
        final = state.get("final_report", {})
        report = final.get("report")
        status = final.get("status")
        markdown = final.get("markdown", "")
    else:
        report = state.get("draft_report")
        status = "single_pass" if report else "no_output"
        markdown = ""
    # однакова детермінована перевірка для всіх систем (формат X.Y.Z, каталог)
    format_errors = validate_report(report, set(WCAG22))[1] if report else ["немає звіту"]
    return {
        "system": kind,
        "model": model_name,
        "status": status,
        "elapsed_s": elapsed,
        "model_calls": model_calls,
        "tokens": tokens,
        "writer_rounds": state.get("writer_rounds"),
        "format_errors": format_errors,
        "report": report,
        "markdown": markdown,
        "route": [e["node"] + (f"[{e['route']}]" if "route" in e else "") for e in trace if "output" in e],
        "trace": trace,
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Аудит доступності екрана (WCAG 2.2)")
    p.add_argument("query", nargs="?", help="Опис або HTML екрана")
    p.add_argument("--file", help="Файл з описом/HTML екрана")
    p.add_argument("--system", choices=["mas", "baseline", "coordinator"], default="mas")
    p.add_argument("--model", default=MODEL_NAME)
    p.add_argument("--trace", help="Куди зберегти трасування (JSON)")
    a = p.parse_args()
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")
    text = Path(a.file).read_text(encoding="utf-8") if a.file else a.query
    if not text:
        p.error("передайте запит або --file")

    result = asyncio.run(run_system(a.system, text, a.model))
    out = Path(a.trace) if a.trace else RUNS_DIR / f"{time.strftime('%Y%m%d-%H%M%S')}_{a.system}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"query": text, **result}, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Маршрут:", " -> ".join(result["route"]))
    print(
        f"Статус: {result['status']}; викликів моделі: {result['model_calls']}; "
        f"токенів: {result['tokens']['total']}; час: {result['elapsed_s']} с"
    )
    if result["format_errors"]:
        print("Помилки формату:", result["format_errors"])
    print()
    print(result["markdown"] or json.dumps(result["report"], ensure_ascii=False, indent=2))
    print(f"\nТрасування: {out}")


if __name__ == "__main__":
    main()
