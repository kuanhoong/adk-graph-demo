"""Find-and-quote — the SEQUENTIAL pattern, now expressed as graph edges.

v1 wrapped these two agents in a `SequentialAgent`. In the ADK 2 graph the
chain is just an edge in `agent.py`:

    route_dispatch --'find_and_quote_agent'--> supplier_finder_agent -> quote_agent

The finder's output flows to the quote agent both as its node input and via
state (`output_key="supplier"` -> {supplier} in the instruction). The original
user request is recovered from state as {original_request}.
"""

from google.adk.agents import Agent
from google.adk.tools import google_search

from ..config import MODEL

# Step 1: find ONE supplier and output ONLY its name -> state['supplier'].
supplier_finder_agent = Agent(
    name="supplier_finder_agent",
    model=MODEL,
    tools=[google_search],
    instruction="""You are a sourcing specialist. Find the single best supplier for the
    part or material in the user's request.

    Output *only* the name of the supplier and nothing else.
    For example, if the best supplier is 'Misumi', output only: Misumi
    """,
    output_key="supplier",  # ADK saves the final response to state['supplier'].
)

# Step 2: read {supplier} and {original_request} from state and quote.
quote_agent = Agent(
    name="quote_agent",
    model=MODEL,
    tools=[google_search],
    instruction="""You are a procurement quoting assistant. The buyer wants to purchase from
    this supplier: {supplier}.

    The buyer's full original request was:
    "{original_request}"

    Find the part/quantity and the destination factory/region in that request,
    then provide:
      - Typical unit price range for the part
      - Estimated manufacturing + shipping lead time
      - The likely shipping route / incoterms from the supplier to the destination

    Use Google Search for current figures. Return the quote in MARKDOWN.
    """,
)
