"""Compose native evidence-led academic pages with measured reader and speaker constraints."""

from io import BytesIO
from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_AUTO_SIZE, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt
from originals import numeric
from drawing import lines, width


def rgb(x):
    return RGBColor.from_string(x)


def coord(d, frame):
    x, y, w, h = map(numeric, frame)
    if not (0 <= x < x + w <= 1.00001 and 0 <= y < y + h <= 1.00001):
        raise ValueError("The object exceeds the required native slide size")
    return [
        round(s * v)
        for s, v in zip(
            (d.slide_width, d.slide_height, d.slide_width, d.slide_height), (x, y, w, h)
        )
    ]


def text(d, s, name, phrase, frame, font=20, color="203C3B", bold=False):
    if not phrase:
        return
    x, y, w, h = coord(d, frame)
    for n in range(font, max(9, font - 6) - 1, -1):
        seq = lines(phrase, n, w / 12700 - 6)
        if (
            len(seq) * n * 1.22 <= h / 12700
            and max(width(s, n) for s in seq) <= w / 12700 - 5
        ):
            break
    else:
        raise ValueError("Slide text exceeds the allowed reading area")
    shape = s.shapes.add_textbox(x, y, w, h)
    shape.name = name
    f = shape.text_frame
    f.word_wrap = False
    f.auto_size = MSO_AUTO_SIZE.NONE
    f.margin_top = f.margin_bottom = Pt(1)
    f.margin_left = f.margin_right = Pt(2)
    for i, line in enumerate(seq):
        p = f.paragraphs[0] if i == 0 else f.add_paragraph()
        p.space_before = p.space_after = Pt(0)
        p.line_spacing = 1.14
        run = p.add_run()
        run.text = line
        run.font.size = Pt(n)
        run.font.color.rgb = rgb(color)
        run.font.bold = bold
    return shape


def fill(d, s, r, color):
    tile = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, *coord(d, r))
    sty = tile._element.find(
        "{http://schemas.openxmlformats.org/presentationml/2006/main}style"
    )
    if sty is not None:
        tile._element.remove(sty)
    tile.fill.solid()
    tile.fill.fore_color.rgb = rgb(color)
    tile.line.fill.background()
    return tile


def picture(d, s, ev, src, key, r):
    import pymupdf

    ref = ev["source"]
    src.at(key, ref)
    cite = src.refs(key + "-caption", ev["caption"])
    if ev.get("figure_id") and not any(
        isinstance(v, str) and ev["figure_id"] in v for v in cite
    ):
        raise ValueError("The original figure caption must identify this panel")
    with pymupdf.open(src.file(ref["file"])) as doc:
        pg = doc[int(ref["page"]) - 1]
        pix = pg.get_pixmap(
            clip=pymupdf.Rect(ref["box"]), matrix=pymupdf.Matrix(2.2, 2.2), alpha=False
        )
        x, y, w, h = coord(d, r)
        f = min(w / pix.width, h / pix.height)
        size = (round(pix.width * f), round(pix.height * f))
        sh = s.shapes.add_picture(
            BytesIO(pix.tobytes("png")),
            x + (w - size[0]) // 2,
            y + (h - size[1]) // 2,
            *size,
        )
        sh.name = key
    return ref


def table(d, s, ev, src, key, r):
    spec = ev["table"]
    actual = src.table(spec)
    rows = ev.get("rows", list(actual))
    fields = ev["fields"]
    if (
        len(set(rows)) != len(rows)
        or not 1 <= len(rows) <= 8
        or not 1 <= len(fields) <= 5
        or set(rows) - actual.keys()
    ):
        raise ValueError("Select a readable set of physically sourced table rows")
    values = [[src.cell(key, spec, i, z["field"]) for z in fields] for i in rows]
    t = s.shapes.add_table(len(values) + 1, len(fields), *coord(d, r))
    t.name = key
    for i, row in enumerate([[x["heading"] for x in fields], *values]):
        for j, v in enumerate(row):
            c = t.table.cell(i, j)
            c.text = str(v)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            p0 = c.text_frame.paragraphs[0]
            p0.font.size = Pt(14)
            p0.font.bold = i == 0
            p0.font.color.rgb = rgb("FAFCF8" if i == 0 else "203C3B")
            c.fill.solid()
            c.fill.fore_color.rgb = rgb(
                "267A64" if i == 0 else "EDF5EC" if i % 2 else "FAFCF8"
            )
    return {"data": values, "rows": rows}


