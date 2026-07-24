from __future__ import annotations

from dataclasses import dataclass, field

from ollama import AsyncClient

from ..config import Settings
from ..logging_setup import log_stats

_SUMMARIZE_PROMPT = (
    "Summarize the following excerpt from a webpage. Preserve concrete facts, "
    "numbers, names, and dates; drop boilerplate, navigation text, and filler. "
    "Be concise.\n\n---\n\n{chunk}"
)


@dataclass
class _PageState:
    title: str
    lines: list[str]
    cursor: int = 0


@dataclass
class FetchCache:
    """Per-research-run cache of fetched pages, so fetch_preview/fetch_more/
    fetch_full calls for the same URL share state (raw lines + read cursor).
    """

    _pages: dict[str, _PageState] = field(default_factory=dict)

    async def _ensure_fetched(self, client: AsyncClient, url: str) -> _PageState:
        page = self._pages.get(url)
        if page is None:
            response = await client.web_fetch(url)
            lines = (response.content or "").splitlines()
            page = _PageState(title=response.title or url, lines=lines)
            self._pages[url] = page
        return page

    async def preview(self, client: AsyncClient, settings: Settings, url: str) -> str:
        page = await self._ensure_fetched(client, url)
        chunk = page.lines[: settings.fetch_preview_lines]
        page.cursor = len(chunk)
        remaining = len(page.lines) - page.cursor
        return _format_chunk(page.title, "\n".join(chunk), remaining, summarized=False)

    async def more(self, client: AsyncClient, settings: Settings, url: str) -> str:
        page = await self._ensure_fetched(client, url)
        if page.cursor >= len(page.lines):
            return f'"{page.title}" ({url}): no more content — you have already read the whole page.'

        chunk_lines = page.lines[page.cursor : page.cursor + settings.fetch_chunk_lines]
        page.cursor += len(chunk_lines)
        remaining = len(page.lines) - page.cursor

        summary = await _summarize(client, settings, "\n".join(chunk_lines))
        return _format_chunk(page.title, summary, remaining, summarized=True)

    async def full(self, client: AsyncClient, settings: Settings, url: str) -> str:
        page = await self._ensure_fetched(client, url)
        remaining_lines = page.lines[page.cursor :]
        page.cursor = len(page.lines)
        if not remaining_lines:
            return f'"{page.title}" ({url}): no more content — you have already read the whole page.'
        return f'"{page.title}" ({url}), remaining content in full:\n\n' + "\n".join(remaining_lines)


async def _summarize(client: AsyncClient, settings: Settings, chunk: str) -> str:
    response = await client.chat(
        model=settings.summarizer_model,
        messages=[{"role": "user", "content": _SUMMARIZE_PROMPT.format(chunk=chunk)}],
        think=False,
    )
    log_stats("summarizer", response)
    return response.message.content


def _format_chunk(title: str, text: str, remaining_lines: int, *, summarized: bool) -> str:
    kind = "summary of next chunk" if summarized else "preview"
    header = f'"{title}" ({kind}):'
    footer = (
        f"[{remaining_lines} more lines available — call fetch_more for a summary "
        "or fetch_full for the exact remaining text]"
        if remaining_lines > 0
        else "[end of page]"
    )
    return f"{header}\n{text}\n\n{footer}"
