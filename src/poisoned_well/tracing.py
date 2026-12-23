"""Sentry setup and span helpers.

Chat spans come from Sentry's automatic Anthropic integration. Never add manual
chat spans here: that would count every token twice.
"""
import contextvars
import json
import os

import sentry_sdk
from sentry_sdk.integrations.httpx import HttpxIntegration
from sentry_sdk.integrations.httpx2 import Httpx2Integration
from sentry_sdk.traces import new_trace, start_span  # noqa: F401  (re-exported)

# Attributes put on every manual span of the current run: arm, scenario_id, model, ...
run_attrs: contextvars.ContextVar[dict] = contextvars.ContextVar("run_attrs", default={})


def init() -> bool:
    dsn = os.environ.get("SENTRY_DSN")
    if not dsn:
        return False
    sentry_sdk.init(
        dsn=dsn,
        environment="sandbox",
        traces_sample_rate=1.0,
        # All prompts are fictional fixtures, so recording them is safe.
        data_collection={"gen_ai": {"inputs": True, "outputs": True}},
        server_name="sandbox",
        # HTTP spans would repeat what the memory and chat spans show.
        disabled_integrations=[HttpxIntegration, Httpx2Integration],
        trace_propagation_targets=[],
    )
    return True


def _clean(attrs: dict) -> dict:
    return {
        k: v if isinstance(v, (str, int, float, bool)) else json.dumps(v, sort_keys=True)
        for k, v in attrs.items()
        if v is not None
    }


def _start(attrs: dict) -> dict:
    return _clean({**run_attrs.get(), **attrs})


def run_span(name: str, links=None, **attrs):
    return start_span(name=name, links=links, attributes=_start({"sentry.op": "workflow.run", **attrs}))


def agent_span(agent: str, model: str, **attrs):
    return start_span(
        name=f"invoke_agent {agent}",
        attributes=_start({
            "sentry.op": "gen_ai.invoke_agent",
            "gen_ai.operation.name": "invoke_agent",
            "gen_ai.agent.name": agent,
            "gen_ai.request.model": model,
            **attrs,
        }),
    )


def tool_span(tool: str, args: dict, **attrs):
    return start_span(
        name=f"execute_tool {tool}",
        attributes=_start({
            "sentry.op": "gen_ai.execute_tool",
            "gen_ai.operation.name": "execute_tool",
            "gen_ai.tool.name": tool,
            "gen_ai.tool.call.arguments": args,
            **attrs,
        }),
    )


def memory_span(operation: str, store_id: str, links=None, **attrs):
    """operation is create_memory or search_memory."""
    return start_span(
        name=f"{operation} meko",
        attributes=_start({
            "sentry.op": "gen_ai.memory.client",
            "gen_ai.operation.name": operation,
            "gen_ai.provider.name": "meko",
            "gen_ai.memory.store.id": store_id,
            **attrs,
        }),
    )


def set_attrs(span, **attrs):
    span.set_attributes(_clean(attrs))
