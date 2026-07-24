from __future__ import annotations

import asyncio
import contextlib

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

    async def handle_user_message(self, text: str) -> asyncio.Task | None:
        """Blocks until the main model has produced an initial reply or
        decided to delegate to research. If it delegates, the multi-round
        research + follow-up is handed off to a background task (returned
        here, not awaited) so the caller isn't blocked on it.
        """
        async with self._lock:
            self.history.append({"role": "user", "content": text})
            response = await self._call_model()
            self.history.append(response.message)
            tool_calls = response.message.tool_calls

        if not tool_calls:
            print(f"\nassistant> {response.message.content or '(no response)'}\n")
            return None

        if response.message.content:
            print(f"\nassistant> {response.message.content}\n")
        else:
            print("\nassistant> Let me look into that — I'll keep you posted.\n")

        return asyncio.create_task(self._continue_with_tool_calls(tool_calls))

    async def _continue_with_tool_calls(self, tool_calls) -> None:
        response = None
        rounds = 0
        while tool_calls and rounds < MAX_ROUNDS:
            rounds += 1
            results = await self._run_tool_calls_with_checkins(tool_calls)
            async with self._lock:
                for tool_call, result in zip(tool_calls, results):
                    self.history.append(
                        {"role": "tool", "content": result, "tool_name": tool_call.function.name}
                    )
                response = await self._call_model()
                self.history.append(response.message)
                tool_calls = response.message.tool_calls

        content = response.message.content if response else None
        print(f"\nassistant> {content or '(no response)'}\n")

    async def _run_tool_calls_with_checkins(self, tool_calls) -> list[str]:
        checkin_task = asyncio.create_task(self._checkin_loop(tool_calls))
        try:
            return await asyncio.gather(*(self._run_tool_call(tc) for tc in tool_calls))
        finally:
            checkin_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await checkin_task

    async def _checkin_loop(self, tool_calls) -> None:
        questions = [
            (tool_call.function.arguments or {}).get("question", "")
            for tool_call in tool_calls
            if tool_call.function.name == "research"
        ]
        label = "; ".join(f'"{q}"' for q in questions) if questions else "that"

        interval = self.settings.checkin_interval_seconds
        elapsed = 0
        while True:
            await asyncio.sleep(interval)
            elapsed += interval
            print(f"\nassistant> Still researching {label} ({elapsed}s so far)...\n")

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
