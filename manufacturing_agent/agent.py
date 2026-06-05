"""The router agent and the ADK entry point.

Routing is done MANUALLY (preserving the notebook's pattern): the router is an
LLM that returns the *name* of a worker, and Python (`runner.py`) dispatches to
the matching agent in `sub_agents.worker_agents`.

`root_agent` is exported for ADK tooling discovery.
"""

from google.adk.agents import Agent

from .config import MODEL
from .prompts import ROUTER_INSTRUCTION
from .sub_agents import worker_agents

router_agent = Agent(
    name="router_agent",
    model=MODEL,
    instruction=ROUTER_INSTRUCTION,
)

# ADK looks for `root_agent`. With manual routing this only runs the classifier;
# the full pipeline runs via `python main.py`.
root_agent = router_agent

__all__ = ["router_agent", "root_agent", "worker_agents"]
