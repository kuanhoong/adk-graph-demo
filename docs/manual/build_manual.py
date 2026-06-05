"""Assemble the operator training manual PDF."""

import os
from io import BytesIO

import pypdf
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable, Image, KeepTogether, PageBreak, Paragraph, Preformatted,
    SimpleDocTemplate, Spacer, Table, TableStyle,
)

# Paths are resolved relative to this script so the build is portable.
HERE = os.path.dirname(os.path.abspath(__file__))          # docs/manual/
PROJECT_ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(PROJECT_ROOT, "TRAINING_MANUAL.pdf")
ASSETS = HERE  # screenshots + sample_brief.pdf live alongside this script

AMBER = colors.HexColor("#ea6a0a")
AMBER_DK = colors.HexColor("#b45309")
SLATE = colors.HexColor("#1f2937")
INK = colors.HexColor("#1f2933")
MUTED = colors.HexColor("#6b7280")
LIGHT = colors.HexColor("#f4f5f7")
LINE = colors.HexColor("#d6dae0")
CODEBG = colors.HexColor("#0e121b")
CYAN = colors.HexColor("#0e7490")
GREEN = colors.HexColor("#15803d")
VIOLET = colors.HexColor("#7c3aed")

MARGIN = 18 * mm
CW = A4[0] - 2 * MARGIN

S = {
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=16, leading=20,
                         textColor=SLATE, spaceBefore=4, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11.5, leading=15,
                         textColor=AMBER_DK, spaceBefore=14, spaceAfter=5),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=9.8, leading=15,
                          textColor=INK, spaceAfter=5, alignment=TA_LEFT),
    "bul": ParagraphStyle("bul", fontName="Helvetica", fontSize=9.8, leading=15,
                         textColor=INK, leftIndent=12, spaceAfter=3),
    "num": ParagraphStyle("num", fontName="Helvetica", fontSize=9.8, leading=15,
                         textColor=INK, leftIndent=14, spaceAfter=4),
    "cap": ParagraphStyle("cap", fontName="Helvetica-Oblique", fontSize=8.3, leading=11,
                         textColor=MUTED, spaceBefore=4, spaceAfter=4),
    "code": ParagraphStyle("code", fontName="Courier", fontSize=8.6, leading=12.5,
                          textColor=colors.HexColor("#d7e0ee")),
    "th": ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=8.6, leading=11,
                        textColor=colors.white),
    "td": ParagraphStyle("td", fontName="Helvetica", fontSize=8.6, leading=11.5, textColor=INK),
    "tdb": ParagraphStyle("tdb", fontName="Helvetica-Bold", fontSize=8.6, leading=11.5, textColor=SLATE),
    "kick": ParagraphStyle("kick", fontName="Helvetica-Bold", fontSize=9, leading=12,
                          textColor=AMBER, spaceAfter=2),
}


def P(t, s="body"): return Paragraph(t, S[s])
def bullets(items): return [Paragraph(f"•&nbsp;&nbsp;{t}", S["bul"]) for t in items]
def steps(items): return [Paragraph(f"<b>{i+1}.</b>&nbsp;&nbsp;{t}", S["num"]) for i, t in enumerate(items)]


def code(text):
    inner = Preformatted(text, S["code"])
    t = Table([[inner]], colWidths=[CW])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CODEBG),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW", (0, 0), (-1, -1), 2, AMBER),
    ]))
    return t


def table(header, rows, widths=None):
    n = len(header)
    widths = widths or [CW / n] * n
    data = [[Paragraph(h, S["th"]) for h in header]]
    for r in rows:
        data.append([Paragraph(c, S["tdb"] if j == 0 else S["td"]) for j, c in enumerate(r)])
    t = Table(data, colWidths=widths, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), SLATE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.4, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


def figure(path, caption):
    im = Image(path)
    im._restrictSize(CW, 200 * mm)
    frame = Table([[im]], colWidths=[im.drawWidth + 8])
    frame.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.8, LINE),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0b0e14")),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return KeepTogether([frame, P(caption, "cap")])


