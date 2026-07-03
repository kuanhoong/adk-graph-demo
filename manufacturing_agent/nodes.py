"""Deterministic graph nodes — the code half of the ADK 2 graph.

The Workflow graph mixes LLM agent nodes with these plain Python function
nodes (auto-wrapped as ``FunctionNode``) and one ``JoinNode``:

    capture_request     stash the raw user request in state for later prompts
    route_dispatch      turn the router LLM's reply into a graph route
    check_po_approval   loop control: keep refining or exit the PO loop
    finalize_po         terminal node that formats the approved PO
    part_research_join  fan-in barrier for the three parallel researchers

Routing, loop control, and fan-in that v1 delegated to wrapper agents
(SequentialAgent / LoopAgent / ParallelAgent + an ``exit_loop`` tool) are now
ordinary code emitting ``Event(route=...)``.
"""

from google.adk.agents import Context
from google.adk.events.event import Event
from google.adk.workflow import JoinNode

from .prompts import COMPLETION_PHRASE

# Route names the router LLM may return. These MUST match the option names in
# prompts.ROUTER_INSTRUCTION and the routing map in agent.py.
KNOWN_ROUTES = (
    "sourcing_agent",
    "compliance_agent",
    "find_and_quote_agent",
    "po_optimizer_agent",
    "part_evaluator_agent",
    "general_procurement_agent",
)

# Loop guard, mirroring v1's LoopAgent(max_iterations=3).
MAX_REFINEMENT_ROUNDS = 3


def capture_request(ctx: Context, node_input: str) -> str:
    """Store the original user request in state and pass it to the router.

    Downstream agent instructions reference it as {original_request}.
    """
    ctx.state["original_request"] = node_input
    return node_input


def route_dispatch(ctx: Context, node_input: str) -> Event:
    """Convert the router LLM's reply into a graph route.

    The chosen worker receives the ORIGINAL request (not the router's reply)
    as its input. Unrecognised replies fall through to the DEFAULT_ROUTE edge
    (general_procurement_agent).
    """
    reply = node_input.strip().strip("'\"`").strip()
    route = next((name for name in KNOWN_ROUTES if name in reply), reply)
    print(f"🚦 Router selected route: '{route}'")
    return Event(route=route, output=ctx.state["original_request"])


def check_po_approval(ctx: Context, node_input: str) -> Event:
    """Loop control for the PO refinement cycle.

    Reads the cost critic's verdict: if it contains the completion phrase (or
    the round budget is spent) route to 'approved', otherwise route back to
    the refiner with the criticism as input.
    """
    rounds = ctx.state.get("po_rounds", 0)
    if COMPLETION_PHRASE in node_input:
        return Event(route="approved", output=node_input)
    if rounds >= MAX_REFINEMENT_ROUNDS:
        print(f"  [Loop] round budget spent ({rounds}); accepting current PO")
        return Event(route="approved", output=node_input)
    ctx.state["po_rounds"] = rounds + 1
    print(f"  [Loop] refinement round {rounds + 1}")
    return Event(route="refine", output=node_input)


def finalize_po(ctx: Context, node_input: str) -> str:
    """Terminal node: format the approved purchase order as the final brief."""
    rounds = ctx.state.get("po_rounds", 0)
    approved = COMPLETION_PHRASE in node_input
    verdict = (
        "Approved by the cost critic."
        if approved
        else f"Best candidate after {rounds} refinement round(s) — review open critique below."
    )
    lines = [
        "## Purchase Order Recommendation",
        "",
        f"**{ctx.state.get('current_po', 'No purchase order was produced.')}**",
        "",
        f"- Status: {verdict}",
        f"- Refinement rounds used: {rounds} (max {MAX_REFINEMENT_ROUNDS})",
    ]
    if not approved:
        lines += ["", f"> Outstanding critique: {node_input}"]
    return "\n".join(lines)


# Fan-in barrier: waits for all three parallel researchers, then hands the
# synthesis agent a dict of {node_name: research summary}.
part_research_join = JoinNode(
    name="part_research_join",
    description="Waits for price, compliance, and logistics research to finish.",
)
