"""Execution helper: run the procurement graph for one query.

v1 needed a manual dispatch loop here (ask the router, look the answer up in
a registry, spin up a second Runner for the worker). With the ADK 2 graph
there is exactly ONE Runner over the whole Workflow — routing happens inside
the graph via `route_dispatch`.
"""

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai.types import Content, Part

from .agent import root_agent
from .config import DEFAULT_USER_ID

APP_NAME = "manufacturing_procurement"

# One shared session service + runner for the whole app.
session_service = InMemorySessionService()
runner = Runner(node=root_agent, session_service=session_service, app_name=APP_NAME)


def event_output_text(event) -> str | None:
    """Extract the node output carried by an event, if any.

    Graph nodes surface their result two ways: LLM agent nodes flag their
    final message with ``node_info.message_as_output`` (the text lives in
    ``event.content``); function/join nodes set ``event.output`` directly.
    The LAST output-carrying event of a run is the terminal node's — i.e.
    the workflow's final answer.
    """
    if (
        getattr(event.node_info, "message_as_output", None)
        and event.content
        and event.content.parts
    ):
        text = "".join(p.text or "" for p in event.content.parts if p.text)
        if text.strip():
            return text
    if event.output is not None:
        return event.output if isinstance(event.output, str) else str(event.output)
    return None


async def handle_query(query: str, user_id: str = DEFAULT_USER_ID) -> str:
    """Run one query through the procurement graph. Returns the final brief."""
    print(f"\n{'=' * 60}\n🗣️  Processing New Query: '{query}'\n{'=' * 60}")

    session = await session_service.create_session(app_name=APP_NAME, user_id=user_id)

    final_response = ""
    try:
        async for event in runner.run_async(
            user_id=user_id,
            session_id=session.id,
            new_message=Content(parts=[Part(text=query)], role="user"),
        ):
            # The last output-carrying event is the terminal node's answer.
            output = event_output_text(event)
            if output is not None:
                final_response = output
    except Exception as e:  # noqa: BLE001 — surface any runtime error to the console
        final_response = f"An error occurred: {e}"

    print("\n" + "-" * 50)
    print("✅ Final Response:")
    print(final_response)
    print("-" * 50 + "\n")
    return final_response
