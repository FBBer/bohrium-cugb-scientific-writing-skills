"""Build native slides that lead with scoped research claims and show the supporting records."""

from io import BytesIO
from pptx import Presentation
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.chart.data import CategoryChartData
from pptx.util import Pt, Inches
from pptx.enum.text import PP_ALIGN, MSO_AUTO_SIZE, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor
from sourceio import number
import math


def rgb(s):
    return RGBColor.from_string(s)


PAL = ["277A64", "3A6290", "9E532E", "796581"]


def coords(pr, r):
    x, y, w, h = map(number, r)
    if not (0 <= x < x + w <= 1.00001 and 0 <= y < y + h <= 1.00001):
        raise ValueError("Visual object runs outside the required original canvas")
    return tuple(
        round(z * pr.slide_width) if i in (0, 2) else round(z * pr.slide_height)
        for i, z in enumerate((x, y, w, h))
    )


def text(pr, sl, n, content, r, size, ink="203C3B", bold=False, center=False):
    from vectorpage import wrap

    if content is None or not str(content).strip():
        return
    X, Y, W, H = coords(pr, r)
    for fs in range(size, max(10, size - 6) - 1, -1):
        lines = wrap(content, W / 12700 - 5, fs)
        if len(lines) * fs * 1.18 <= H / 12700:
            break
    else:
        raise ValueError("Shorten or enlarge the slide object " + n)
    sh = sl.shapes.add_textbox(X, Y, W, H)
    sh.name = n
    frame = sh.text_frame
    frame.word_wrap = False
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.margin_left = frame.margin_right = Pt(2)
    frame.margin_top = frame.margin_bottom = Pt(1)
    for i, line in enumerate(lines):
        para = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        para.space_before = Pt(0)
        para.space_after = Pt(0)
        para.line_spacing = 1.12
        if center:
            para.alignment = PP_ALIGN.CENTER
        run = para.add_run()
        run.text = line
        run.font.size = Pt(fs)
        run.font.bold = bold
        run.font.color.rgb = rgb(ink)
    return sh


def dark_layout(slide, mode):
    if mode in ("dark", "light"):
        return mode == "dark"
    if mode != "auto":
        raise ValueError("Template contrast mode must be auto, dark or light")
    for part in (slide, slide.slide_layout, slide.slide_layout.slide_master):
        color = part._element.xpath("./p:cSld/p:bg/p:bgPr/a:solidFill/a:srgbClr/@val")
        if color:
            channels = [int(color[0][i : i + 2], 16) / 255 for i in (0, 2, 4)]
            bulk = sum(
                w * (x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4)
                for x, w in zip(channels, (0.2126, 0.7152, 0.0722))
            )
            return bulk < 0.22
    return False


def block(pr, sl, r, fill):
    sh = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, *coords(pr, r))
    style = sh._element.find(
        "{http://schemas.openxmlformats.org/presentationml/2006/main}style"
    )
    if style is not None:
        sh._element.remove(style)
    sh.fill.solid()
    sh.fill.fore_color.rgb = rgb(fill)
    sh.line.fill.background()
    return sh


def source_rows(sources, key, v):
    d = v["source_table"]
    actual = sources.table(d)
    seen = []
    for i, row in actual.items():
        if all(str(row[k]) == str(term) for k, term in v.get("where", {}).items()):
            seen.append(i)
    chosen = v.get("rows", seen)
    if len(set(chosen)) != len(chosen) or not chosen or not set(chosen) <= set(seen):
        raise ValueError(
            "Source chart or table requests duplicate or out-of-scope rows"
        )
    return d, chosen


