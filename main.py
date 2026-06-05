"""Run the manufacturing procurement multi-agent system.

Usage:
    python main.py                 # run the built-in demo queries
    python main.py "your query"    # run a single custom query

Each demo query is designed to trigger a different orchestration pattern.
"""

import asyncio
import sys

from manufacturing_agent.config import validate_auth
from manufacturing_agent.runner import handle_query

DEMO_QUERIES = [
    # -> sourcing_agent (single specialist)
    "Who are good suppliers for IP67-rated industrial cable glands?",
    # -> compliance_agent (single specialist)
    "What compliance standards do lithium-ion battery packs need to be sold in the EU?",
    # -> find_and_quote_agent (SEQUENTIAL)
    "Find a supplier for M3x10 stainless socket-head screws and then quote the lead "
    "time and shipping route to our factory in Penang, Malaysia.",
    # -> po_optimizer_agent (LOOP)
    "Build a purchase order for 10,000 M3x10 stainless screws under a $350 budget "
    "that must arrive within 20 days.",
    # -> part_evaluator_agent (PARALLEL)
    "Evaluate sourcing an aluminum 6061 die-cast enclosure: I need price, compliance, "
    "and logistics/supply risk.",
]


async def run_demo() -> None:
    for query in DEMO_QUERIES:
        await handle_query(query)


async def run_single(query: str) -> None:
    await handle_query(query)


def main() -> None:
    validate_auth()
    if len(sys.argv) > 1:
        asyncio.run(run_single(" ".join(sys.argv[1:])))
    else:
        asyncio.run(run_demo())


if __name__ == "__main__":
    main()