def banner(title, sub, big=False):
    ts = ParagraphStyle("bt", fontName="Helvetica-Bold", fontSize=22 if big else 15,
                        leading=26 if big else 18, textColor=colors.white)
    ss = ParagraphStyle("bs", fontName="Helvetica", fontSize=11 if big else 9,
                        leading=14, textColor=AMBER)
    t = Table([[Paragraph(title, ts)], [Paragraph(sub, ss)]], colWidths=[CW])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SLATE),
        ("LEFTPADDING", (0, 0), (-1, -1), 16), ("RIGHTPADDING", (0, 0), (-1, -1), 16),
        ("TOPPADDING", (0, 0), (0, 0), 16 if big else 11), ("BOTTOMPADDING", (0, 0), (0, 0), 3),
        ("TOPPADDING", (0, 1), (0, 1), 0), ("BOTTOMPADDING", (0, 1), (0, 1), 16 if big else 11),
        ("LINEBELOW", (0, -1), (-1, -1), 3, AMBER),
    ]))
    return t


def arch_diagram():
    """Router → five workers, drawn with nested colored Tables."""
    def box(txt, color, txtcolor=colors.white):
        st = ParagraphStyle("bx", fontName="Helvetica-Bold", fontSize=7.6, leading=9.5,
                            textColor=txtcolor, alignment=1)
        cell = Table([[Paragraph(txt, st)]], colWidths=[CW / 5 - 4], rowHeights=[16 * mm])
        cell.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), color), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.white),
        ]))
        return cell

    workers = [
        box("sourcing_agent\nSPECIALIST", CYAN),
        box("compliance_agent\nSPECIALIST", CYAN),
        box("find_and_quote_agent\nSEQUENTIAL", GREEN),
        box("po_optimizer_agent\nLOOP", AMBER, colors.HexColor("#0b0e14")),
        box("part_evaluator_agent\nPARALLEL", VIOLET),
    ]
    row = Table([workers], colWidths=[CW / 5] * 5)
    row.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2),
                             ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))

    head_st = ParagraphStyle("ds", fontName="Helvetica-Bold", fontSize=9, leading=12,
                            textColor=colors.white, alignment=1)
    user = Table([[Paragraph("USER REQUEST", head_st)]], colWidths=[CW])
    user.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), INK), ("TOPPADDING", (0, 0), (-1, -1), 6),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    router = Table([[Paragraph("ROUTER AGENT  ·  classifies intent, returns one worker name", head_st)]], colWidths=[CW])
    router.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), AMBER_DK), ("TOPPADDING", (0, 0), (-1, -1), 6),
                                ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    arrow_st = ParagraphStyle("ar", fontName="Helvetica", fontSize=11, textColor=MUTED, alignment=1)
    arrow = Paragraph("▼", arrow_st)
    return KeepTogether([user, arrow, router, arrow, row])


def footer(canvas, doc):
    canvas.saveState()
    w, _ = A4
    canvas.setStrokeColor(AMBER); canvas.setLineWidth(0.6)
    canvas.line(MARGIN, 13 * mm, w - MARGIN, 13 * mm)
    canvas.setFont("Helvetica", 7); canvas.setFillColor(MUTED)
    canvas.drawString(MARGIN, 9 * mm, "Operator Training Manual  ·  Manufacturing Procurement Multi-Agent System")
    canvas.drawRightString(w - MARGIN, 9 * mm, f"Page {doc.page}")
    canvas.restoreState()


story = []

# ---- Cover ----
story += [Spacer(1, 30), P("OPERATOR TRAINING MANUAL", "kick"),
          banner("Manufacturing Procurement<br/>Multi-Agent System",
                 "A control-room interface for AI-driven sourcing, quoting, and purchasing", big=True),
          Spacer(1, 14)]
story += [table(["Field", "Value"],
                [["Application", "Streamlit web app (app.py)"],
                 ["Engine", "Google Agent Development Kit (ADK) · gemini-3.5-flash"],
                 ["Orchestration", "Manual router + Sequential / Loop / Parallel workflows"],
                 ["Audience", "Procurement & supply-chain operators"],
                 ["Version / Date", "1.0  ·  June 2026"]],
                widths=[36 * mm, CW - 36 * mm])]
