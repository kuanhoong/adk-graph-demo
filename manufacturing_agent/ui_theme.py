"""Industrial control-room / blueprint-terminal theme for the Streamlit demo.

Aesthetic direction: a factory-floor SCADA / HMI panel. Deep graphite base with a
blueprint grid, safety-amber primary, and four "signal" colors that encode the
agent families (specialist / sequential / loop / parallel) so the orchestration
pattern is legible at a glance. Typography pairs Chakra Petch (mechanical display)
with IBM Plex Mono (engineering body). Squared corners, corner brackets, status
LEDs — no rounded-AI softness.
"""

# Signal color per agent family. Doubles as information: you can SEE which
# workflow a firing agent belongs to by its channel color.
FAMILY_COLOR = {
    "specialist": "#3ad6dd",   # cyan
    "sequential": "#5ce08f",   # green
    "loop": "#ff9d2e",         # amber
    "parallel": "#b98cf2",     # violet
    "router": "#ff8c1a",       # safety amber
    "system": "#7d8aa3",       # muted
}

# Map each concrete agent to its family color.
AGENT_FAMILY = {
    "router_agent": "router",
    "sourcing_agent": "specialist",
    "compliance_agent": "specialist",
    "general_procurement_agent": "specialist",
    "supplier_finder_agent": "sequential",
    "quote_agent": "sequential",
    "po_planner_agent": "loop",
    "cost_critic_agent": "loop",
    "po_refiner_agent": "loop",
    "price_agent": "parallel",
    "compliance_check_agent": "parallel",
    "logistics_agent": "parallel",
    "synthesis_agent": "parallel",
    # Deterministic graph nodes (ADK 2 Workflow function/join nodes).
    "capture_request": "system",
    "route_dispatch": "router",
    "check_po_approval": "loop",
    "finalize_po": "loop",
    "part_research_join": "parallel",
    "procurement_workflow": "system",
}

# Friendly role line shown under each agent name in the telemetry feed.
AGENT_ROLE = {
    "supplier_finder_agent": "locate supplier",
    "quote_agent": "quote lead time + route",
    "po_planner_agent": "propose purchase order",
    "cost_critic_agent": "critique vs budget",
    "po_refiner_agent": "refine purchase order",
    "check_po_approval": "loop control (graph node)",
    "finalize_po": "format approved PO (graph node)",
    "part_research_join": "fan-in barrier (graph node)",
    "price_agent": "price & cost drivers",
    "compliance_check_agent": "standards & compliance",
    "logistics_agent": "logistics & supply risk",
    "synthesis_agent": "synthesize brief",
    "sourcing_agent": "find suppliers",
    "compliance_agent": "standards lookup",
    "general_procurement_agent": "general procurement",
}

# Pattern label -> family key, for the router relay panel.
PATTERN_FAMILY = {
    "Specialist": "specialist",
    "Sequential branch": "sequential",
    "Loop branch": "loop",
    "Parallel branch": "parallel",
    "Unknown": "system",
}


def agent_color(agent: str) -> str:
    return FAMILY_COLOR[AGENT_FAMILY.get(agent, "system")]


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap');

:root {
  --bg:    #0b0e14;
  --bg2:   #0e121b;
  --panel: #141925;
  --panel2:#1a2030;
  --line:  rgba(120,140,180,0.14);
  --line2: rgba(120,140,180,0.28);
  --ink:   #d7e0ee;
  --muted: #7d8aa3;
  --amber: #ff8c1a;
  --amber-soft: rgba(255,140,26,0.14);
  --cyan:  #3ad6dd;
  --green: #5ce08f;
  --violet:#b98cf2;
  --red:   #ff5d5d;
}

/* ---------- base + blueprint grid ---------- */
.stApp {
  background-color: var(--bg);
  background-image:
    radial-gradient(1200px 600px at 80% -10%, rgba(255,140,26,0.10), transparent 60%),
    radial-gradient(900px 500px at -10% 0%, rgba(58,214,221,0.07), transparent 55%),
    linear-gradient(var(--line) 1px, transparent 1px),
    linear-gradient(90deg, var(--line) 1px, transparent 1px);
  background-size: auto, auto, 30px 30px, 30px 30px;
  color: var(--ink);
}
html, body, [class*="css"], .stMarkdown, p, li, span, label, div {
  font-family: 'IBM Plex Mono', ui-monospace, monospace;
}
h1, h2, h3, h4 {
  font-family: 'Chakra Petch', sans-serif !important;
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
a { color: var(--cyan); }

/* tighten default top padding */
.block-container { padding-top: 2.2rem; max-width: 920px; }

/* ---------- hero ---------- */
.hero {
  position: relative;
  border: 1px solid var(--line2);
  background:
    linear-gradient(180deg, rgba(255,140,26,0.06), transparent 70%),
    var(--panel);
  padding: 22px 26px 20px;
  margin-bottom: 18px;
}
.hero::before, .hero::after {
  content: ""; position: absolute; width: 12px; height: 12px;
  border-color: var(--amber); border-style: solid;
}
.hero::before { top: -1px; left: -1px; border-width: 2px 0 0 2px; }
.hero::after  { bottom: -1px; right: -1px; border-width: 0 2px 2px 0; }
.hero .kicker {
  color: var(--amber); font-size: 11px; letter-spacing: 0.42em;
  text-transform: uppercase; margin-bottom: 8px;
}
.hero h1 {
  font-size: 30px; line-height: 1.05; margin: 0 0 8px; color: var(--ink);
}
.hero h1 .accent { color: var(--amber); }
.hero .sub { color: var(--muted); font-size: 13px; max-width: 60ch; }
.hero .rule { height: 1px; background: var(--line2); margin: 14px 0 12px; }
.hero .statusbar {
  display:flex; gap: 22px; flex-wrap: wrap; font-size: 11px;
  letter-spacing: 0.12em; text-transform: uppercase; color: var(--muted);
}
.hero .statusbar b { color: var(--ink); font-weight: 500; }
.led {
  display:inline-block; width:7px; height:7px; border-radius:50%;
  background: var(--green); box-shadow: 0 0 8px var(--green); margin-right:7px;
  animation: pulse 1.8s ease-in-out infinite;
}
@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.35} }

