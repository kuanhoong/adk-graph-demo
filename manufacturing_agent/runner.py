"""Execution helpers: run a single agent, and the manual router dispatch loop.

This is the cleaned-up, importable version of the notebook's `run_agent_query`
helper and the `if chosen_route in worker_agents` dispatch logic.
"""

from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService, Session
from google.genai.types import Content, Part

from .agent import router_agent
from .config import DEFAULT_USER_ID
from .sub_agents import worker_agents

# One shared session service for the whole app, like the notebook.
session_service = InMemorySessionService()


async def run_agent_query(
    agent: Agent,
    query: str,
    session: Session,
    user_id: str,
    is_router: bool = False,
) -> str:
    """Initialize a runner and execute a single query for one agent/session."""
    print(f"\n🚀 Running query for agent: '{agent.name}' in session: '{session.id}'...")

    runner = Runner(agent=agent, session_service=session_service, app_name=agent.name)

    final_response = ""
    try:
        async for event in runner.run_async(
            user_id=user_id,
            session_id=session.id,
            new_message=Content(parts=[Part(text=query)], role="user"),
        ):
            if event.is_final_response() and event.content and event.content.parts:
                final_response = event.content.parts[0].text
    except Exception as e:  # noqa: BLE001 — surface any runtime error to the console
        final_response = f"An error occurred: {e}"

    if not is_router:
        print("\n" + "-" * 50)
        print("✅ Final Response:")
        print(final_response)
        print("-" * 50 + "\n")

    return final_response


async def handle_query(query: str, user_id: str = DEFAULT_USER_ID) -> str:
    """Route a single user query and run the chosen worker. Returns its response."""
    print(f"\n{'=' * 60}\n🗣️  Processing New Query: '{query}'\n{'=' * 60}")

    # 1. Ask the router which worker should handle this.
    router_session = await session_service.create_session(
        app_name=router_agent.name, user_id=user_id
    )
    print("🧠 Asking the router agent to make a decision...")
    chosen_route = await run_agent_query(
        router_agent, query, router_session, user_id, is_router=True
    )
    chosen_route = chosen_route.strip().replace("'", "")
    print(f"🚦 Router has selected route: '{chosen_route}'")

    # 2. Dispatch to the chosen worker (the SequentialAgent / LoopAgent /
    #    ParallelAgent workflows are treated exactly like any other worker).
    if chosen_route in worker_agents:
        worker = worker_agents[chosen_route]
        print(f"--- Handing off to {worker.name} ---")
        worker_session = await session_service.create_session(
            app_name=worker.name, user_id=user_id
        )
        response = await run_agent_query(worker, query, worker_session, user_id)
        print(f"--- {worker.name} Complete ---")
        return response

    print(f"🚨 Error: Router chose an unknown route: '{chosen_route}'")
    return f"Unknown route: {chosen_route}"