story += [Spacer(1, 12), P("This manual explains what the system does, how to launch it, how to run a "
                           "request and read the live agent feed, and how to export a decision-ready PDF "
                           "brief. A real generated report is attached as Appendix A.", "body")]
story.append(PageBreak())

# ---- 1. Overview ----
story += [P("1 · What this application does", "h1"),
          P("The application turns a plain-language procurement request into a structured answer by "
            "delegating the work to a team of specialist AI agents. A <b>router</b> reads each request "
            "and hands it to the single agent — or multi-agent <i>workflow</i> — best suited to it. You "
            "watch every agent fire in real time, then download the result as a formatted PDF brief.", "body"),
          P("The four orchestration patterns", "h2"),
          table(["Pattern", "Agent / workflow", "What it does"],
                [["Specialist", "sourcing · compliance", "A single agent answers a focused question."],
                 ["Sequential", "find_and_quote_agent", "Find a supplier, then quote its lead time & route."],
                 ["Loop", "po_optimizer_agent", "Propose a PO, critique vs budget, refine until it passes."],
                 ["Parallel", "part_evaluator_agent", "Assess price + compliance + logistics at once, then synthesize."]],
                widths=[24 * mm, 42 * mm, CW - 66 * mm])]

# ---- 2. Architecture ----
story += [P("2 · How it is wired", "h1"),
          P("Routing is <b>manual</b>: the router is an LLM that returns the name of a worker, and the "
            "app dispatches to it. Each agent is colour-coded by its family so the pattern is obvious in "
            "the feed.", "body"),
          Spacer(1, 6), arch_diagram(), Spacer(1, 6),
          P("Colour language: cyan = specialist, green = sequential, amber = loop, violet = parallel.", "cap")]
story.append(PageBreak())

# ---- 3. Setup ----
story += [P("3 · Setup & first launch", "h1"),
          P("Install dependencies and add your API key once:", "body"),
          code("pip install -r requirements.txt\ncp .env.example .env      # then add your GOOGLE_API_KEY"),
          P("Get a free key at aistudio.google.com/apikey, or switch to Vertex AI (see .env.example). "
            "Then launch the app:", "body"),
          code("streamlit run app.py"),
          P("Your browser opens the control room at http://localhost:8501. The model can be overridden "
            "without editing code via the <font face='Courier'>ADK_MODEL</font> environment variable.", "body")]

# ---- 4. Interface ----
story += [P("4 · The interface at a glance", "h1"),
          figure(f"{ASSETS}/overview.png", "Figure 1 — The control room on launch: sidebar test bench (left) and request panel (right)."),
          Spacer(1, 4),
          *bullets([
              "<b>Test Bench</b> (sidebar) — five preset requests, each triggering a different pattern. Click one to load it.",
              "<b>Signal Legend</b> (sidebar) — the colour code for the four agent families.",
              "<b>Status bar</b> (hero) — system state and the active model.",
              "<b>Procurement Request</b> — type any request here, or edit a loaded preset.",
              "<b>Dispatch</b> — sends the request to the router and starts the live run.",
          ])]
story.append(PageBreak())

# ---- 5. Running ----
story += [P("5 · Running a request", "h1"),
          *steps([
              "Click a Test Bench preset, or type your own request in the Procurement Request box.",
              "Press <b>Dispatch</b>. The router classifies the request and shows its decision as a relay banner.",
              "Watch each agent fire in sequence (or in parallel / in a loop) as colour-coded cards.",
              "Read the green <b>Final Output</b> panel — the consolidated answer.",
              "Click <b>Download brief as PDF</b> to save a formatted report.",
          ]),
          P("6 · Reading the agent feed", "h1"),
          figure(f"{ASSETS}/action.png", "Figure 2 — A Loop run: the router relay, three amber loop-agent cards (including an exit_loop tool call), and the Final Output with the PDF download button."),
          Spacer(1, 4),
          *bullets([
              "<b>Router · Relay</b> — names the chosen worker and its pattern (amber = Loop here).",
              "<b>Agent cards</b> — each shows the agent name, its role, and its output. The coloured bar marks the family.",
              "<b>Tool call</b> — amber lines mark tools firing (e.g. <font face='Courier'>exit_loop</font> ending the loop).",
              "<b>Final Output</b> — the green panel holds the answer you act on.",
          ])]