/* ---------- router relay panel ---------- */
.relay {
  border: 1px solid var(--line2);
  border-left: 3px solid var(--amber);
  background: linear-gradient(90deg, var(--amber-soft), transparent 60%), var(--panel);
  padding: 12px 16px; margin: 6px 0 16px;
  display: flex; align-items: center; gap: 14px; flex-wrap: wrap;
}
.relay .tag {
  font-size: 10px; letter-spacing: 0.3em; text-transform: uppercase; color: var(--muted);
}
.relay .route {
  font-family:'Chakra Petch',sans-serif; font-weight:600; font-size: 16px;
  text-transform: uppercase; letter-spacing: 0.05em;
}
.signal {
  margin-left: auto; font-size: 11px; letter-spacing: 0.18em; text-transform: uppercase;
  padding: 4px 12px; border: 1px solid currentColor; font-weight: 600;
}

/* ---------- agent telemetry cards (st.chat_message) ---------- */
[data-testid="stChatMessage"] {
  background: var(--panel) !important;
  border: 1px solid var(--line) !important;
  border-radius: 0 !important;
  padding: 12px 16px !important;
  margin-bottom: 10px !important;
  box-shadow: none !important;
}
[data-testid="stChatMessageAvatar"],
[data-testid="stChatMessage"] img {
  border-radius: 0 !important;
  background: var(--panel2) !important;
  border: 1px solid var(--line2) !important;
}
.agent-tag {
  font-family:'Chakra Petch',sans-serif; font-weight:600; font-size: 13px;
  text-transform: uppercase; letter-spacing: 0.06em;
  display:flex; align-items:center; gap: 8px; margin-bottom: 2px;
}
.agent-tag .bar { width: 3px; height: 14px; display:inline-block; }
.agent-role {
  color: var(--muted); font-size: 10.5px; letter-spacing: 0.16em;
  text-transform: uppercase; margin: 0 0 8px 11px;
}
.tool-line {
  font-size: 12px; color: var(--amber); letter-spacing: 0.04em;
  border-left: 2px solid var(--amber); padding-left: 10px; margin-top: 4px;
}

/* ---------- final output panel ---------- */
.output-head {
  display:flex; align-items:center; gap:10px;
  border: 1px solid var(--green);
  border-bottom: none;
  background: rgba(92,224,143,0.08);
  padding: 10px 16px; margin-top: 18px;
  font-family:'Chakra Petch',sans-serif; font-weight:600;
  text-transform: uppercase; letter-spacing: 0.18em; font-size: 13px; color: var(--green);
}
.output-body {
  border: 1px solid var(--green); border-top: 1px dashed rgba(92,224,143,0.4);
  background: var(--panel); padding: 4px 18px 2px;
}

/* ---------- widgets ---------- */
.stButton button, .stDownloadButton button {
  border-radius: 0 !important;
  border: 1px solid var(--line2) !important;
  background: var(--panel) !important;
  color: var(--ink) !important;
  font-family: 'IBM Plex Mono', monospace !important;
  font-size: 12px !important; letter-spacing: 0.06em;
  text-transform: uppercase; text-align: left;
  transition: all 0.15s ease;
}
.stButton button:hover, .stDownloadButton button:hover {
  border-color: var(--amber) !important;
  color: var(--amber) !important;
  background: var(--amber-soft) !important;
  transform: translateX(2px);
}
.stButton button[kind="primary"] {
  border-color: var(--amber) !important;
  background: var(--amber) !important;
  color: #0b0e14 !important; font-weight: 600 !important;
}
.stButton button[kind="primary"]:hover {
  background: #ffa44d !important; transform: none;
}
.stTextArea textarea {
  border-radius: 0 !important;
  background: var(--bg2) !important;
  border: 1px solid var(--line2) !important;
  color: var(--ink) !important;
  font-family: 'IBM Plex Mono', monospace !important;
}
.stTextArea textarea:focus {
  border-color: var(--amber) !important;
  box-shadow: 0 0 0 1px var(--amber) !important;
}
/* code blocks */
.stCode, pre, code { border-radius: 0 !important; }

/* ---------- sidebar ---------- */
section[data-testid="stSidebar"] {
  background: var(--bg2);
  border-right: 1px solid var(--line2);
}
section[data-testid="stSidebar"] h2 {
  font-size: 14px; color: var(--amber);
}
.legend-item {
  display:flex; align-items:center; gap:10px; padding: 7px 0;
  font-size: 11.5px; letter-spacing: 0.06em; color: var(--ink);
  border-bottom: 1px dashed var(--line);
}
.legend-item .chip {
  width: 22px; height: 10px; flex: none;
}
.legend-item .lbl { text-transform: uppercase; font-weight: 600; }
.legend-item .desc { color: var(--muted); margin-left: auto; font-size: 10.5px; }

/* hide Streamlit chrome for a cleaner demo */
#MainMenu, footer, [data-testid="stToolbar"] { visibility: hidden; }
</style>
"""
