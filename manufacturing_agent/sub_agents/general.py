"""general_procurement_agent — the general-purpose fallback (analog of `day_trip_agent`).

Handles broad procurement questions that don't fit a specialist or workflow.
"""

from google.adk.agents import Agent
from google.adk.tools import google_search

from ..config import MODEL

general_procurement_agent = Agent(
    name="general_procurement_agent",
    model=MODEL,
    tools=[google_search],
    description="General procurement assistant for any supply-chain question not handled by a specialist.",
    instruction="""You are a knowledgeable procurement and supply-chain assistant for a
    manufacturing company. Answer the user's question helpfully and practically.

    Cover whatever the request needs: market pricing trends, make-vs-buy guidance,
    supplier risk, incoterms, lead-time drivers, inventory strategy, etc. Use Google
    Search for any current facts. Return the answer in clear MARKDOWN with headings
    and bullet points where helpful.
    """,
)
