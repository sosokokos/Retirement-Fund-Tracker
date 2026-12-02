"""
report.py - builds the Plan Review PowerPoint with python-pptx.

Where it fits in the data flow:
    main.py build_lineup() -> THIS FILE -> .pptx bytes -> /api/report.pptx download

Four slides: title, lineup summary table, 3-year excess return bar chart, and
the funds that need attention. Charts and tables are native PowerPoint objects
(not pictures), so an advisor can edit them before a client meeting.

Called by: main.py (the /api/report.pptx endpoint), tests/test_api.py.
"""

from datetime import date
from io import BytesIO

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_AXIS_CROSSES, XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_LABEL_POSITION
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

# Same palette as frontend/src/styles.css.
NAVY = RGBColor(0x1F, 0x3A, 0x5F)
TEXT = RGBColor(0x1B, 0x24, 0x30)
MUTED = RGBColor(0x66, 0x70, 0x85)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
STATUS_COLORS = {
    "Pass": RGBColor(0x1E, 0x8E, 0x5A),
    "Watch": RGBColor(0xC9, 0x8A, 0x00),
    "Fail": RGBColor(0xC0, 0x39, 0x2B),
}

SLIDE_WIDTH = Inches(13.333)  # standard 16:9 widescreen
SLIDE_HEIGHT = Inches(7.5)
BLANK_LAYOUT = 6  # index of the empty layout in PowerPoint's default template


def long_date(day: date) -> str:
    """Example: date(2026, 9, 30) -> 'September 30, 2026' (no zero-padding on the day)."""
    return f"{day:%B} {day.day}, {day.year}"


def percent_text(value, decimals=1, signed=False) -> str:
    """Format a decimal as text. Example: 0.0123 -> '1.2%'; signed: -0.0075, 2 -> '-0.75%'. None -> '—'."""
    if value is None:
        return "—"
    sign = "+" if signed and value > 0 else ""
    return f"{sign}{value * 100:.{decimals}f}%"


def add_text(slide, left, top, width, height, text, size=18, bold=False, color=TEXT, align=None):
    """Add a text box with one paragraph and return its text frame."""
    box = slide.shapes.add_textbox(left, top, width, height)
    frame = box.text_frame
    frame.word_wrap = True
    paragraph = frame.paragraphs[0]
    paragraph.text = text
    paragraph.font.size = Pt(size)
    paragraph.font.bold = bold
    paragraph.font.color.rgb = color
    if align:
        paragraph.alignment = align
    return frame


def add_slide_title(slide, text):
    """Standard navy heading at the top of a content slide."""
    add_text(slide, Inches(0.6), Inches(0.4), Inches(12), Inches(0.8), text, size=28, bold=True, color=NAVY)


def build_title_slide(presentation, plan, as_of):
    """Slide 1: navy background with the title, sponsor, plan type and date."""
    slide = presentation.slides.add_slide(presentation.slide_layouts[BLANK_LAYOUT])
    background = slide.shapes.add_shape(1, 0, 0, SLIDE_WIDTH, SLIDE_HEIGHT)  # 1 = rectangle
    background.fill.solid()
    background.fill.fore_color.rgb = NAVY
    background.line.fill.background()

    add_text(slide, Inches(0.9), Inches(2.3), Inches(11), Inches(1.2),
             "Investment Lineup Review", size=44, bold=True, color=WHITE)
    add_text(slide, Inches(0.9), Inches(3.5), Inches(11), Inches(0.7),
             plan["sponsor_name"], size=26, color=WHITE)
    add_text(slide, Inches(0.9), Inches(4.2), Inches(11), Inches(0.6),
             plan["plan_type"], size=20, color=WHITE)
    add_text(slide, Inches(0.9), Inches(4.8), Inches(11), Inches(0.6),
             f"As of {long_date(as_of)}", size=20, color=WHITE)


def build_summary_slide(presentation, funds):
    """Slide 2: a native table with one row per fund; the Status cell is coloured."""
    slide = presentation.slides.add_slide(presentation.slide_layouts[BLANK_LAYOUT])
    add_slide_title(slide, "Lineup summary")

    headers = ["Fund", "Asset Class", "MER", "3Y return", "3Y vs benchmark", "Status"]
    widths = [3.6, 2.4, 1.2, 1.5, 2.0, 1.4]  # inches; adds up to 12.1
    row_count = len(funds) + 1  # +1 for the header row
    table_shape = slide.shapes.add_table(
        row_count, len(headers), Inches(0.6), Inches(1.4), Inches(sum(widths)), Inches(0.45 * row_count)
    )
    table = table_shape.table
    for column_index, width in enumerate(widths):
        table.columns[column_index].width = Inches(width)

    def set_cell(row, column, text, bold=False, color=TEXT, fill=None, align=None):
        cell = table.cell(row, column)
        cell.text = text
        paragraph = cell.text_frame.paragraphs[0]
        paragraph.font.size = Pt(14)
        paragraph.font.bold = bold
        paragraph.font.color.rgb = color
        if align:
            paragraph.alignment = align
        if fill is not None:
            cell.fill.solid()
            cell.fill.fore_color.rgb = fill

    for column, header in enumerate(headers):
        align = PP_ALIGN.RIGHT if 2 <= column <= 4 else None
        set_cell(0, column, header, bold=True, color=WHITE, fill=NAVY, align=align)

    for row, fund in enumerate(funds, start=1):
        row_fill = WHITE if row % 2 else RGBColor(0xF6, 0xF7, 0xF9)
        values = [fund["name"], fund["asset_class"], percent_text(fund["mer"], 2),
                  percent_text(fund["return_3y"]), percent_text(fund["excess_return_3y"], 2, signed=True)]
        for column, value in enumerate(values):
            align = PP_ALIGN.RIGHT if column >= 2 else None
            set_cell(row, column, value, fill=row_fill, align=align)
        set_cell(row, 5, fund["status"], bold=True, color=WHITE, fill=STATUS_COLORS[fund["status"]])


