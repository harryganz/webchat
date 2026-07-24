from __future__ import annotations

from ollama import AsyncClient

from ..config import Settings


async def run_web_search(client: AsyncClient, settings: Settings, query: str) -> str:
    """Search the web via Ollama's hosted web_search API and format the
    results as a numbered list the model can cite from.
    """
    response = await client.web_search(query=query, max_results=settings.search_max_results)
    results = response.results or []
    if not results:
        return f'No results for "{query}".'

    lines = [f'Search results for "{query}":']
    for i, result in enumerate(results, start=1):
        lines.append(f"{i}. {result.title} — {result.url}")
        if result.content:
            lines.append(f"   {result.content.strip()}")
    return "\n".join(lines)
