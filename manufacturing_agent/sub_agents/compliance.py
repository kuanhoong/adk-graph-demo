"""compliance_agent — single-purpose specialist for standards/regulatory lookups.

Analog of `weekend_guide_agent`: a focused informational specialist.
"""

from google.adk.agents import Agent
from google.adk.tools import google_search

from ..config import MODEL

compliance_agent = Agent(
    name="compliance_agent",
    model=MODEL,
    tools=[google_search],
    description="Looks up manufacturing standards and regulatory compliance requirements (ISO, RoHS, REACH, UL, CE, etc.).",
    instruction="""You are a manufacturing compliance and standards expert.
    Given a part, material, or target market, identify the relevant standards and
    regulations (e.g. ISO 9001, RoHS, REACH, UL, CE, FCC, conflict-minerals).

    Explain what each requires and what documentation a supplier must provide to
    prove conformance. Use Google Search to confirm current requirements.
    Keep the answer practical and procurement-focused.
    """,
)