def build_excess_chart_slide(presentation, funds):
    """Slide 3: horizontal bar chart of 3-year excess return; green bars positive, red negative."""
    slide = presentation.slides.add_slide(presentation.slide_layouts[BLANK_LAYOUT])
    add_slide_title(slide, "3-year excess return by fund")
    add_text(slide, Inches(0.6), Inches(1.1), Inches(12), Inches(0.5),
             "Annualized fund return minus benchmark return. Positive = ahead of benchmark.",
             size=14, color=MUTED)

    # Two series (ahead = green, behind = red) overlapped 100% so each fund gets one bar.
    # Colouring a whole series is more reliable across PowerPoint/Keynote than
    # colouring individual points. A missing value (not enough history) is charted as 0.
    excess_values = [fund["excess_return_3y"] or 0 for fund in funds]
    chart_data = CategoryChartData()
    chart_data.categories = [fund["name"] for fund in funds]
    chart_data.add_series("Ahead of benchmark", [v if v >= 0 else None for v in excess_values])
    chart_data.add_series("Behind benchmark", [v if v < 0 else None for v in excess_values])
    chart_shape = slide.shapes.add_chart(
        XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.6), Inches(1.7), Inches(12), Inches(5.3), chart_data
    )
    chart = chart_shape.chart
    chart.has_title = False
    chart.has_legend = False

    category_axis = chart.category_axis
    category_axis.reverse_order = True  # first fund at the top
    # Put fund names at the far left, not next to the zero line where bars would cover them.
    category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    category_axis.tick_labels.font.size = Pt(13)
    # With reversed categories the value axis jumps to the top; this moves it back to the bottom.
    category_axis.crosses = XL_AXIS_CROSSES.MAXIMUM

    value_axis = chart.value_axis
    value_axis.tick_labels.font.size = Pt(12)
    value_axis.tick_labels.number_format = "0.0%"
    value_axis.tick_labels.number_format_is_linked = False
    value_axis.has_major_gridlines = False

    plot = chart.plots[0]
    plot.gap_width = 60
    plot.overlap = 100
    plot.has_data_labels = True
    plot.data_labels.number_format = "+0.00%;-0.00%;0.00%"
    plot.data_labels.number_format_is_linked = False
    plot.data_labels.font.size = Pt(12)
    plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    for series, color in zip(plot.series, (STATUS_COLORS["Pass"], STATUS_COLORS["Fail"]), strict=True):
        series.invert_if_negative = False
        series.format.fill.solid()
        series.format.fill.fore_color.rgb = color


def build_attention_slide(presentation, funds, plan, last_price_date):
    """Slide 4: one bullet per Watch/Fail fund with its explanations, then sources and disclaimer."""
    slide = presentation.slides.add_slide(presentation.slide_layouts[BLANK_LAYOUT])
    add_slide_title(slide, "Funds requiring attention")

    box = slide.shapes.add_textbox(Inches(0.6), Inches(1.4), Inches(12), Inches(4.4))
    frame = box.text_frame
    frame.word_wrap = True
    flagged = [fund for fund in funds if fund["status"] != "Pass"]

    if not flagged:
        frame.paragraphs[0].text = "No funds on the watchlist: every fund passed all checks."
        frame.paragraphs[0].font.size = Pt(18)
    for position, fund in enumerate(flagged):
        paragraph = frame.paragraphs[0] if position == 0 else frame.add_paragraph()
        paragraph.text = f"• {fund['name']}: {fund['status']}"
        paragraph.font.size = Pt(18)
        paragraph.font.bold = True
        paragraph.font.color.rgb = STATUS_COLORS[fund["status"]]
        paragraph.space_before = Pt(8)
        for check in fund["checks"]:
            if check["result"] == "breach":
                detail = frame.add_paragraph()
                detail.text = f"      – {check['explanation']}"
                detail.font.size = Pt(14)
                detail.font.color.rgb = TEXT

    prices_date = long_date(date.fromisoformat(last_price_date))
    mer_date = long_date(date.fromisoformat(plan["mer_as_of"]))
    add_text(
        slide, Inches(0.6), Inches(6.2), Inches(12), Inches(1.0),
        f"Sources: prices from Yahoo Finance (last price date {prices_date}); "
        f"MERs from ETF provider websites, as of {mer_date}. "
        "Fund results are shown using real Canadian ETFs as stand-ins for the plan's funds. "
        "For illustration only; not investment advice.",
        size=11, color=MUTED,
    )


def build_report(lineup: dict, plan: dict) -> bytes:
    """
    Build the whole deck and return it as .pptx file bytes.

    `lineup` is the dict from main.build_lineup(); `plan` is from data.load_plan().
    """
    presentation = Presentation()
    presentation.slide_width = SLIDE_WIDTH
    presentation.slide_height = SLIDE_HEIGHT

    as_of = date.fromisoformat(lineup["as_of"])
    build_title_slide(presentation, plan, as_of)
    build_summary_slide(presentation, lineup["funds"])
    build_excess_chart_slide(presentation, lineup["funds"])
    build_attention_slide(presentation, lineup["funds"], plan, lineup["summary"]["last_price_date"])

    buffer = BytesIO()
    presentation.save(buffer)
    return buffer.getvalue()
