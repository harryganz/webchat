from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    ollama_api_key: str | None
    ollama_host: str
    main_model: str
    summarizer_model: str
    num_ctx: int
    fetch_preview_lines: int
    fetch_chunk_lines: int
    search_max_results: int
    checkin_interval_seconds: int

    @property
    def has_web_access(self) -> bool:
        return bool(self.ollama_api_key)


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        ollama_api_key=os.environ.get("OLLAMA_API_KEY") or None,
        ollama_host=os.environ.get("OLLAMA_HOST", "http://localhost:11434"),
        main_model=os.environ.get("MAIN_MODEL", "qwen3:4b"),
        summarizer_model=os.environ.get("SUMMARIZER_MODEL", "qwen3:1.7b"),
        num_ctx=int(os.environ.get("NUM_CTX", "8192")),
        fetch_preview_lines=int(os.environ.get("FETCH_PREVIEW_LINES", "40")),
        fetch_chunk_lines=int(os.environ.get("FETCH_CHUNK_LINES", "150")),
        search_max_results=int(os.environ.get("SEARCH_MAX_RESULTS", "5")),
        checkin_interval_seconds=int(os.environ.get("CHECKIN_INTERVAL_SECONDS", "20")),
    )
