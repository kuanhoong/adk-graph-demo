"""Part evaluator — the PARALLEL pattern, now expressed as fan-out + join.

v1 wrapped the three researchers in a `ParallelAgent` inside a
`SequentialAgent`. In the ADK 2 graph the routing map fans out to all three
at once and a `JoinNode` gathers their outputs for the synthesizer:

    route_dispatch --'part_evaluator_agent'--> (price | compliance | logistics)
                                                -> part_research_join -> synthesis_agent

The join hands `synthesis_agent` a JSON object keyed by researcher name — the
research flows through the graph itself, no shared-state keys needed.
"""

from google.adk.agents import Agent
from google.adk.tools import google_search

from ..config import MODEL

# Parallel branch 1: pricing / market cost.
price_agent = Agent(
    name="price_agent",
    model=MODEL,
    tools=[google_search],
    instruction="""You are a cost analyst. For the part in the user's request, find the
    current market price range and the main cost drivers. Output a concise 2-3 sentence
    summary.""",
)

# Parallel branch 2: compliance / standards.
compliance_check_agent = Agent(
    name="compliance_check_agent",
    model=MODEL,
    tools=[google_search],
    instruction="""You are a compliance analyst. For the part in the user's request, list the
    key standards/regulations it must meet (ISO, RoHS, REACH, UL, CE, etc.) and the
    documentation a supplier must provide. Output a concise 2-3 sentence summary.""",
)

# Parallel branch 3: logistics / supply risk.
logistics_agent = Agent(
    name="logistics_agent",
    model=MODEL,
    tools=[google_search],
    instruction="""You are a logistics and supply-risk analyst. For the part in the user's
    request, assess typical lead times, common sourcing regions, and the main supply
    risks (geopolitical, single-source, shipping). Output a concise 2-3 sentence summary.""",
)

# Combine the three joined research results into a single brief. The join
# node delivers them as a JSON object in this agent's input message.
synthesis_agent = Agent(
    name="synthesis_agent",
    model=MODEL,
    instruction="""You are a procurement lead. Your input message is a JSON object with the
    research results from three analysts:
      - "price_agent": price & cost drivers
      - "compliance_check_agent": compliance & standards
      - "logistics_agent": logistics & supply risk

    The buyer's original request was: "{original_request}"

    Combine the research into a single, clear supplier-evaluation brief for the part,
    as a bulleted MARKDOWN summary with a one-line recommendation at the end.
    """,
)
