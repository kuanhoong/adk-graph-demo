"""Specialist agents and workflow agents for the procurement system."""

from .sourcing import sourcing_agent
from .compliance import compliance_agent
from .general import general_procurement_agent
from .find_and_quote import find_and_quote_agent
from .po_optimizer import po_optimizer_agent
from .part_evaluator import part_evaluator_agent

# The master registry the manual router dispatches into. The keys MUST match the
# option names listed in the router's instruction (see ../prompts.py).
worker_agents = {
    "sourcing_agent": sourcing_agent,
    "compliance_agent": compliance_agent,
    "general_procurement_agent": general_procurement_agent,
    "find_and_quote_agent": find_and_quote_agent,      # Sequential
    "po_optimizer_agent": po_optimizer_agent,          # Loop
    "part_evaluator_agent": part_evaluator_agent,      # Parallel
}

__all__ = [
    "sourcing_agent",
    "compliance_agent",
    "general_procurement_agent",
    "find_and_quote_agent",
    "po_optimizer_agent",
    "part_evaluator_agent",
    "worker_agents",
]