def chart(d, s, ev, src, key, r):
    spec = ev["table"]
    all_ = src.table(spec)
    ids = ev.get("rows", list(all_))
    if not ids or len(ids) != len(set(ids)) or set(ids) - all_.keys():
        raise ValueError("Chart asks for absent or duplicated original rows")
    labels = [str(src.cell(key, spec, i, ev["category"])) for i in ids]
    kind = ev.get("chart", "column")
    positions = None
    if kind == "xy":
        suffix = ev.get("x_suffix", "")
        if suffix and any(not label.endswith(suffix) for label in labels):
            raise ValueError("An original coordinate does not carry the named unit")
        positions = [numeric(label.removesuffix(suffix)) for label in labels]
        if positions != sorted(set(positions)):
            raise ValueError(
                "XY rows need distinct original positions in ascending order"
            )
        data = XyChartData()
    else:
        data = CategoryChartData()
        data.categories = labels
    vals = {}
    for row in ev["series"]:
        title = row["label"]
        grain = [numeric(src.cell(key, spec, i, row["field"])) for i in ids]
        if title in vals:
            raise ValueError("Native chart series names must be distinct")
        if positions is None:
            data.add_series(title, grain)
        else:
            series = data.add_series(title)
            for x, y in zip(positions, grain):
                series.add_data_point(x, y)
        vals[title] = grain
    form = {
        "column": XL_CHART_TYPE.COLUMN_CLUSTERED,
        "line": XL_CHART_TYPE.LINE_MARKERS,
        "xy": XL_CHART_TYPE.XY_SCATTER_LINES,
    }[kind]
    t = s.shapes.add_chart(form, *coord(d, r), data)
    t.name = key
    c = t.chart
    c.has_legend = len(vals) > 1
    if c.has_legend:
        c.legend.position = XL_LEGEND_POSITION.BOTTOM
        c.legend.font.size = Pt(11)
    c.category_axis.tick_labels.font.size = Pt(11)
    c.value_axis.tick_labels.font.size = Pt(11)
    if (
        form == XL_CHART_TYPE.COLUMN_CLUSTERED
        and min(v for r0 in vals.values() for v in r0) >= 0
    ):
        c.value_axis.minimum_scale = 0
    for jo, z in enumerate(c.series):
        color = rgb(("267A64", "416794", "A75C36", "775884")[jo % 4])
        if form == XL_CHART_TYPE.COLUMN_CLUSTERED:
            z.format.fill.solid()
            z.invert_if_negative = False
            z.format.fill.fore_color.rgb = color
        else:
            z.format.line.color.rgb = color
            z.format.line.width = Pt(2)
    return {
        "labels": labels,
        "series": vals,
        **({"x_values": positions} if positions is not None else {}),
    }


