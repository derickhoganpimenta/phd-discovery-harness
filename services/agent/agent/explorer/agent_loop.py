"""Hybrid LiteLLM agent loop (Fase 5)."""

from __future__ import annotations

import json
import logging
import os

from agent.adapters.registry import get_adapter
from agent.config_resolver import DiscoveryConfig
from agent.explorer.tools import run_tool, tool_catalog

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a UI discovery agent. Use tools to explore a web application and gather observations.
Call one tool at a time. When exploration is sufficient, call done with a summary.
Available paths include /members, /class_sessions, /memberships, /notification_logs."""


def run_agent_loop(page, run: dict, config: DiscoveryConfig, base_url: str, max_steps: int | None = None) -> list[dict]:
    if config.discovery_mode != "agent":
        return []

    steps = max_steps or config.max_agent_steps
    adapter = get_adapter(run.get("ui_surface") or "server_html")
    if hasattr(adapter, "attach"):
        adapter.attach(page)

    trace = []
    llm = config.llm

    if llm is None:
        return _scripted_agent_trace(adapter, page, base_url, config, steps)

    try:
        import litellm

        tools = [
            {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": tool["parameters"],
                },
            }
            for tool in tool_catalog()
        ]
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps({"context": run.get("context_prompt"), "base_url": base_url})},
        ]

        for step in range(steps):
            completion_kwargs = {
                "model": llm.model,
                "messages": messages,
                "tools": tools,
                "tool_choice": "auto",
                "api_key": llm.api_key,
                "api_base": llm.api_base,
                "temperature": 0,
            }
            if os.environ.get("SASI_SEED"):
                completion_kwargs["seed"] = int(os.environ["SASI_SEED"])
            response = litellm.completion(
                **completion_kwargs,
            )
            message = response.choices[0].message
            if not message.tool_calls:
                trace.append({"tool": "done", "result": {"summary": message.content or "completed"}})
                break

            for tool_call in message.tool_calls:
                name = tool_call.function.name
                args = json.loads(tool_call.function.arguments or "{}")
                if name == "done":
                    trace.append({"tool": "done", "result": args})
                    return trace

                result = _dispatch_tool(name, adapter, page, base_url, config, args)
                trace.append({"tool": name, "args": args, "result": result})
                messages.append({"role": "assistant", "tool_calls": [tool_call.model_dump()]})
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(result),
                    }
                )
        return trace
    except Exception as exc:
        logger.warning("Agent loop LLM failed, using scripted fallback: %s", exc)
        return _scripted_agent_trace(adapter, page, base_url, config, min(steps, 5))


def _scripted_agent_trace(adapter, page, base_url, config, steps) -> list[dict]:
    trace = []
    scripted = [
        ("classify_surface", {"hint": "auto"}),
        ("fetch_list_page", {"path": "/members", "base_url": base_url, "max_pages": config.max_list_pages}),
        ("fetch_list_page", {"path": "/class_sessions", "base_url": base_url, "max_pages": config.max_list_pages}),
        ("extract_form", {"path": "/members/new", "base_url": base_url}),
        ("done", {"summary": "scripted agent fallback completed"}),
    ]
    for name, args in scripted[:steps]:
        if name == "done":
            trace.append({"tool": "done", "result": args})
            break
        trace.append({"tool": name, "result": _dispatch_tool(name, adapter, page, base_url, config, args)})
    return trace


def _dispatch_tool(name, adapter, page, base_url, config, args) -> dict:
    # The target URL and pagination limit are harness-controlled values. Ignore
    # model supplied copies so they cannot cause duplicate keywords or redirect
    # the agent outside the authorized target.
    args = dict(args)
    args.pop("base_url", None)
    args.pop("max_pages", None)
    if name == "navigate":
        if not args.get("path"):
            return {"error": "navigate requires path"}
        adapter.navigate_to(page, args["path"], base_url)
        return {"url": page.url, "title": page.title()}
    if name == "fetch_list_page" and not args.get("path"):
        return {"error": "fetch_list_page requires path"}
    if name == "screenshot":
        return run_tool("screenshot", adapter, page, **args)
    if name == "extract_form":
        return run_tool("extract_form", adapter, page, base_url=base_url, **args)
    return run_tool(name, adapter, page, base_url=base_url, max_pages=config.max_list_pages, **args)
