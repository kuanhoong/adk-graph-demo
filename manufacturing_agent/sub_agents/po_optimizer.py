"""PO optimizer — the LOOP pattern, now expressed as a routed cycle.

v1 wrapped critic + refiner in a `LoopAgent` and broke out with an
`exit_loop` tool. In the ADK 2 graph the loop is a cycle of edges with a
deterministic control node (`nodes.check_po_approval`) deciding each round:

    po_planner_agent -> cost_critic_agent -> check_po_approval
        --'refine'-->   po_refiner_agent  -> cost_critic_agent   (cycle)
        --'approved'--> finalize_po                              (exit)

State carries the working documents: {current_po}, {criticism}, and the
buyer's {original_request}.
"""

from google.adk.agents import Agent
from google.adk.tools import google_search

from ..config import MODEL
from ..prompts import COMPLETION_PHRASE

# Agent 1: propose an initial purchase order.
po_planner_agent = Agent(
    name="po_planner_agent",
    model=MODEL,
    tools=[google_search],
    instruction="""You are a procurement planner. Based on the user's request (part,
    quantity, target unit price or budget, and deadline), propose a single purchase
    order. Output a compact one-line PO, like:
    'Supplier: Misumi, Part: M3x10 socket screws, Qty: 10000, Unit: $0.04, Total: $400, Lead time: 21 days'.
    Use Google Search to ground prices and lead times in reality.
    """,
    output_key="current_po",
)

# Agent 2 (in cycle): critique the PO against the constraint.
cost_critic_agent = Agent(
    name="cost_critic_agent",
    model=MODEL,
    tools=[google_search],
    instruction=f"""You are a procurement cost controller. Critique the current purchase order
    against the buyer's constraints (budget AND deadline stated in the original request).

    Original request: "{{original_request}}"
    Current PO: {{current_po}}

    Use your tools to sanity-check whether the price and lead time are achievable.
    IF the PO exceeds the budget OR misses the deadline, give a specific critique,
    e.g.: 'Total is over budget. Find a supplier with a lower unit price or negotiate volume discount.'
    ELSE, respond with the exact phrase: '{COMPLETION_PHRASE}'
    """,
    output_key="criticism",
)

# Agent 3 (in cycle): refine the PO. Exiting the loop is no longer this
# agent's job — the `check_po_approval` node routes out before it runs.
po_refiner_agent = Agent(
    name="po_refiner_agent",
    model=MODEL,
    tools=[google_search],
    instruction="""You are a procurement planner refining a purchase order based on a critique.

    Original request: "{original_request}"
    Current PO: {current_po}
    Critique: {criticism}

    Produce a NEW one-line purchase order that addresses the critique (cheaper
    supplier, renegotiated price, faster shipping, etc.). Output only the new PO line,
    in the same format as before.
    """,
    output_key="current_po",
)
