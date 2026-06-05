"""Build a polished, decision-ready PDF from an agent's final markdown output.

Converts the markdown report (headings, bullets, bold, inline code, pipe tables)
into a professionally typeset A4 brief: a title banner, a metadata header (date,
model, workflow, original request), and the formatted content — so a procurement
lead can read it, file it, or circulate it for a decision.

Pure-Python (reportlab); no system dependencies.
"""

import re
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# --- Brand palette (print-friendly: dark ink on white, amber accents) ---
AMBER = colors.HexColor("#ea6a0a")
AMBER_DK = colors.HexColor("#b45309")
SLATE = colors.HexColor("#1f2937")
INK = colors.HexColor("#1f2933")
MUTED = colors.HexColor("#6b7280")
LIGHT = colors.HexColor("#f4f5f7")
LINE = colors.HexColor("#d6dae0")
CODE = colors.HexColor("#9a3412")

MARGIN = 18 * mm
CONTENT_W = A4[0] - 2 * MARGIN


def _styles() -> dict:
    return {
        "banner_title": ParagraphStyle(
            "banner_title", fontName="Helvetica-Bold", fontSize=15, leading=18,
            textColor=colors.white, spaceAfter=0,
        ),
        "banner_sub": ParagraphStyle(
            "banner_sub", fontName="Helvetica", fontSize=9, leading=12,
            textColor=AMBER, spaceAfter=0,
        ),
        "meta_key": ParagraphStyle(
            "meta_key", fontName="Helvetica-Bold", fontSize=7, leading=10,
            textColor=MUTED,
        ),
        "meta_val": ParagraphStyle(
            "meta_val", fontName="Helvetica", fontSize=8.5, leading=12, textColor=INK,
        ),
        "h1": ParagraphStyle(
            "h1", fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=SLATE,
            spaceBefore=12, spaceAfter=5,
        ),
        "h2": ParagraphStyle(
            "h2", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=AMBER_DK,
            spaceBefore=11, spaceAfter=4,
        ),
        "h3": ParagraphStyle(
            "h3", fontName="Helvetica-Bold", fontSize=9.5, leading=13, textColor=SLATE,
            spaceBefore=8, spaceAfter=3,
        ),
        "body": ParagraphStyle(
            "body", fontName="Helvetica", fontSize=9.5, leading=14, textColor=INK,
            spaceAfter=4, alignment=TA_LEFT,
        ),
        "bullet1": ParagraphStyle(
            "bullet1", fontName="Helvetica", fontSize=9.5, leading=14, textColor=INK,
            leftIndent=12, spaceAfter=3,
        ),
        "bullet2": ParagraphStyle(
            "bullet2", fontName="Helvetica", fontSize=9.5, leading=14, textColor=INK,
            leftIndent=26, spaceAfter=2,
        ),
        "td": ParagraphStyle(
            "td", fontName="Helvetica", fontSize=8.5, leading=12, textColor=INK,
        ),
        "th": ParagraphStyle(
            "th", fontName="Helvetica-Bold", fontSize=8.5, leading=12, textColor=colors.white,
        ),
    }