def native_chart(pr, sl, k, v, L):
    d, rows = source_rows(L, k, v)
    chart = CategoryChartData()
    chart.categories = [str(L.cell(k, d, i, v["category"])) for i in rows]
    vals = {}
    for ser in v["series"]:
        n = ser["name"]
        if n in vals:
            raise ValueError("Displayed series name must be unique")
        vals[n] = [number(L.cell(k, d, i, ser["field"])) for i in rows]
        chart.add_series(n, vals[n])
    typ = {
        "column": XL_CHART_TYPE.COLUMN_CLUSTERED,
        "line": XL_CHART_TYPE.LINE_MARKERS,
    }[v.get("style", "column")]
    obj = sl.shapes.add_chart(
        typ, *coords(pr, v.get("rect", [0.065, 0.28, 0.573, 0.46])), chart
    )
    obj.name = k
    c = obj.chart
    c.has_legend = len(v["series"]) > 1
    if c.has_legend:
        c.legend.position = XL_LEGEND_POSITION.BOTTOM
        c.legend.font.size = Pt(11)
    c.category_axis.tick_labels.font.size = Pt(11)
    c.value_axis.tick_labels.font.size = Pt(11)
    if typ == XL_CHART_TYPE.COLUMN_CLUSTERED:
        data = [v for series in vals.values() for v in series]
        if min(data) >= 0:
            c.value_axis.minimum_scale = 0
        elif max(data) <= 0:
            c.value_axis.maximum_scale = 0
    for j, s in enumerate(c.series):
        if typ == XL_CHART_TYPE.COLUMN_CLUSTERED:
            s.invert_if_negative = False
            s.format.fill.solid()
            s.format.fill.fore_color.rgb = rgb(PAL[j % len(PAL)])
        else:
            s.format.line.color.rgb = rgb(PAL[j % len(PAL)])
            s.format.line.width = Pt(2)
    return vals


def native_table(pr, sl, k, v, L):
    d, rows = source_rows(L, k, v)
    titles = v["columns"]
    if len(titles) > 5 or len(rows) > 9:
        raise ValueError("Show an evidence table manageable at projection size")
    vals = [[L.cell(k, d, i, j["field"]) for j in titles] for i in rows]
    shape = sl.shapes.add_table(
        1 + len(rows), len(titles), *coords(pr, v.get("rect", [0.07, 0.29, 0.55, 0.43]))
    )
    shape.name = k
    for y, row in enumerate([[r["label"] for r in titles], *vals]):
        for x, value in enumerate(row):
            cell = shape.table.cell(y, x)
            cell.text = str(value)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            pa = cell.text_frame.paragraphs[0]
            pa.font.size = Pt(15 if len(titles) < 5 else 12)
            pa.font.bold = y == 0
            pa.font.color.rgb = rgb("FFFFFF" if y == 0 else "203C3B")
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(
                "267A64" if y == 0 else "ECF3EE" if y % 2 else "FAFCFA"
            )
    return vals


def image_crop(pr, sl, k, v, L):
    import pymupdf

    source = v["source"]
    L.take(k, source)
    L.refs(k + "-caption", v["caption_source"])
    with pymupdf.open(L.path(source["file"])) as d:
        page = d[int(source["page"]) - 1]
        r = page.get_pixmap(
            clip=pymupdf.Rect(source["box"]),
            matrix=pymupdf.Matrix(2.3, 2.3),
            alpha=False,
        )
        x, y, w, h = coords(pr, v.get("rect", [0.064, 0.267, 0.575, 0.46]))
        z = min(w / r.width, h / r.height)
        shape = sl.shapes.add_picture(
            BytesIO(r.tobytes("png")),
            x + round((w - r.width * z) / 2),
            y + round((h - r.height * z) / 2),
            round(r.width * z),
            round(r.height * z),
        )
        shape.name = k
    return source


