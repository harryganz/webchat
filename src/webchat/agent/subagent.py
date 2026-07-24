from __future__ import annotations

from ollama import AsyncClient

from ..config import Settings
from ..logging_setup import log_stats
from ..tools.fetch import FetchCache
from ..tools.schemas import SUBAGENT_TOOLS
from ..tools.search import run_web_search

MAX_ROUNDS = 8

SYSTEM_PROMPT = (
    "You are a research subagent. Use web_search to find candidate pages, "
    "then fetch_preview to cheaply check whether a page is relevant before "
    "committing to reading more of it. Use fetch_more to keep reading a "
    "relevant page in summarized chunks, and only reach for fetch_full when "
    "you need exact wording or details a summary might drop. Once you have "
    "enough information, respond with a final answer (no further tool "
    "calls): a concise, well-sourced synthesis citing the URLs you used."
)


def _status(message: str) -> None:
    print(f"[research] {message}")


class ResearchSubagent:
    def __init__(self, client: AsyncClient, settings: Settings):
        self.client = client
        self.settings = settings

    async def run(self, question: str) -> str:
        if not self.settings.has_web_access:
            return (
                "Web research is unavailable: OLLAMA_API_KEY is not set, so "
                "web_search/web_fetch cannot be used."
            )

        cache = FetchCache()
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ]

        for _ in range(MAX_ROUNDS):
            response = await self.client.chat(
                model=self.settings.main_model,
                messages=messages,
                tools=SUBAGENT_TOOLS,
                think=True,
                options={"num_ctx": self.settings.num_ctx},
            )
            log_stats("subagent", response)
            messages.append(response.message)

            tool_calls = response.message.tool_calls
            if not tool_calls:
                return response.message.content or "(research subagent returned no answer)"

            for tool_call in tool_calls:
                result = await self._dispatch(cache, tool_call)
                messages.append(
                    {"role": "tool", "content": result, "tool_name": tool_call.function.name}
                )

        return "(research subagent hit its round limit without a final answer)"

    async def _dispatch(self, cache: FetchCache, tool_call) -> str:
        name = tool_call.function.name
        args = tool_call.function.arguments or {}
        try:
            if name == "web_search":
                query = args["query"]
                _status(f'searching: "{query}"')
                return await run_web_search(self.client, self.settings, query)
            if name == "fetch_preview":
                url = args["url"]
                _status(f"reading {url}")
                return await cache.preview(self.client, self.settings, url)
            if name == "fetch_more":
                url = args["url"]
                _status(f"reading more of {url}")
                return await cache.more(self.client, self.settings, url)
            if name == "fetch_full":
                url = args["url"]
                _status(f"reading all of {url}")
                return await cache.full(self.client, self.settings, url)
            return f"Unknown tool: {name}"
        except Exception as exc:  # noqa: BLE001 - surfaced to the model, not fatal
            return f"Error calling {name}: {exc}"
