from __future__ import annotations

import asyncio

from prompt_toolkit import PromptSession
from prompt_toolkit.patch_stdout import patch_stdout

from .agent.main_agent import MainAgent
from .config import load_settings
from .ollama_client import build_client


def _report_exception(task: asyncio.Task) -> None:
    if task.cancelled():
        return
    exc = task.exception()
    if exc is not None:
        print(f"[error] {exc}")


async def main() -> None:
    settings = load_settings()
    if not settings.has_web_access:
        print("Warning: OLLAMA_API_KEY not set — the research tool will be unavailable.\n")

    client = build_client(settings)
    agent = MainAgent(client, settings)
    session: PromptSession = PromptSession("you> ")

    print(
        f"webchat — model={settings.main_model}, summarizer={settings.summarizer_model}. "
        "Ctrl-D to quit.\n"
    )

    background_tasks: set[asyncio.Task] = set()

    def on_task_done(task: asyncio.Task) -> None:
        background_tasks.discard(task)
        _report_exception(task)

    with patch_stdout():
        while True:
            try:
                text = await session.prompt_async()
            except EOFError:
                break
            except KeyboardInterrupt:
                continue

            text = text.strip()
            if not text:
                continue

            task = await agent.handle_user_message(text)
            if task is not None:
                background_tasks.add(task)
                task.add_done_callback(on_task_done)

        if background_tasks:
            print("Waiting for in-progress research to finish...")
            await asyncio.gather(*background_tasks, return_exceptions=True)
