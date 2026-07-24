from __future__ import annotations

import asyncio

from ollama import AsyncClient

from ..config import Settings
from ..logging_setup import log_stats
from ..tools.schemas import RESEARCH_TOOL
from .subagent import ResearchSubagent

SYSTEM_PROMPT = (
    "You are a helpful chat assistant. You have one tool, `research`, which "
    "delegates a question to a web-research subagent — use it whenever you "
    "need current information or facts you're not confident about. Otherwise "
    "answer directly and concisely."
)

MAX_ROUNDS = 6


class MainAgent:
    """Owns the main conversation. Only the model call + history mutation is
    locked; the lock is released while awaiting research subagents so a new
    user message can get an immediate reply in the meantime.
    """

    def __init__(self, client: AsyncClient, settings: Settings):
        self.client = client
        self.settings = settings
        self.history: list = [{"role": "system", "content": SYSTEM_PROMPT}]
        self._lock = asyncio.Lock()

    async def handle_user_message(self, text: str) -> None:
        async with self._lock:
            self.history.append({"role": "user", "content": text})
            response = await self._call_model()
            self.history.append(response.message)
            tool_calls = response.message.tool_calls

        rounds = 0
        while tool_calls and rounds < MAX_ROUNDS:
            rounds += 1
            results = await asyncio.gather(*(self._run_tool_call(tc) for tc in tool_calls))
            async with self._lock:
                for tool_call, result in zip(tool_calls, results):
                    self.history.append(
                        {"role": "tool", "content": result, "tool_name": tool_call.function.name}
                    )
                response = await self._call_model()
                self.history.append(response.message)
                tool_calls = response.message.tool_calls

        content = response.message.content or "(no response)"
        print(f"\nassistant> {content}\n")

    async def _call_model(self):
        response = await self.client.chat(
            model=self.settings.main_model,
            messages=self.history,
            tools=[RESEARCH_TOOL],
            think=True,
            options={"num_ctx": self.settings.num_ctx},
        )
        log_stats("main", response)
        return response

    async def _run_tool_call(self, tool_call) -> str:
        if tool_call.function.name != "research":
            return f"Unknown tool: {tool_call.function.name}"
        question = (tool_call.function.arguments or {}).get("question", "")
        subagent = ResearchSubagent(self.client, self.settings)
        return await subagent.run(question)
