"""The procurement graph — the ADK 2 entry point.

v1 routed MANUALLY: an LLM router returned a worker name and Python code in
`runner.py` dispatched to one of six standalone agents/workflow-agents, each
run by its own Runner.

v2 expresses the whole system as ONE `google.adk.workflow.Workflow` graph.
The router is just a node; its choice becomes a graph route, and the three
orchestration patterns are edge shapes instead of wrapper agents:

                        START
                          |
                   capture_request            (fn: stash original request)
                          |
                     router_agent             (LLM: pick a route name)
                          |
                    route_dispatch            (fn: emit Event(route=...))
       ___________________|_____________________________________
      |            |             |               |               \\
  sourcing    compliance   supplier_finder   po_planner    (price | compliance_check | logistics)
                                 |               |                       |
                             quote_agent    cost_critic <——.      part_research_join
                                                 |          |            |
                                          check_po_approval |     synthesis_agent
                                            | 'refine'      |
                                            | 'approved'  po_refiner
                                         finalize_po

`root_agent` is exported for ADK tooling discovery (`adk web`, `adk run`).
"""

from google.adk.agents import Agent
from google.adk.workflow import DEFAULT_ROUTE, Workflow

from .config import MODEL
from .nodes import (
    capture_request,
    check_po_approval,
    finalize_po,
    part_research_join,
    route_dispatch,
)
from .prompts import ROUTER_INSTRUCTION
from .sub_agents import (
    compliance_agent,
    compliance_check_agent,
    cost_critic_agent,
    general_procurement_agent,
    logistics_agent,
    po_planner_agent,
    po_refiner_agent,
    price_agent,
    quote_agent,
    sourcing_agent,
    supplier_finder_agent,
    synthesis_agent,
)

router_agent = Agent(
    name="router_agent",
    model=MODEL,
    instruction=ROUTER_INSTRUCTION,
)

root_agent = Workflow(
    name="procurement_workflow",
    description=(
        "Graph workflow that routes a procurement request to a specialist "
        "agent, a sequential find-and-quote chain, a PO refinement loop, or "
        "a parallel part evaluation."
    ),
    edges=[
        # Ingest -> classify -> dispatch.
        ("START", capture_request, router_agent, route_dispatch),
        # The router's answer becomes the graph route. Each worker receives
        # the ORIGINAL user request as its input.
        (
            route_dispatch,
            {
                # Specialists (terminal nodes).
                "sourcing_agent": sourcing_agent,
                "compliance_agent": compliance_agent,
                # Sequential: find a supplier, then quote it.
                "find_and_quote_agent": supplier_finder_agent,
                # Loop: propose a PO, then critique/refine until approved.
                "po_optimizer_agent": po_planner_agent,
                # Parallel: fan out three researchers at once.
                "part_evaluator_agent": (
                    price_agent,
                    compliance_check_agent,
                    logistics_agent,
                ),
                # Anything unrecognised falls through to the generalist.
                DEFAULT_ROUTE: general_procurement_agent,
            },
        ),
        # SEQUENTIAL chain.
        (supplier_finder_agent, quote_agent),
        # LOOP cycle. `check_po_approval` routes 'refine' back around the
        # cycle and 'approved' out of it (replacing v1's exit_loop tool).
        (po_planner_agent, cost_critic_agent, check_po_approval),
        (
            check_po_approval,
            {"refine": po_refiner_agent, "approved": finalize_po},
        ),
        (po_refiner_agent, cost_critic_agent),
        # PARALLEL fan-in: all three researchers -> join -> synthesis.
        (
            (price_agent, compliance_check_agent, logistics_agent),
            part_research_join,
            synthesis_agent,
        ),
    ],
)

__all__ = ["router_agent", "root_agent"]
