"""deck_lib.py - shared drawing helpers for the Final-Review and External decks (python-pptx, native charts)."""

from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt
from lxml import etree

S = dict(font="Arial", navy=RGBColor(15, 23, 42), red=RGBColor(185, 28, 28), blue=RGBColor(37, 99, 235),
         line=RGBColor(203, 213, 225), ink=RGBColor(30, 41, 59), muted=RGBColor(100, 116, 139),
         green=RGBColor(16, 140, 100), amber=RGBColor(217, 119, 6), card=RGBColor(255, 255, 255),
         soft=RGBColor(241, 245, 249), white=RGBColor(255, 255, 255))
SHOTS = []      # (deck slide no. is filled by the builder) list of (n, caption)


def init(**kw):
    S.update(kw)


def _f(run_or_font, size, bold=False, color=None):
    f = run_or_font
    f.name, f.size, f.bold = S["font"], Pt(size), bold
    f.color.rgb = color or S["ink"]


def text(slide, x, y, w, h, paras, size=12, color=None, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, name=None):
    """paras: list of str | (str, dict(size,bold,color,bullet,after,align,italic))"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, item in enumerate(paras):
        t, o = (item, {}) if isinstance(item, str) else item
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = o.get("align", align)
        p.space_after = Pt(o.get("after", 5))
        r = p.add_run()
        bullet = o.get("bullet", False)
        r.text = ("•  " + t) if bullet else t
        _f(r.font, o.get("size", size), o.get("bold", bold), o.get("color", color))
        r.font.italic = o.get("italic", False)
        if bullet:
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(int(Inches(0.2)))); pPr.set("indent", str(-int(Inches(0.2))))
    return tb


def rect(slide, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, lw=1.0, radius=0.05, name=None, dash=False):
    sh = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        sh.name = name
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line; sh.line.width = Pt(lw)
        if dash:
            sh.line.dash_style = MSO_LINE.DASH
    sh.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = radius
    return sh


def label(slide, x, y, w, h, title, body=None, fill=None, tcolor=None, bcolor=None, tsize=13, bsize=10.5, line=None):
    fill = fill or S["navy"]
    sh = rect(slide, x, y, w, h, fill, line)
    tf = sh.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.06)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = title
    _f(r.font, tsize, True, tcolor or S["white"])
    if body:
        p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run(); r2.text = body
        _f(r2.font, bsize, False, bcolor or S["white"])
    return sh


def panel(slide, x, y, w, h, title, items, size=11, border=None, tcolor=None, bullet=True):
    rect(slide, x, y, w, h, S["card"], border or S["line"], lw=1.6 if border else 1.0)
    paras = [(title, dict(size=size + 2.5, bold=True, color=tcolor or (border if border else S["navy"]), after=4))]
    paras += [(it, dict(size=size, bullet=bullet, after=4)) for it in items]
    text(slide, x + 0.12, y + 0.07, w - 0.24, h - 0.12, paras)


def tile(slide, x, y, w, h, big, small, color=None, bsize=26):
    rect(slide, x, y, w, h, S["card"], S["line"])
    text(slide, x, y + 0.05, w, h * 0.55, [(big, dict(size=bsize, bold=True, color=color or S["navy"], align=PP_ALIGN.CENTER))], anchor=MSO_ANCHOR.MIDDLE)
    text(slide, x + 0.05, y + h * 0.55, w - 0.1, h * 0.43, [(small, dict(size=10, align=PP_ALIGN.CENTER))], anchor=MSO_ANCHOR.TOP)


def table(slide, x, y, w, col_w, rows, size=10.5, row_h=0.4, bold_first=True, head=None, name=None, hl_rows=()):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(row_h * len(rows)))
    if name:
        shape.name = name
    t = shape.table
    for i, cw in enumerate(col_w):
        t.columns[i].width = Inches(cw)
    for r, row in enumerate(rows):
        t.rows[r].height = Inches(row_h)
        for c, val in enumerate(row):
            cell = t.cell(r, c)
            cell.margin_left = cell.margin_right = Inches(0.06)
            cell.margin_top = cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if r == 0:
                cell.fill.fore_color.rgb = head or S["navy"]
            elif r in hl_rows:
                cell.fill.fore_color.rgb = RGBColor(254, 226, 226)
            else:
                cell.fill.fore_color.rgb = S["soft"] if r % 2 == 0 else S["white"]
            tf = cell.text_frame; tf.word_wrap = True
            p = tf.paragraphs[0]
            run = p.add_run(); run.text = str(val)
            _f(run.font, size, r == 0 or (bold_first and c == 0), S["white"] if r == 0 else S["ink"])
    return t


def arrow(slide, x1, y1, x2, y2, color=None, width=2.0):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color or S["navy"]; c.line.width = Pt(width)
    tail = etree.SubElement(c.line._get_or_add_ln(), qn("a:tailEnd")); tail.set("type", "triangle")
    return c


def flow(slide, y, steps, x0=0.5, total=9.0, h=0.95, color=None, tsize=11.5, bsize=9.5, gap=0.2):
    n = len(steps)
    w = (total - gap * (n - 1)) / n
    for i, (t, b) in enumerate(steps):
        x = x0 + i * (w + gap)
        label(slide, x, y, w, h, t, b, fill=color or S["navy"], tsize=tsize, bsize=bsize)
        if i < n - 1:
            arrow(slide, x + w, y + h / 2, x + w + gap, y + h / 2, color=S["red"], width=2)


def screenshot(slide, x, y, w, h, n, caption, phone=False):
    """Dashed placeholder to paste a screenshot over. Named SS_n so it is easy to find in the Selection Pane."""
    rect(slide, x, y, w, h, RGBColor(248, 250, 252), S["red"], lw=1.75, dash=True, name=f"SS_{n}", radius=0.03)
    text(slide, x + 0.08, y + h / 2 - 0.55, w - 0.16, 1.1, [
        (f"SCREENSHOT {n}", dict(size=12, bold=True, color=S["red"], align=PP_ALIGN.CENTER, after=3)),
        (caption, dict(size=9.5, color=S["muted"], align=PP_ALIGN.CENTER)),
        ("(paste here, delete this box)", dict(size=8, color=S["muted"], align=PP_ALIGN.CENTER, italic=True))],
        anchor=MSO_ANCHOR.MIDDLE)
    SHOTS.append((n, caption))


def _style_chart(ch, title, size=10, legend=False, legend_pos=XL_LEGEND_POSITION.BOTTOM):
    ch.font.name, ch.font.size = S["font"], Pt(size)
    ch.font.color.rgb = S["ink"]
    ch.has_title = bool(title)
    if title:
        ch.chart_title.text_frame.text = title
        for r in ch.chart_title.text_frame.paragraphs[0].runs:
            _f(r.font, size + 1.5, True, S["ink"])
    ch.has_legend = legend
    if legend:
        ch.legend.position = legend_pos
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(size); ch.legend.font.name = S["font"]


def bar_chart(slide, x, y, w, h, cats, series, colors, title=None, fmt="0", vmin=None, vmax=None, horizontal=False,
              stacked=False, legend=None, point_colors=None, size=10, gap=60, labels=True, name=None):
    cd = CategoryChartData()
    cd.categories = cats
    for k, v in series.items():
        cd.add_series(k, v)
    if horizontal:
        kind = XL_CHART_TYPE.BAR_STACKED if stacked else XL_CHART_TYPE.BAR_CLUSTERED
    else:
        kind = XL_CHART_TYPE.COLUMN_STACKED if stacked else XL_CHART_TYPE.COLUMN_CLUSTERED
    gf = slide.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    if name:
        gf.name = name
    ch = gf.chart
    _style_chart(ch, title, size, legend if legend is not None else len(series) > 1)
    plot = ch.plots[0]
    plot.gap_width = gap
    if stacked:
        plot.overlap = 100
    if labels:
        plot.has_data_labels = True
        dl = plot.data_labels
        dl.number_format, dl.number_format_is_linked = fmt, False
        dl.font.size, dl.font.name = Pt(size - 0.5), S["font"]
        dl.position = XL_LABEL_POSITION.CENTER if stacked else XL_LABEL_POSITION.OUTSIDE_END
    for i, s in enumerate(plot.series):
        s.format.fill.solid(); s.format.fill.fore_color.rgb = colors[i % len(colors)]
        s.invert_if_negative = False
    if point_colors and len(series) == 1:
        for i, c in enumerate(point_colors):
            pt = plot.series[0].points[i]
            pt.format.fill.solid(); pt.format.fill.fore_color.rgb = c
    va = ch.value_axis
    if vmin is not None:
        va.minimum_scale = vmin
    if vmax is not None:
        va.maximum_scale = vmax
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = S["line"]
    va.format.line.fill.background()
    va.tick_labels.font.size = Pt(size - 1)
    va.tick_labels.number_format, va.tick_labels.number_format_is_linked = fmt, False
    ch.category_axis.tick_labels.font.size = Pt(size - 0.5)
    ch.category_axis.format.line.color.rgb = S["line"]
    return ch


def xy_chart(slide, x, y, w, h, series, colors, title=None, xtitle="", ytitle="", xmin=0, xmax=100, ymin=0, ymax=100,
             points=None, size=10, name=None):
    """series: {name: [(x, y), ...]} drawn as lines; points: {name: (x, y, color)} drawn as big markers."""
    cd = XyChartData()
    for k, pts in series.items():
        s = cd.add_series(k)
        for px, py in pts:
            s.add_data_point(px, py)
    for k, (px, py, _) in (points or {}).items():
        cd.add_series(k).add_data_point(px, py)
    gf = slide.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER_LINES_NO_MARKERS, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    if name:
        gf.name = name
    ch = gf.chart
    _style_chart(ch, title, size, True)
    plot = ch.plots[0]
    for i, s in enumerate(plot.series):
        if i < len(series):
            s.format.line.color.rgb = colors[i % len(colors)]
            s.format.line.width = Pt(2.5)
            s.marker.style = XL_MARKER_STYLE.NONE
            s.smooth = False
        else:
            _, _, c = list(points.values())[i - len(series)]
            s.format.line.fill.background()
            s.marker.style = XL_MARKER_STYLE.CIRCLE
            s.marker.size = 11
            s.marker.format.fill.solid(); s.marker.format.fill.fore_color.rgb = c
            s.marker.format.line.color.rgb = S["white"]
    for ax, lo, hi, tt in ((ch.value_axis, ymin, ymax, ytitle), (ch.category_axis, xmin, xmax, xtitle)):
        ax.minimum_scale, ax.maximum_scale = lo, hi
        ax.has_major_gridlines = True
        ax.major_gridlines.format.line.color.rgb = S["line"]
        ax.tick_labels.font.size = Pt(size - 1)
        ax.has_title = True
        ax.axis_title.text_frame.text = tt
        for r in ax.axis_title.text_frame.paragraphs[0].runs:
            _f(r.font, size, False, S["muted"])
    return ch


def notes(slide, who, body):
    slide.notes_slide.notes_text_frame.text = f"[{who}] {body}"
