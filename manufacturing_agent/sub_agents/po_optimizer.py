"""po_optimizer_agent — LOOP workflow (analog of `iterative_planner_agent`).

A purchase order is proposed, then critiqued against a cost/lead-time constraint
and refined until it passes (or max_iterations is hit):

    po_planner_agent           -> proposes an initial PO  -> state['current_po']
    refinement_loop (LoopAgent):
        cost_critic_agent      -> critiques vs constraint -> state['criticism']
        po_refiner_agent       -> fixes the PO, or calls exit_loop when approved

This mirrors the notebook's "plan a trip, check travel time, re-plan" loop, but
the constraint here is a budget / lead-time target instead of travel time.
"""

from google.adk.agents import Agent, LoopAgent, SequentialAgent
from google.adk.tools import google_search

from ..config import MODEL
from ..tools import COMPLETION_PHRASE, exit_loop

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

# Agent 2 (in loop): critique the PO against the constraint.
cost_critic_agent = Agent(
    name="cost_critic_agent",
    model=MODEL,
    tools=[google_search],
    instruction=f"""You are a procurement cost controller. Critique the current purchase order
    against the buyer's constraints (budget AND deadline stated in the original request).

    Current PO: {{current_po}}

    Use your tools to sanity-check whether the price and lead time are achievable.
    IF the PO exceeds the budget OR misses the deadline, give a specific critique,
    e.g.: 'Total is over budget. Find a supplier with a lower unit price or negotiate volume discount.'
    ELSE, respond with the exact phrase: '{COMPLETION_PHRASE}'
    """,
    output_key="criticism",
)

# Agent 3 (in loop): refine the PO, or exit when approved.
po_refiner_agent = Agent(
    name="po_refiner_agent",
    model=MODEL,
    tools=[google_search, exit_loop],
    instruction=f"""You are a procurement planner refining a purchase order based on a critique.

    Critique: {{criticism}}

    IF the critique is exactly '{COMPLETION_PHRASE}', you MUST call the 'exit_loop' tool.
    ELSE, produce a NEW one-line purchase order that addresses the critique (cheaper
    supplier, renegotiated price, faster shipping, etc.). Output only the new PO line,
    in the same format as before.
    """,
    output_key="current_po",
)

# The LoopAgent runs critic -> refiner repeatedly, up to 3 times.
refinement_loop = LoopAgent(
    name="refinement_loop",
    sub_agents=[cost_critic_agent, po_refiner_agent],
    max_iterations=3,
)

# The SequentialAgent: plan once, then iterate.
po_optimizer_agent = SequentialAgent(
    name="po_optimizer_agent",
    sub_agents=[po_planner_agent, refinement_loop],
    description="A workflow that iteratively proposes and refines a purchase order to meet a budget and deadline.",
)
