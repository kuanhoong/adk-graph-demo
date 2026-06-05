"""part_evaluator_agent — PARALLEL workflow (analog of `parallel_planner_agent`).

Three independent investigations run concurrently for a single part, then a
synthesis agent combines them into one supplier-evaluation brief:

    parallel_research (ParallelAgent):
        price_agent      -> state['price_result']
        compliance_check -> state['compliance_result']
        logistics_agent  -> state['logistics_result']
    synthesis_agent      -> merges the three into a bulleted brief

This mirrors the notebook's "find a museum AND a concert AND a restaurant, then
summarize" pattern.
"""

from google.adk.agents import Agent, ParallelAgent, SequentialAgent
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
    output_key="price_result",
)

# Parallel branch 2: compliance / standards.
compliance_check_agent = Agent(
    name="compliance_check_agent",
    model=MODEL,
    tools=[google_search],
    instruction="""You are a compliance analyst. For the part in the user's request, list the
    key standards/regulations it must meet (ISO, RoHS, REACH, UL, CE, etc.) and the
    documentation a supplier must provide. Output a concise 2-3 sentence summary.""",
    output_key="compliance_result",
)

# Parallel branch 3: logistics / supply risk.
logistics_agent = Agent(
    name="logistics_agent",
    model=MODEL,
    tools=[google_search],
    instruction="""You are a logistics and supply-risk analyst. For the part in the user's
    request, assess typical lead times, common sourcing regions, and the main supply
    risks (geopolitical, single-source, shipping). Output a concise 2-3 sentence summary.""",
    output_key="logistics_result",
)

# Run all three at once.
parallel_research_agent = ParallelAgent(
    name="parallel_research_agent",
    sub_agents=[price_agent, compliance_check_agent, logistics_agent],
)

# Combine the three parallel results into a single brief.
synthesis_agent = Agent(
    name="synthesis_agent",
    model=MODEL,
    instruction="""You are a procurement lead. Combine the research below into a single,
    clear supplier-evaluation brief for the part, as a bulleted MARKDOWN summary with a
    one-line recommendation at the end.

    - Price & cost drivers: {price_result}
    - Compliance & standards: {compliance_result}
    - Logistics & supply risk: {logistics_result}
    """,
)

# Parallel research, then synthesis.
part_evaluator_agent = SequentialAgent(
    name="part_evaluator_agent",
    sub_agents=[parallel_research_agent, synthesis_agent],
    description="A workflow that evaluates a part across price, compliance, and logistics in parallel, then synthesizes a brief.",
)
