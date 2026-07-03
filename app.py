"""Streamlit demo UI for the manufacturing procurement multi-agent system.

Run it with:
    streamlit run app.py

You type a procurement request, the ADK 2 graph routes it down the right branch,
and you watch each node (and tool call) fire in real time. The interface is styled
as an industrial control-room / SCADA-HMI panel (see manufacturing_agent/ui_theme.py),
with each node color-coded by its orchestration family so the Sequential / Loop /
Parallel branch shapes are legible at a glance. The final brief can be downloaded
as a formatted PDF.
"""

import asyncio
import html
import re
from datetime import datetime

import streamlit as st

from manufacturing_agent.config import MODEL, validate_auth
from manufacturing_agent.report import build_report_pdf, extract_subject
from manufacturing_agent.streaming import stream_query
from manufacturing_agent.ui_theme import (
    AGENT_ROLE,
    CSS,
    FAMILY_COLOR,
    PATTERN_FAMILY,
    agent_color,
)

AVATARS = {
    "router_agent": "🚦",
    "sourcing_agent": "🔍",
    "supplier_finder_agent": "🔍",
    "quote_agent": "💲",
    "compliance_agent": "📋",
    "compliance_check_agent": "📋",
    "general_procurement_agent": "💬",
    "po_planner_agent": "📝",
    "cost_critic_agent": "🧐",
    "po_refiner_agent": "♻️",
    "price_agent": "💲",
    "logistics_agent": "🚚",
    "synthesis_agent": "🧩",
    "route_dispatch": "🚦",
    "check_po_approval": "🔀",
    "finalize_po": "✅",
    "part_research_join": "🪢",
}

EXAMPLES = {
    "01 · Sourcing — specialist": "Who are good suppliers for IP67-rated industrial cable glands?",
    "02 · Compliance — specialist": "What compliance standards do lithium-ion battery packs need to be sold in the EU?",
    "03 · Find + quote — sequential": (
        "Find a supplier for M3x10 stainless socket-head screws and then quote the "
        "lead time and shipping route to our factory in Penang, Malaysia."
    ),
    "04 · Optimize PO — loop": (
        "Build a purchase order for 10,000 M3x10 stainless screws under a $350 budget "
        "that must arrive within 20 days."
    ),
    "05 · Evaluate part — parallel": (
        "Evaluate sourcing an aluminum 6061 die-cast enclosure: I need price, "
        "compliance, and logistics/supply risk."
    ),
}

LEGEND = [
    ("specialist", "Specialist", "one agent"),
    ("sequential", "Sequential", "supplier → quote"),
    ("loop", "Loop", "propose → critique → refine"),
    ("parallel", "Parallel", "price ∥ compliance ∥ logistics"),
]


