"""Streaming layer for the demo UI.

`stream_query` runs the manual router + dispatch (same logic as `runner.handle_query`)
but instead of only returning the final answer, it *yields* a structured item for
every meaningful step — router decision, each sub-agent's output, tool calls — so a
UI can show the agents working in real time.

Each yielded item is a dict with a "kind" field:
    {"kind": "route",  "route": str, "pattern": str}
    {"kind": "text",   "agent": str, "text": str}
    {"kind": "tool",   "agent": str, "tool": str, "args": dict}
    {"kind": "final",  "text": str}
    {"kind": "error",  "text": str}
"""

from collections.abc import AsyncIterator

from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import Session
from google.genai.types import Content, Part

from .agent import router_agent
from .config import DEFAULT_USER_ID
from .runner import session_service
from .sub_agents import worker_agents

# Friendly label shown for each route, so the demo makes the pattern obvious.
ROUTE_PATTERNS = {
    "sourcing_agent": "Specialist",
    "compliance_agent": "Specialist",
    "general_procurement_agent": "Specialist",
    "find_and_quote_agent": "Sequential workflow",
    "po_optimizer_agent": "Loop workflow",
    "part_evaluator_agent": "Parallel workflow",
}


async def _run(agent: Agent, query: str, session: Session, user_id: str):
    """Yield raw ADK events for one agent run."""
    runner = Runner(agent=agent, session_service=session_service, app_name=agent.name)
    async for event in runner.run_async(
        user_id=user_id,
        session_id=session.id,
        new_message=Content(parts=[Part(text=query)], role="user"),
    ):
        yield event


def _describe(event):
    """Turn a raw ADK event into zero or more UI items."""
    if not event.content or not event.content.parts:
        return
    author = event.author
    for part in event.content.parts:
        func_call = getattr(part, "function_call", None)
        if func_call is not None:
            yield {
                "kind": "tool",
                "agent": author,
                "tool": func_call.name,
                "args": dict(func_call.args) if func_call.args else {},
            }
            continue
        text = getattr(part, "text", None)
        # Skip streaming partials so we only emit each agent's settled output once.
        if text and text.strip() and not getattr(event, "partial", False):
            yield {"kind": "text", "agent": author, "text": text.strip()}


async def stream_query(
    query: str, user_id: str = DEFAULT_USER_ID
) -> AsyncIterator[dict]:
    """Route a query and stream every step as structured UI items."""
    # 1. Router decision.
    router_session = await session_service.create_session(
        app_name=router_agent.name, user_id=user_id
    )
    route = ""
    async for event in _run(router_agent, query, router_session, user_id):
        if event.is_final_response() and event.content and event.content.parts:
            route = (event.content.parts[0].text or "").strip().replace("'", "")

    yield {"kind": "route", "route": route, "pattern": ROUTE_PATTERNS.get(route, "Unknown")}

    if route not in worker_agents:
        yield {"kind": "error", "text": f"Router chose an unknown route: '{route}'"}
        return

    # 2. Run the chosen worker, streaming each sub-agent's activity.
    worker = worker_agents[route]
    worker_session = await session_service.create_session(
        app_name=worker.name, user_id=user_id
    )
    final = ""
    async for event in _run(worker, query, worker_session, user_id):
        for item in _describe(event):
            yield item
        if event.is_final_response() and event.content and event.content.parts:
            final = event.content.parts[0].text or final

    yield {"kind": "final", "text": final}