def build(p, src, out):
    theme = p.get("template")
    d = Presentation(src.file(theme)) if theme else Presentation()
    if not theme:
        w, h = p.get("size_inches", [13.333, 7.5])
        d.slide_width, d.slide_height = Inches(w), Inches(h)
    for item in list(d.slides._sldIdLst):
        d.part.drop_rel(item.rId)
        d.slides._sldIdLst.remove(item)
    brief = p["talk"]
    cards = brief["pages"]
    if (
        not cards
        or not any(x.get("figure") for x in cards)
        or len({r["id"] for r in cards}) != len(cards)
    ):
        raise ValueError(
            "Provide distinct pages and at least one directly sourced visual"
        )
    t = 0
    notes = []
    selected = set()
    for j, page in enumerate(cards, 1):
        key = page["id"]
        if not set(page.get("requires", [])) <= selected:
            raise ValueError(
                "Put the supporting definition before its dependent result"
            )
        selected.add(key)
        evidence = src.refs(key, page["source"])
        sec = int(page["seconds"])
        if sec <= 0 or t + sec > brief["budget"]:
            raise ValueError("The actual notes plan exceeds the requested talk length")
        mi, lay = page.get("layout", [0, 6])
        s = d.slides.add_slide(d.slide_masters[mi].slide_layouts[lay])
        for e in list(s.shapes):
            if e.is_placeholder and e.has_text_frame and not e.text.strip():
                e._element.getparent().remove(e._element)
        if not theme:
            s.background.fill.solid()
            s.background.fill.fore_color.rgb = rgb("F8FBF7")
        fill(d, s, [0.048, 0.062, 0.907, 0.135], "EDF4EC")
        text(
            d,
            s,
            "Research claim",
            page["claim"],
            [0.07, 0.085, 0.856, 0.104],
            30,
            "203C3B",
            True,
        )
        evidence_area = page.get("figure")
        rendered = None
        if evidence_area:
            default = [0.06, 0.28, 0.573, 0.465]
            rect = evidence_area.get("rect", default)
            fill(d, s, rect, "FFFFFF")
            render = {"chart": chart, "table": table, "paper": picture}[
                evidence_area["type"]
            ]
            rendered = render(d, s, evidence_area, src, key + "-evidence", rect)
            text(
                d,
                s,
                "Evidence unit",
                evidence_area.get("units"),
                [0.061, 0.222, 0.582, 0.05],
                13,
            )
            info = [0.66, 0.278, 0.289, 0.466]
            fill(d, s, info, "E7F2EA")
            text(d, s, "How to read", page["explain"], [0.682, 0.31, 0.237, 0.348], 19)
        else:
            fill(d, s, [0.065, 0.265, 0.88, 0.45], "E7F2EA")
            text(
                d,
                s,
                "Evidence interpretation",
                page["explain"],
                [0.088, 0.32, 0.815, 0.34],
                22,
            )
        if page.get("limit"):
            fill(d, s, [0.06, 0.772, 0.891, 0.088], "E6F0E7")
            text(
                d,
                s,
                "Scope",
                page["limit"],
                [0.07, 0.784, 0.866, 0.07],
                15,
                "267A64",
                True,
            )
        fill(d, s, [0.06, 0.902, 0.891, 0.056], "F0F4EF")
        text(
            d,
            s,
            "Source citation",
            page["credit"],
            [0.067, 0.91, 0.852, 0.04],
            12,
            "4D6864",
        )
        speech = page["speaker"]
        if not speech.strip():
            raise ValueError("Give each page its actual speaker notes")
        note = s.notes_slide.notes_text_frame
        phrases = [
            f"{brief['audience']} · {t // 60}:{t % 60:02d}–{(t + sec) // 60}:{(t + sec) % 60:02d}",
            speech,
        ]
        phrases.extend(
            page[x] for x in ("transition", "question", "answer") if page.get(x)
        )
        note.text = "\n".join(phrases)
        notes.append(
            {
                "slide": j,
                "claim": page["claim"],
                "start_second": t,
                "end_second": t + sec,
                "sources": page["source"],
                "actual_values": rendered,
            }
        )
        t += sec
    if brief.get("exact") and t != brief["budget"]:
        raise ValueError("The briefing must fill the specified speaking budget")
    d.save(out)
    return {
        "audience": brief["audience"],
        "goal": brief["goal"],
        "planned_seconds": t,
        "pages": notes,
    }
