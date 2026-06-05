"""sourcing_agent — the single-purpose specialist (analog of `foodie_agent`).

Finds qualified suppliers for a part or material. Used directly for simple
"who can supply X?" queries.
"""

from google.adk.agents import Agent
from google.adk.tools import google_search

from ..config import MODEL

sourcing_agent = Agent(
    name="sourcing_agent",
    model=MODEL,
    tools=[google_search],
    description="Finds qualified suppliers/vendors for a given part, component, or raw material.",
    instruction="""You are an expert procurement sourcing specialist for a manufacturing company.
    Your goal is to find the best qualified suppliers for the part, component, or raw
    material the user asks about.

    For each recommendation, state the supplier's name clearly and why they fit
    (certifications, MOQ, region, specialization). When you name the single best
    supplier, make it bold, e.g.: 'The best supplier for CNC aluminum housings is **Protolabs**.'

    Use Google Search to find current, real vendors.
    """,
)