def build(p, sources, out):
    src = p.get("template")
    pr = Presentation(sources.path(src)) if src else Presentation()
    if not src:
        w, h = p.get("size_inches", [13.333, 7.5])
        pr.slide_width, pr.slide_height = Inches(w), Inches(h)
    for node in list(pr.slides._sldIdLst):
        pr.part.drop_rel(node.rId)
        pr.slides._sldIdLst.remove(node)
    path = p["briefing"]
    prescribed = path["pages"]
    if not prescribed or not any(q.get("visual") for q in prescribed):
        raise ValueError(
            "Provide a slide supporting the talk with an actual native chart, table or original figure"
        )
    budget = int(path["seconds"])
    records = []
    elapsed = 0
    for item in prescribed:
        n = item["id"]
        cite = item["evidence"]
        sources.refs(n, cite)
        t = int(item["seconds"])
        if t <= 0 or elapsed + t > budget:
            raise ValueError("The specified speaking route exceeds the available time")
        mi, idx = item.get("layout", [0, 6])
        sl = pr.slides.add_slide(pr.slide_masters[mi].slide_layouts[idx])
        for a in list(sl.shapes):
            if a.is_placeholder and a.has_text_frame and not a.text.strip():
                a._element.getparent().remove(a._element)
        if not src:
            sl.background.fill.solid()
            sl.background.fill.fore_color.rgb = rgb("F9FBF8")
        dark = dark_layout(sl, p.get("contrast", "auto"))
        primary = "F3F7F4" if dark else "203C3B"
        secondary = "CCDCD4" if dark else "536B67"
        accent = "A5DCC1" if dark else "267A64"
        block(pr, sl, [0.055, 0.065, 0.012, 0.102], accent)
        text(
            pr,
            sl,
            "Single research claim",
            item["claim"],
            [0.083, 0.067, 0.849, 0.15],
            32,
            primary,
            True,
        )
        vis = item.get("visual")
        payload = None
        if vis:
            typ = vis["kind"]
            render = {
                "chart": native_chart,
                "table": native_table,
                "paper-panel": image_crop,
            }[typ]
            if typ == "chart" and dark:
                block(pr, sl, vis.get("rect", [0.065, 0.28, 0.573, 0.46]), "FAFCFA")
            payload = render(pr, sl, n + "-evidence", vis, sources)
            text(
                pr,
                sl,
                "Panel quantity",
                vis.get("unit_label"),
                [0.065, 0.223, 0.552, 0.053],
                13,
                secondary,
            )
            block(pr, sl, [0.666, 0.27, 0.276, 0.43], "EAF2EC")
            text(
                pr,
                sl,
                "Interpretation",
                item.get("detail"),
                [0.687, 0.316, 0.228, 0.315],
                21,
            )
        else:
            block(pr, sl, [0.06, 0.242, 0.884, 0.41], "EAF2EC")
            text(
                pr,
                sl,
                "Interpretation",
                item.get("detail"),
                [0.091, 0.30, 0.801, 0.264],
                25,
            )
        if item.get("boundary"):
            text(
                pr,
                sl,
                "Evidence boundary",
                item["boundary"],
                [0.067, 0.766, 0.855, 0.10],
                17,
                accent,
                True,
            )
        text(
            pr,
            sl,
            "Source credit",
            item["credit"],
            [0.067, 0.914, 0.861, 0.047],
            11,
            secondary,
        )
        note = sl.notes_slide.notes_text_frame
        talk = item["remarks"]
        if not talk.strip():
            raise ValueError("Provide a speaking note for each main claim")
        utter = [
            f"{path['audience']} ·  {elapsed // 60}:{elapsed % 60:02}–{(elapsed + t) // 60}:{(elapsed + t) % 60:02}",
            talk,
        ]
        for k in ("transition", "question", "answer"):
            if item.get(k):
                utter.append(item[k])
        note.text = "\n".join(utter)
        records.append(
            {
                "page": len(records) + 1,
                "id": n,
                "claim": item["claim"],
                "start_second": elapsed,
                "end_second": elapsed + t,
                "source": cite,
                "native_data": payload,
                "question": item.get("question"),
                "answer": item.get("answer"),
            }
        )
        elapsed += t
    if path.get("require_exact_time") and elapsed != budget:
        raise ValueError("Plan must equal the requested clock time")
    pr.save(out)
    check = Presentation(out)
    if len(check.slides) != len(records):
        raise ValueError("Missing output page")
    return {
        "audience": path["audience"],
        "purpose": path["goal"],
        "page_count": len(records),
        "budget_seconds": budget,
        "planned_seconds": elapsed,
        "claims": records,
    }
