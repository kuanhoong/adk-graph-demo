"""find_and_quote_agent — SEQUENTIAL workflow (analog of `find_and_navigate_agent`).

Two agents chained via shared state:
    1. supplier_finder_agent  -> writes the chosen supplier name to state['supplier']
    2. quote_agent            -> reads {supplier} and quotes lead time + shipping route

This mirrors the notebook's "find a restaurant, then get directions to it" pattern,
where the first agent's single-line output becomes the second agent's input.
"""

from google.adk.agents import Agent, SequentialAgent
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

# Step 2: read {supplier} from state and quote lead time + route.
quote_agent = Agent(
    name="quote_agent",
    model=MODEL,
    tools=[google_search],
    instruction="""You are a procurement quoting assistant. The buyer wants to purchase from
    this supplier: {supplier}.

    Analyze the user's full original request to find the part/quantity and the
    destination factory/region. Then provide:
      - Typical unit price range for the part
      - Estimated manufacturing + shipping lead time
      - The likely shipping route / incoterms from the supplier to the destination

    Use Google Search for current figures. Return the quote in MARKDOWN.
    """,
)

# The SequentialAgent runs supplier_finder -> quote, in that exact order.
find_and_quote_agent = SequentialAgent(
    name="find_and_quote_agent",
    sub_agents=[supplier_finder_agent, quote_agent],
    description="A workflow that first finds a supplier and then quotes its lead time and shipping route.",
)
