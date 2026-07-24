from __future__ import annotations

import logging

STATS_LOGGER_NAME = "webchat.stats"

_stats_logger = logging.getLogger(STATS_LOGGER_NAME)


def configure_logging(verbose: bool) -> None:
    level = logging.INFO if verbose else logging.WARNING
    logging.basicConfig(level=level, format="%(message)s")
    _stats_logger.setLevel(level)


def log_stats(label: str, response) -> None:
    """Log tokens/sec and timing for an Ollama chat/generate response.

    `response` is a ChatResponse/GenerateResponse carrying prompt_eval_count,
    prompt_eval_duration, eval_count, eval_duration, total_duration (ns).
    """
    eval_count = getattr(response, "eval_count", None)
    eval_duration = getattr(response, "eval_duration", None)
    prompt_eval_count = getattr(response, "prompt_eval_count", None)
    prompt_eval_duration = getattr(response, "prompt_eval_duration", None)
    total_duration = getattr(response, "total_duration", None)

    tokens_per_sec = None
    if eval_count and eval_duration:
        tokens_per_sec = eval_count / (eval_duration / 1e9)

    parts = [f"[stats:{label}]"]
    if prompt_eval_count is not None:
        prompt_s = (prompt_eval_duration or 0) / 1e9
        parts.append(f"prompt={prompt_eval_count}tok/{prompt_s:.2f}s")
    if eval_count is not None:
        eval_s = (eval_duration or 0) / 1e9
        parts.append(f"gen={eval_count}tok/{eval_s:.2f}s")
    if tokens_per_sec is not None:
        parts.append(f"{tokens_per_sec:.1f}tok/s")
    if total_duration is not None:
        parts.append(f"total={total_duration / 1e9:.2f}s")

    _stats_logger.info(" ".join(parts))
