"""Manufacturing Supply-Chain & Procurement multi-agent system (Google ADK).

Translated from the ADK "MultiAgents" learning notebook (a trip planner) into a
procurement assistant for a manufacturing company. It preserves the four
orchestration patterns the notebook teaches:

    Router        -> manual router that classifies a procurement request
    Sequential    -> find a supplier, then quote its lead time & route
    Loop          -> iteratively refine a purchase order to hit a budget
    Parallel      -> evaluate a part across price / compliance / logistics

`root_agent` is exported so ADK tooling (`adk web`, `adk run`) can discover the
package. Note: because routing is done manually in Python (see `runner.py`),
`adk web` will only exercise the router itself — run the full app with
`python main.py`.
"""

from .agent import root_agent

__all__ = ["root_agent"]
