# webchat

A terminal chat agent backed by a local [Ollama](https://ollama.com) server. The main
model (`qwen3:4b`) can delegate research questions to a subagent that searches the web
and reads pages via Ollama's hosted `web_search`/`web_fetch` API, without blocking the
terminal — you can keep chatting while it works. Long pages are read progressively
(preview → summarized chunks → full text on demand) to keep token usage down.

## Requirements

- [Ollama](https://ollama.com) installed and running locally (`ollama serve`)
- Python 3.10+
- An [ollama.com](https://ollama.com) account and API key, for web search/fetch
  (local chat works without one, but the `research` tool won't)

## Install

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Pull the models used by default (skip any you've already got):

```sh
ollama pull qwen3:4b       # main chat + research subagent model
ollama pull qwen3:1.7b     # lightweight summarizer for long fetched pages
```

## Configure

```sh
cp .env.example .env
```

Edit `.env` and set `OLLAMA_API_KEY` to a key from your ollama.com account
(**Settings → Keys**). This key is only used for the hosted `web_search`/`web_fetch`
endpoints — it's unrelated to your local Ollama server, which needs no auth.

Everything else in `.env` is optional and defaults to sensible values — see the
comments in `.env.example` for what's tunable (models, context size, fetch chunk
sizes, search result count). Notably `NUM_CTX` defaults to `8192` rather than the
`~32000` Ollama's own docs suggest for search-heavy tool use, since that alone can
need ~7.4GB RAM for `qwen3:4b`; raise it in `.env` if your machine has the memory.

## Run

```sh
webchat
```

or equivalently:

```sh
python -m webchat
```

Type a message and press enter; `Ctrl-D` quits. If the model decides a question
needs current information, it'll kick off a research subagent in the background —
you'll see `[research] ...` status lines as it searches and reads pages, and you're
free to keep typing another message in the meantime.

Pass `-v`/`--verbose` to log Ollama generation stats (prompt/generation token
counts, tokens/sec, timing) for every model call, including the summarizer:

```sh
webchat -v
```

## How it works

```
User (terminal) <-> REPL (prompt_toolkit, asyncio)
                       |
                       v
                  MainAgent (qwen3:4b, tool: `research`)
                       |  research(question) tool call
                       v  (spawned as asyncio task; REPL keeps accepting input)
                  ResearchSubagent (qwen3:4b, tools: web_search,
                       fetch_preview, fetch_more, fetch_full)
                       |
                       +-- web_search -> Ollama cloud web_search API
                       +-- fetch_preview/more/full -> Ollama cloud web_fetch API
                                              |
                                              v
                                    fetch_more summarizes chunks
                                    via qwen3:1.7b (local, no tools)
```

The main agent only ever sees one tool, `research(question)` — all search/fetch
detail and raw page text stay inside the subagent's own isolated conversation, so
only its final synthesized answer (with source URLs) reaches the main thread.
