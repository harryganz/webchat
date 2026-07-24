"""Hand-written JSON tool schemas.

These are written by hand rather than derived from function introspection
because the fetch tools take an injected FetchCache/client that must not be
exposed to the model, so automatic function->schema generation would either
leak those params or require awkward closures. Explicit dicts keep the
LLM-facing contract obvious at a glance.
"""

RESEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "research",
        "description": (
            "Delegate a research question to a subagent that will search the "
            "web and read pages to answer it. Use this whenever you need "
            "current information, facts you're unsure of, or details from "
            "specific webpages. Returns a synthesized answer with source URLs."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "The question or topic to research.",
                }
            },
            "required": ["question"],
        },
    },
}

WEB_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "Search the web for a query and get back a list of matching pages with title, URL, and a short snippet.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The search query."},
            },
            "required": ["query"],
        },
    },
}

FETCH_PREVIEW_TOOL = {
    "type": "function",
    "function": {
        "name": "fetch_preview",
        "description": (
            "Fetch a URL and return just the first lines of its content, "
            "verbatim. Cheapest way to check whether a page is worth reading "
            "further. Call fetch_more or fetch_full on the same URL to see "
            "more of it."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "The URL to fetch."},
            },
            "required": ["url"],
        },
    },
}

FETCH_MORE_TOOL = {
    "type": "function",
    "function": {
        "name": "fetch_more",
        "description": (
            "Continue reading a URL previously seen via fetch_preview. "
            "Returns the next chunk of the page, summarized to save tokens. "
            "Can be called repeatedly to keep advancing through the page."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "The URL to continue reading."},
            },
            "required": ["url"],
        },
    },
}

FETCH_FULL_TOOL = {
    "type": "function",
    "function": {
        "name": "fetch_full",
        "description": (
            "Get the entire remaining content of a URL, verbatim and "
            "unsummarized. Use this only when you specifically need exact "
            "wording or details that a summary might have dropped."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "The URL to fetch in full."},
            },
            "required": ["url"],
        },
    },
}

SUBAGENT_TOOLS = [WEB_SEARCH_TOOL, FETCH_PREVIEW_TOOL, FETCH_MORE_TOOL, FETCH_FULL_TOOL]