# --------------------------------------------------------------------------- #
#  Rendering
# --------------------------------------------------------------------------- #
def hero() -> None:
    st.markdown(
        f"""
        <div class="hero">
          <div class="kicker">Procurement · Multi-Agent Control</div>
          <h1>Manufacturing <span class="accent">Supply&nbsp;Chain</span> Agents</h1>
          <div class="sub">One ADK&nbsp;2 graph workflow routes each request to specialist
          agents and down Sequential, Loop, and Parallel branches. Submit a request and
          watch the graph nodes fire in real time.</div>
          <div class="rule"></div>
          <div class="statusbar">
            <span><span class="led"></span>System Online</span>
            <span>Model&nbsp; <b>{html.escape(MODEL)}</b></span>
            <span>Orchestration&nbsp; <b>ADK&nbsp;2 Graph</b></span>
            <span>Branches&nbsp; <b>Seq · Loop · Parallel</b></span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def agent_header(agent: str) -> None:
    color = agent_color(agent)
    role = AGENT_ROLE.get(agent, "")
    st.markdown(
        f"""<div class="agent-tag"><span class="bar" style="background:{color}"></span>
        <span style="color:{color}">{html.escape(agent)}</span></div>
        <div class="agent-role">{html.escape(role)}</div>""",
        unsafe_allow_html=True,
    )


def render_item(item: dict) -> None:
    """Draw a single stream item. Used for both live and replayed feeds."""
    kind = item["kind"]
    if kind == "route":
        fam = PATTERN_FAMILY.get(item["pattern"], "system")
        color = FAMILY_COLOR[fam]
        st.markdown(
            f"""
            <div class="relay">
              <span class="tag">Graph · Dispatch</span>
              <span class="route" style="color:{color}">{html.escape(item['route'])}</span>
              <span class="signal" style="color:{color}">{html.escape(item['pattern'])}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    elif kind == "tool":
        with st.chat_message(item["agent"], avatar=AVATARS.get(item["agent"], "🤖")):
            agent_header(item["agent"])
            st.markdown(
                f'<div class="tool-line">🔧 tool call · <b>{html.escape(item["tool"])}</b></div>',
                unsafe_allow_html=True,
            )
            if item["args"]:
                st.code(item["args"], language="json")
    elif kind == "text":
        with st.chat_message(item["agent"], avatar=AVATARS.get(item["agent"], "🤖")):
            agent_header(item["agent"])
            st.markdown(item["text"])
    elif kind == "final":
        st.markdown('<div class="output-head">▣ Final Output</div>', unsafe_allow_html=True)
        st.markdown('<div class="output-body">', unsafe_allow_html=True)
        st.markdown(item["text"] or "_(no final text returned)_")
        st.markdown("</div>", unsafe_allow_html=True)
    elif kind == "error":
        st.error(item["text"])


async def stream_into_feed(query: str) -> list:
    """Stream the agents live, drawing each item, and collect them for replay/PDF."""
    items: list = []
    async for item in stream_query(query):
        render_item(item)
        items.append(item)
    return items


def replay_feed(items: list) -> None:
    for item in items:
        render_item(item)


def final_from_items(items: list):
    """Return (final_text, route, pattern) from a collected item list."""
    final_text, route, pattern = None, "", ""
    for it in items:
        if it["kind"] == "route":
            route, pattern = it["route"], it["pattern"]
        elif it["kind"] == "final":
            final_text = it["text"]
    return final_text, route, pattern


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (slug[:48] or "procurement-brief").rstrip("-")


def render_download(result: dict) -> None:
    """Build the PDF from the stored result and show a download button."""
    final_text, route, pattern = final_from_items(result["items"])
    if not final_text:
        return
    subject, _ = extract_subject(final_text)
    pdf_bytes = build_report_pdf(
        final_text,
        query=result["query"],
        route=route,
        pattern=pattern,
        model=MODEL,
        generated_at=result["ts"],
    )
    st.download_button(
        "⬇  Download brief as PDF",
        data=pdf_bytes,
        file_name=f"{slugify(subject)}.pdf",
        mime="application/pdf",
        type="primary",
        use_container_width=False,
    )


# --------------------------------------------------------------------------- #
#  App
# --------------------------------------------------------------------------- #
def main() -> None:
    st.set_page_config(
        page_title="Procurement Agents · Control Room",
        page_icon="🏭",
        layout="centered",
    )
    st.markdown(CSS, unsafe_allow_html=True)

    try:
        validate_auth()
    except RuntimeError as e:
        st.error(str(e))
        st.stop()

    hero()

    with st.sidebar:
        st.markdown("## ▸ Test Bench")
        st.caption("Each preset triggers a different orchestration pattern.")
        for label, q in EXAMPLES.items():
            if st.button(label, use_container_width=True):
                st.session_state["query"] = q
                st.session_state.pop("result", None)  # clear stale output

        st.markdown("## ▸ Signal Legend")
        for fam, lbl, desc in LEGEND:
            color = FAMILY_COLOR[fam]
            st.markdown(
                f"""<div class="legend-item">
                <span class="chip" style="background:{color}"></span>
                <span class="lbl" style="color:{color}">{lbl}</span>
                <span class="desc">{html.escape(desc)}</span></div>""",
                unsafe_allow_html=True,
            )

    query = st.text_area(
        "▸ Procurement Request",
        value=st.session_state.get("query", ""),
        height=92,
        placeholder="e.g. Find a supplier for M6 hex bolts and quote the lead time to Penang.",
    )

    dispatched = st.button("▶  Dispatch", type="primary", disabled=not query.strip())

    if dispatched:
        with st.spinner("// agents working …"):
            items = asyncio.run(stream_into_feed(query.strip()))
        st.session_state["result"] = {
            "items": items,
            "query": query.strip(),
            "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
    elif st.session_state.get("result"):
        # Re-render the last run (e.g. after a download click) without re-dispatching.
        replay_feed(st.session_state["result"]["items"])

    if st.session_state.get("result"):
        render_download(st.session_state["result"])


if __name__ == "__main__":
    main()
