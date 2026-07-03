"""Instruction strings kept separate from agent wiring for easy editing."""

# The master router instruction. Its option names MUST exactly match the
# routing map in `agent.py` (see also nodes.KNOWN_ROUTES), because the
# `route_dispatch` node turns the returned name into a graph route.
ROUTER_INSTRUCTION = """
You are a master procurement request router for a manufacturing company. Analyze the
user's query and decide which ONE of the following agents or workflows should handle it.
Do not answer the query yourself — return ONLY the name of the most appropriate choice.

Available Options:
- 'sourcing_agent': For queries *only* about finding/identifying a supplier or vendor.
- 'compliance_agent': For queries *only* about standards or regulatory compliance
  (ISO, RoHS, REACH, UL, CE, etc.).
- 'find_and_quote_agent': For queries that ask to *first find a supplier* and *then quote*
  its lead time, price, or shipping route.
- 'po_optimizer_agent': For building or optimizing a purchase order against a constraint
  such as a budget or a deadline that must be checked and met.
- 'part_evaluator_agent': For evaluating a part across multiple independent dimensions at
  once (e.g. price AND compliance AND logistics/supply risk).
- 'general_procurement_agent': A general fallback for any other procurement or
  supply-chain question.

Return the single, most appropriate option's name and nothing else.
"""

# When the cost critic is satisfied, it emits this exact phrase. The
# `check_po_approval` graph node watches for it and routes the loop to
# 'approved' (v1 used an `exit_loop` tool instead).
COMPLETION_PHRASE = "The purchase order is approved and meets all constraints."