story.append(PageBreak())

# ---- 7. Example queries ----
story += [P("7 · Example requests by pattern", "h1"),
          P("Use these to demonstrate each workflow:", "body"),
          table(["Pattern", "Try this request"],
                [["Specialist", "Who are good suppliers for IP67-rated industrial cable glands?"],
                 ["Specialist", "What compliance standards do lithium-ion battery packs need to sell in the EU?"],
                 ["Sequential", "Find a supplier for M3x10 stainless screws, then quote lead time & route to Penang."],
                 ["Loop", "Build a PO for 10,000 M3x10 screws under a $350 budget, arriving within 20 days."],
                 ["Parallel", "Evaluate an aluminum 6061 die-cast enclosure: price, compliance, and logistics risk."]],
                widths=[26 * mm, CW - 26 * mm])]

# ---- 8. PDF export ----
story += [P("8 · Exporting the brief as a PDF", "h1"),
          P("After a run, the <b>Download brief as PDF</b> button produces a formatted, decision-ready "
            "document — not a raw text dump. Each brief contains:", "body"),
          *bullets([
              "A title banner naming the subject of the brief.",
              "A metadata header: generated date, model, workflow used, and your original request.",
              "The full answer, with section headings, bullet lists, and any tables typeset for print.",
              "A footer disclaimer reminding the reader to verify figures before purchase.",
          ]),
          P("Downloading does not re-run the agents — the result is cached for the session, so the button "
            "is free to click. A real example is attached overleaf.", "body")]

# ---- 9. Troubleshooting ----
story += [P("9 · Troubleshooting", "h1"),
          table(["Symptom", "Cause & fix"],
                [["No GOOGLE_API_KEY error on launch", "Copy .env.example to .env and add your key (or set up Vertex AI)."],
                 ["AttributeError: aiohttp … ClientConnectorDNSError", "aiohttp too old. Run: pip install -U 'aiohttp>=3.10'."],
                 ["Model not found", "Confirm your project has access to gemini-3.5-flash, or set ADK_MODEL to an available model."],
                 ["Feed shows an unknown-route error", "The router returned a name with no matching worker — rephrase the request."]],
                widths=[58 * mm, CW - 58 * mm])]
story.append(PageBreak())

# ---- Appendix divider ----
story += [Spacer(1, 20), P("APPENDIX A", "kick"),
          banner("Sample Generated Brief",
                 "A real PDF produced by the Parallel workflow — reproduced on the following page", big=True),
          Spacer(1, 14),
          P("The page that follows was generated verbatim by the application's <b>Download brief as PDF</b> "
            "button for the request:", "body"),
          P("<i>“Evaluate sourcing an aluminum 6061 die-cast enclosure: I need price, compliance, and "
            "logistics/supply risk.”</i>", "body"),
          P("It shows the standard layout every brief follows: title banner, metadata header, and the "
            "agent's synthesized findings with headings, bullets, and a compliance table.", "body")]

# ---- Build body, then merge sample brief ----
buf = BytesIO()
doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
                        topMargin=16 * mm, bottomMargin=18 * mm,
                        title="Operator Training Manual — Manufacturing Procurement Agents",
                        author="Manufacturing Procurement Agents")
doc.build(story, onFirstPage=footer, onLaterPages=footer)

writer = pypdf.PdfWriter()
for pg in pypdf.PdfReader(BytesIO(buf.getvalue())).pages:
    writer.add_page(pg)
for pg in pypdf.PdfReader(f"{ASSETS}/sample_brief.pdf").pages:
    writer.add_page(pg)
with open(OUT, "wb") as f:
    writer.write(f)

print("✅ wrote", OUT)
print("✅ total pages:", len(pypdf.PdfReader(OUT).pages))
