from __future__ import annotations

import argparse
import asyncio

from .logging_setup import configure_logging
from .repl import main as repl_main


def run() -> None:
    parser = argparse.ArgumentParser(
        prog="webchat", description="Terminal Ollama chat agent with async web-research subagents"
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="log Ollama generation stats (tokens/sec, timing) for every model call",
    )
    args = parser.parse_args()

    configure_logging(args.verbose)

    try:
        asyncio.run(repl_main())
    except KeyboardInterrupt:
        pass
