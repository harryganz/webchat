from __future__ import annotations

from ollama import AsyncClient

from .config import Settings


def build_client(settings: Settings) -> AsyncClient:
    """A single client for both local inference and Ollama's hosted
    web_search/web_fetch. chat()/generate() go to `settings.ollama_host`;
    web_search()/web_fetch() are hardcoded by the library to ollama.com and
    just need OLLAMA_API_KEY present in the environment, which AsyncClient
    picks up automatically regardless of `host`.
    """
    return AsyncClient(host=settings.ollama_host)
