"""Building blocks shared by the PDF reports."""

import io
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 2.5 * cm
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN

DEEP = colors.HexColor("#18280E")
ACCENT = colors.HexColor("#AEEA7A")
TEXT = colors.HexColor("#181C1B")
MUTED = colors.HexColor("#444840")
LIGHT = colors.HexColor("#F4F7F4")
BORDER = colors.HexColor("#C5C8BD")


def _style(size, color, bold=False, **options):
    font = "Helvetica-Bold" if bold else "Helvetica"
    return ParagraphStyle(f"{font}{size}", fontName=font, fontSize=size, textColor=color, **options)


COVER_TITLE = _style(28, colors.white, bold=True, leading=34, spaceAfter=8)
COVER_SUBTITLE = _style(12, ACCENT, spaceAfter=4)
COVER_LABEL = _style(8, MUTED, bold=True, leading=10, spaceAfter=2)
COVER_VALUE = _style(16, colors.white, bold=True, leading=20)
COVER_LINE = _style(10, colors.HexColor("#D0D7CC"), leading=16, spaceAfter=6)
COVER_MINISTRY = _style(9, colors.HexColor("#8BA880"))
CONTENTS_TITLE = _style(16, DEEP, bold=True, spaceAfter=16)
CONTENTS_ITEM = _style(10, MUTED, leading=14, spaceAfter=8)
CONTENTS_SUBITEM = _style(9, MUTED, leading=13, spaceAfter=4, leftIndent=16)
HEADING_1 = _style(14, DEEP, bold=True, leading=18, spaceBefore=16, spaceAfter=8)
HEADING_2 = _style(11, DEEP, bold=True, leading=15, spaceBefore=12, spaceAfter=6)
HEADING_3 = _style(10, DEEP, bold=True, leading=14, spaceBefore=8, spaceAfter=4, leftIndent=12)
BODY = _style(9, TEXT, leading=14, spaceAfter=6, alignment=TA_JUSTIFY)


def text(value, style):
    """A paragraph of plain text. The built-in PDF fonts have no emoji, so those are dropped."""
    return Paragraph(escape(str(value).encode("cp1252", "ignore").decode("cp1252")), style)


def cover(subtitle, label, value, lines):
    return [
        Spacer(1, 1.8 * cm),
        text("BUDI95 ABSA", COVER_TITLE),
        text(subtitle, COVER_SUBTITLE),
        Spacer(1, 2 * cm),
        text(label, COVER_LABEL),
        text(value, COVER_VALUE),
        Spacer(1, 0.8 * cm),
        *(text(line, COVER_LINE) for line in lines),
        Spacer(1, 4 * cm),
        text("Kementerian Perdagangan Dalam Negeri dan Kos Sara Hidup (KPDN)", COVER_MINISTRY),
        NextPageTemplate("content"),
        PageBreak(),
    ]


def contents(entries):
    """`entries` are "1.0  Title" strings. Any number that does not end in .0 is indented."""
    items = [
        text(entry, CONTENTS_ITEM if entry.split()[0].endswith(".0") else CONTENTS_SUBITEM)
        for entry in entries
    ]
    return [text("Table of Contents", CONTENTS_TITLE), _rule(1, DEEP, 16), *items, PageBreak()]


def section(title):
    return [text(title, HEADING_1), _rule(0.5, BORDER, 10)]


def subsection(title, body, style=HEADING_2, above=()):
    """`above` holds headings that must stay on the same page as this subsection."""
    return KeepTogether([*above, text(title, style), text(body, BODY), Spacer(1, 0.3 * cm)])


def table(rows, widths):
    grid = Table(rows, colWidths=[width * cm for width in widths], hAlign="LEFT")
    grid.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), DEEP),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return [grid, Spacer(1, 0.5 * cm)]


def split_sections(report, headings):
    """Split a Gemini report into (HEADING, label, body).

    A heading counts only when it is alone on its line, with an optional ": label".
    The same words inside a sentence do not start a new section.
    """
    names = "|".join(map(re.escape, headings))
    pattern = rf"^[^\S\n]*({names})[^\S\n]*(?::[^\S\n]*(.*))?$"
    parts = re.split(pattern, report.replace("*", ""), flags=re.IGNORECASE | re.MULTILINE)
    return [
        (parts[i].upper(), (parts[i + 1] or "").strip(), parts[i + 2].strip())
        for i in range(1, len(parts), 3)
    ]


def build(story, footer):
    """Render the story and return the PDF as a file object."""

    def draw_cover(canvas, _):
        canvas.setFillColor(DEEP)
        canvas.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, fill=1, stroke=0)
        canvas.setFillColor(ACCENT)
        canvas.rect(MARGIN, PAGE_HEIGHT - MARGIN - 55, 50, 4, fill=1, stroke=0)

    def draw_footer(canvas, document):
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(MUTED)
        canvas.drawString(MARGIN, 1.5 * cm, f"{footer}  |  Page {document.page}")
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(MARGIN, 1.8 * cm, PAGE_WIDTH - MARGIN, 1.8 * cm)

    def frame():
        bottom = MARGIN + 1 * cm
        return Frame(MARGIN, bottom, CONTENT_WIDTH, PAGE_HEIGHT - MARGIN - bottom)

    file = io.BytesIO()
    document = BaseDocTemplate(file, pagesize=A4, title="BUDI95 ABSA report", pageTemplates=[
        PageTemplate(id="cover", frames=[frame()], onPage=draw_cover),
        PageTemplate(id="content", frames=[frame()], onPage=draw_footer),
    ])
    document.build(story)
    file.seek(0)
    return file


def _rule(thickness, color, space_after):
    return HRFlowable(width="100%", thickness=thickness, color=color, spaceAfter=space_after)
