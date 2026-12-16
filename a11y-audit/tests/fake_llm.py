"""Підмінна модель для тестів: жодних звернень до API.

ScriptedLlm визначає агента за першим рядком системної інструкції
("ROLE: <name>") і повертає заздалегідь задані JSON-відповіді по черзі
(останню повторює). Усі виклики записуються для перевірок у тестах.
"""

from __future__ import annotations

import asyncio
import json
import re
from collections.abc import AsyncGenerator
from typing import Any

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from pydantic import Field

_ROLE = re.compile(r"ROLE:\s*([a-z_]+)")


class ScriptedLlm(BaseLlm):
    model: str = "scripted-fake"
    script: dict[str, list[Any]] = Field(default_factory=dict)
    calls: list[dict[str, Any]] = Field(default_factory=list)

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        system = str(llm_request.config.system_instruction or "")
        m = _ROLE.search(system)
        role = m.group(1) if m else "unknown"
        self.calls.append({"role": role, "system": system})
        queue = self.script.get(role)
        if not queue:
            raise AssertionError(f"Неочікуваний виклик моделі для ролі {role}")
        answer = queue.pop(0) if len(queue) > 1 else queue[0]
        text = answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False)
        await asyncio.sleep(0)
        yield LlmResponse(
            content=types.Content(role="model", parts=[types.Part(text=text)])
        )

    def count(self, role: str) -> int:
        return sum(1 for c in self.calls if c["role"] == role)


async def run_workflow(node, text: str) -> tuple[list, dict]:
    """Запускає граф на одному запиті; повертає (події, стан сесії)."""
    ss = InMemorySessionService()
    runner = Runner(node=node, app_name="test", session_service=ss)
    session = await ss.create_session(app_name="test", user_id="u")
    events = []
    async for ev in runner.run_async(
        user_id="u",
        session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part(text=text)]),
    ):
        events.append(ev)
    session = await ss.get_session(app_name="test", user_id="u", session_id=session.id)
    return events, dict(session.state)


def node_sequence(events) -> list[str]:
    """Імена вузлів у порядку появи їхніх результатів."""
    seq = []
    for ev in events:
        if ev.output is not None and ev.node_info and ev.node_info.path:
            seq.append(ev.node_info.path.split("/")[-1].split("@")[0])
    return seq
