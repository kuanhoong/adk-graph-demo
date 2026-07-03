"""Streaming layer for the demo UI.

`stream_query` runs the procurement graph ONCE (a single Runner over the
Workflow) and *yields* a structured item for every meaningful event — the
dispatch route, each agent node's output, tool calls, and loop-control
decisions — so a UI can show the graph executing in real time.

Each yielded item is a dict with a "kind" field:
    {"kind": "route",  "route": str, "pattern": str}
    {"kind": "text",   "agent": str, "text": str}
    {"kind": "tool",   "agent": str, "tool": str, "args": dict}
    {"kind": "final",  "text": str}
    {"kind": "error",  "text": str}
"""

from collections.abc import AsyncIterator

from google.genai.types import Content, Part

from .config import DEFAULT_USER_ID
from .nodes import KNOWN_ROUTES
from .runner import APP_NAME, event_output_text, runner, session_service

# Friendly label shown for each route, so the demo makes the pattern obvious.
ROUTE_PATTERNS = {
    "sourcing_agent": "Specialist",
    "compliance_agent": "Specialist",
    "general_procurement_agent": "Specialist",
    "find_and_quote_agent": "Sequential branch",
    "po_optimizer_agent": "Loop branch",
    "part_evaluator_agent": "Parallel branch",
}


def _node_name(event) -> str:
    """Best-effort name of the graph node that produced this event."""
    path = getattr(event.node_info, "path", None) or ""
    if path:
        # node paths look like 'procurement_workflow/price_agent@1'
        return path.rsplit("/", 1)[-1].split("@", 1)[0]
    return event.author


def _describe(event):
    """Turn a raw ADK event into zero or more UI items."""
    if not event.content or not event.content.parts:
        return
    agent = _node_name(event)
    for part in event.content.parts:
        func_call = getattr(part, "function_call", None)
        if func_call is not None:
            yield {
                "kind": "tool",
                "agent": agent,
                "tool": func_call.name,
                "args": dict(func_call.args) if func_call.args else {},
            }
            continue
        text = getattr(part, "text", None)
        # Skip streaming partials so we only emit each agent's settled output once.
        if text and text.strip() and not getattr(event, "partial", False):
            yield {"kind": "text", "agent": agent, "text": text.strip()}


async def stream_query(
    query: str, user_id: str = DEFAULT_USER_ID
) -> AsyncIterator[dict]:
    """Run the graph once and stream every step as structured UI items."""
    session = await session_service.create_session(app_name=APP_NAME, user_id=user_id)

    final = ""
    try:
        async for event in runner.run_async(
            user_id=user_id,
            session_id=session.id,
            new_message=Content(parts=[Part(text=query)], role="user"),
        ):
            # Graph routes ride on event.actions.route.
            route = getattr(event.actions, "route", None) if event.actions else None
            if route is not None:
                routes = route if isinstance(route, list) else [route]
                for r in routes:
                    if r in KNOWN_ROUTES:
                        # The dispatcher chose a workflow branch.
                        yield {
                            "kind": "route",
                            "route": r,
                            "pattern": ROUTE_PATTERNS.get(r, "Unknown"),
                        }
                    else:
                        # Loop-control decisions ('refine' / 'approved').
                        yield {
                            "kind": "tool",
                            "agent": _node_name(event),
                            "tool": f"route → {r}",
                            "args": {},
                        }

            for item in _describe(event):
                yield item

            # The last output-carrying event is the terminal node's answer.
            output = event_output_text(event)
            if output is not None:
                final = output
    except Exception as e:  # noqa: BLE001 — surface runtime errors in the feed
        yield {"kind": "error", "text": f"{e}"}
        return

    yield {"kind": "final", "text": final}