def _inline(text: str) -> str:
    """Convert inline markdown to reportlab's mini-markup, escaping XML first."""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`([^`]+?)`", rf'<font face="Courier" color="#{CODE.hexval()[2:]}">\1</font>', text)
    text = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<i>\1</i>", text)
    return text


def extract_subject(md: str):
    """Pull the first H1 as the document subject; return (subject, remaining_md)."""
    lines = md.split("\n")
    for i, line in enumerate(lines):
        m = re.match(r"^#\s+(.*)", line.strip())
        if m:
            subject = m.group(1).strip()
            del lines[i]
            return subject, "\n".join(lines)
    return "Procurement Brief", md


def _flush_table(rows, styles, story) -> None:
    parsed = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    # Drop the markdown separator row (|---|---|).
    parsed = [
        r for r in parsed
        if not all(c and set(c) <= set("-: ") for c in r)
    ]
    if not parsed:
        return
    header, *body = parsed
    data = [[Paragraph(_inline(c), styles["th"]) for c in header]]
    data += [[Paragraph(_inline(c), styles["td"]) for c in row] for row in body]
    n = max(len(r) for r in parsed)
    table = Table(data, colWidths=[CONTENT_W / n] * n, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), SLATE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.4, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(Spacer(1, 4))
    story.append(table)
    story.append(Spacer(1, 6))


def _markdown_to_flowables(md: str, styles: dict) -> list:
    story: list = []
    table_buf: list = []
    for raw in md.split("\n"):
        stripped = raw.strip()

        # Accumulate pipe-table rows, flush on the first non-table line.
        if stripped.startswith("|") and stripped.endswith("|"):
            table_buf.append(stripped)
            continue
        if table_buf:
            _flush_table(table_buf, styles, story)
            table_buf = []

        if not stripped:
            story.append(Spacer(1, 4))
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)", stripped)
        if heading:
            level = len(heading.group(1))
            key = "h1" if level <= 1 else "h2" if level == 2 else "h3"
            story.append(Paragraph(_inline(heading.group(2)), styles[key]))
            continue

        bullet = re.match(r"^([-*+]|o|◦|•)\s+(.*)", stripped)
        if bullet:
            indent = len(raw) - len(raw.lstrip(" "))
            if indent >= 2:
                story.append(Paragraph(f"◦&nbsp;&nbsp;{_inline(bullet.group(2))}", styles["bullet2"]))
            else:
                story.append(Paragraph(f"•&nbsp;&nbsp;{_inline(bullet.group(2))}", styles["bullet1"]))
            continue

        numbered = re.match(r"^(\d+)\.\s+(.*)", stripped)
        if numbered:
            story.append(Paragraph(
                f"{numbered.group(1)}.&nbsp;&nbsp;{_inline(numbered.group(2))}", styles["bullet1"]
            ))
            continue

        story.append(Paragraph(_inline(stripped), styles["body"]))

    if table_buf:
        _flush_table(table_buf, styles, story)
    return story


def _banner(subject: str, styles: dict) -> Table:
    table = Table(
        [[Paragraph("PROCUREMENT DECISION BRIEF", styles["banner_title"])],
         [Paragraph(subject.upper(), styles["banner_sub"])]],
        colWidths=[CONTENT_W],
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SLATE),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ("TOPPADDING", (0, 0), (0, 0), 11),
        ("BOTTOMPADDING", (0, 0), (0, 0), 2),
        ("TOPPADDING", (0, 1), (0, 1), 0),
        ("BOTTOMPADDING", (0, 1), (0, 1), 11),
        ("LINEBELOW", (0, -1), (-1, -1), 2.5, AMBER),
    ]))
    return table


def _meta_table(query, route, pattern, model, generated_at, styles) -> Table:
    workflow = f"{route}  ·  {pattern}" if route else pattern
    rows = [
        ("GENERATED", generated_at),
        ("MODEL", model),
        ("WORKFLOW", workflow),
        ("REQUEST", query),
    ]
    data = [
        [Paragraph(k, styles["meta_key"]), Paragraph(_inline(v), styles["meta_val"])]
        for k, v in rows
    ]
    table = Table(data, colWidths=[26 * mm, CONTENT_W - 26 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return table


def _decorations(canvas, doc) -> None:
    canvas.saveState()
    width, _ = A4
    canvas.setStrokeColor(AMBER)
    canvas.setLineWidth(0.6)
    canvas.line(MARGIN, 14 * mm, width - MARGIN, 14 * mm)
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(MUTED)
    canvas.drawString(MARGIN, 10 * mm, "Manufacturing Procurement Agents  ·  Internal evaluation — verify figures before purchase")
    canvas.drawRightString(width - MARGIN, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build_report_pdf(
    markdown_text: str,
    *,
    query: str,
    route: str,
    pattern: str,
    model: str,
    generated_at: str,
) -> bytes:
    """Render the final markdown output into a formatted PDF and return its bytes."""
    styles = _styles()
    subject, body_md = extract_subject(markdown_text or "")

    story: list = [_banner(subject, styles), Spacer(1, 8)]
    story += [_meta_table(query, route, pattern, model, generated_at, styles)]
    story += [HRFlowable(width="100%", thickness=1, color=AMBER, spaceBefore=10, spaceAfter=8)]
    story += _markdown_to_flowables(body_md, styles)

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN, topMargin=16 * mm, bottomMargin=20 * mm,
        title=f"Procurement Brief — {subject}", author="Manufacturing Procurement Agents",
    )
    doc.build(story, onFirstPage=_decorations, onLaterPages=_decorations)
    return buf.getvalue()
