"""Build an editable talk with a timed main route and linked evidence for discussion."""

from io import BytesIO
from pptx import Presentation
from pptx.chart.data import XyChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt
from materials import box, number
from plate import measure, wrap


def color(hex_):
    return RGBColor.from_string(hex_)


def frame(d, coords):
    x, y, w, h = map(number, coords)
    if not (0 <= x < x + w <= 1 and 0 <= y < y + h <= 1):
        raise ValueError("A presentation element exceeds this slide template")
    return (
        round(x * d.slide_width),
        round(y * d.slide_height),
        round(w * d.slide_width),
        round(h * d.slide_height),
    )


def text(d, s, name, value, coords, font, hd="243C38", bold=False):
    x, y, w, h = frame(d, coords)
    for n in range(font, max(font - 7, 10) - 1, -1):
        lines = wrap(value, n, (w / 12700 - 9) * (0.95 if bold else 1))
        if (
            lines
            and len(lines) * n * 1.20 <= h / 12700
            and all(measure(z, n) < w / 12700 - 6 for z in lines)
        ):
            break
    else:
        raise ValueError(
            f"Original slide wording does not fit its page: {name} {value}"
        )
    shape = s.shapes.add_textbox(x, y, w, h)
    shape.name = name
    t = shape.text_frame
    t.auto_size = MSO_AUTO_SIZE.NONE
    t.word_wrap = False
    t.margin_top = t.margin_bottom = Pt(2)
    t.margin_left = t.margin_right = Pt(3)
    for i, line in enumerate(lines):
        par = t.paragraphs[0] if i == 0 else t.add_paragraph()
        par.space_before = par.space_after = Pt(0)
        par.line_spacing = 1.12
        r = par.add_run()
        r.text = line
        r.font.size = Pt(n)
        r.font.bold = bold
        r.font.color.rgb = color(hd)
    return shape


def tile(d, s, coords, rgb):
    f = s.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, *frame(d, coords))
    editor_style = f._element.find(
        "{http://schemas.openxmlformats.org/presentationml/2006/main}style"
    )
    if editor_style is not None:
        f._element.remove(editor_style)
    f.fill.solid()
    f.fill.fore_color.rgb = color(rgb)
    f.line.fill.background()
    return f


def native_table(d, s, src, key, item, p):
    fields = [f["heading"] for f in item["fields"]]
    if any(not k.strip() for k in fields) or len(set(fields)) != len(fields):
        raise ValueError("The compared source columns need distinct visible headings")
    data = src.selected_rows(
        key, item["source"], {f["heading"]: f["column"] for f in item["fields"]}
    )
    if not 1 <= len(data) <= 8 or not 1 <= len(item["fields"]) <= 4:
        raise ValueError("Move dense supporting records to a separate evidence page")
    t = s.shapes.add_table(len(data) + 1, len(fields), *frame(d, p))
    t.name = key
    for i, entry in enumerate([fields, *[[r[c] for c in fields] for _, r in data]]):
        for j, value in enumerate(entry):
            c = t.table.cell(i, j)
            c.text = str(value)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            par = c.text_frame.paragraphs[0]
            par.font.size = Pt(14)
            par.font.bold = i == 0
            par.font.color.rgb = color("FFFFFF" if i == 0 else "243C38")
            c.fill.solid()
            c.fill.fore_color.rgb = color(
                "267A64" if i == 0 else "EFF5EF" if i % 2 else "FAFCF9"
            )
    return {"rows": data}


def native_xy(d, s, src, key, item, place):
    cols = {j["label"]: j["column"] for j in item["series"]}
    if "_" in cols or len(cols) != len(item["series"]) or not 1 <= len(cols) <= 4:
        raise ValueError("Chart series need distinct nonempty original labels")
    data = src.selected_rows(key, item["source"], {"_": item["x"], **cols})
    points = [number(row["_"]) for _, row in data]
    if points != sorted(set(points)) or len(points) < 2:
        raise ValueError("An XY plot needs strictly increasing original coordinates")
    xyc = XyChartData()
    actual = {}
    for name in cols:
        serie = xyc.add_series(name)
        values = [number(row[name]) for _, row in data]
        for x, val in zip(points, values):
            serie.add_data_point(x, val)
        actual[name] = values
    thing = s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER_LINES, *frame(d, place), xyc)
    thing.name = key
    chart = thing.chart
    chart.has_legend = len(cols) > 1
    if chart.has_legend:
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.font.size = Pt(10)
    for i, series in enumerate(chart.series):
        series.format.line.color.rgb = color(
            ("267A64", "416994", "A45235", "725D85")[i]
        )
        series.format.line.width = Pt(2)
    for axis in (chart.category_axis, chart.value_axis):
        axis.tick_labels.font.size = Pt(10)
    return {"x": points, "series": actual}


def source_image(d, s, src, key, item, place):
    import pymupdf

    source, caption = item["source"], item["caption"]
    if source["file"] != caption["file"] or source["page"] != caption["page"]:
        raise ValueError(
            "Use the actual PDF page and its matching original figure caption"
        )
    src.fact(key, source)
    title = src.fact(key + "-caption", caption)
    if item["figure_label"] not in title:
        raise ValueError("A supporting figure needs its original figure ID")
    with pymupdf.open(src.path(source["file"])) as doc:
        page = doc[int(source["page"]) - 1]
        pix = page.get_pixmap(
            matrix=pymupdf.Matrix(2.15, 2.15),
            clip=pymupdf.Rect(box(source["box"])),
            alpha=False,
        )
        x, y, w, h = frame(d, place)
        k = min(w / pix.width, h / pix.height)
        pw, ph = round(pix.width * k), round(pix.height * k)
        sh = s.shapes.add_picture(
            BytesIO(pix.tobytes("png")), x + (w - pw) // 2, y + (h - ph) // 2, pw, ph
        )
        sh.name = key
        return {
            "original_page": source["page"],
            "box": source["box"],
            "figure_label": item["figure_label"],
        }


def build(plan, src, out):
    p = plan["talk"]
    lead, extra = p["main"], p["appendix"]
    rows = lead + extra
    ids = [e["id"] for e in rows]
    if not lead or not extra or len(set(ids)) != len(ids):
        raise ValueError("Provide distinct main pages and at least one supporting page")
    if any(type(q.get("seconds")) is not int or q["seconds"] < 1 for q in lead):
        raise ValueError("Each announced page needs positive integral seconds")
    if any(q.get("seconds") for q in extra):
        raise ValueError(
            "Questions and evidence should not consume the requested presentation time"
        )
    if sum(q["seconds"] for q in lead) != p["seconds"]:
        raise ValueError(
            "The announced main route does not match the required speaking time"
        )
    appendices = {e["id"] for e in extra}
    if any(e.get("support") not in appendices | {None} for e in lead):
        raise ValueError("Main-slide links must point to retained evidence pages")
    incoming = {x: [e["id"] for e in lead if e.get("support") == x] for x in appendices}
    if any(not z for z in incoming.values()):
        raise ValueError(
            "Every supporting page needs an attainable main-route question"
        )
    for e in extra:
        if e.get("return") not in incoming[e["id"]]:
            raise ValueError(
                "A supporting page must return to a main slide that links to it"
            )
    theme = plan.get("template")
    d = Presentation(src.path(theme)) if theme else Presentation()
    if theme:
        for i in list(d.slides._sldIdLst):
            d.part.drop_rel(i.rId)
            d.slides._sldIdLst.remove(i)
    else:
        size = plan.get("size_inches", [13.333333, 7.5])
        d.slide_width, d.slide_height = [Inches(number(v)) for v in size]

    actual = {}
    route = []
    buttons = []
    time = 0
    for i, entry in enumerate(rows):
        key = entry["id"]
        facts = src.sources("support-for-" + key, entry["source"])
        master, layout = entry.get("layout", [0, 6])
        slide = d.slides.add_slide(d.slide_masters[master].slide_layouts[layout])
        for shape in list(slide.shapes):
            if shape.is_placeholder and shape.has_text_frame and not shape.text.strip():
                shape._element.getparent().remove(shape._element)
        if not theme:
            slide.background.fill.solid()
            slide.background.fill.fore_color.rgb = color("F8FBF6")
        actual[key] = slide
        tile(d, slide, (0.052, 0.061, 0.898, 0.129), "E5F0E7")
        text(
            d,
            slide,
            "Research claim",
            entry["claim"],
            (0.07, 0.088, 0.84, 0.085),
            30,
            "24433C",
            True,
        )
        item = entry.get("visual")
        visible = None
        if item:
            place = (0.062, 0.283, 0.545, 0.454)
            tile(d, slide, place, "FFFFFF")
            draw = {"table": native_table, "xy": native_xy, "pdf": source_image}[
                item["type"]
            ]
            visible = draw(d, slide, src, key + "-native-evidence", item, place)
            text(
                d,
                slide,
                "Units or source",
                item["caption_summary"],
                (0.064, 0.223, 0.562, 0.045),
                13,
            )
            tile(d, slide, (0.647, 0.283, 0.303, 0.453), "EAF3EA")
            text(
                d,
                slide,
                "Narrative",
                entry["visible"],
                (0.664, 0.315, 0.273, 0.365),
                19,
            )
        else:
            tile(d, slide, (0.065, 0.286, 0.88, 0.275), "EEF4EC")
            text(
                d,
                slide,
                "Narrative",
                entry["visible"],
                (0.077, 0.323, 0.848, 0.192),
                23,
            )
        if entry.get("boundary"):
            text(
                d,
                slide,
                "Applicability",
                entry["boundary"],
                (0.067, 0.758, 0.87, 0.065),
                14,
                "267A64",
                True,
            )
        text(
            d,
            slide,
            "Original evidence credit",
            entry["credit"],
            (0.068, 0.901, 0.527, 0.041),
            12,
            "556E66",
        )
        if key in appendices:
            clock = "提问时打开"
            target = entry["return"]
            button_label = entry.get("return_text", "返回正文")
            note_end = time
        else:
            note_end = time + entry["seconds"]
            clock = f"{time // 60}:{time % 60:02d}–{note_end // 60}:{note_end % 60:02d}"
            target = entry.get("support")
            button_label = entry.get("support_text", "打开补充证据")
        if target:
            tile(d, slide, (0.606, 0.88, 0.342, 0.067), "E7EFE3")
            sh = text(
                d,
                slide,
                "Evidence navigation",
                button_label,
                (0.621, 0.897, 0.312, 0.042),
                13,
                "266657",
                True,
            )
            buttons.append((key, sh, target))
        note = slide.notes_slide.notes_text_frame
        if not entry["spoken"].strip():
            raise ValueError("Supply real speaker notes for each retained page")
        more = [entry[k] for k in ("transition", "question", "answer") if entry.get(k)]
        note.text = "\n".join([p["audience"] + " · " + clock, entry["spoken"], *more])
        row = {
            "id": key,
            "page": i + 1,
            "claim": entry["claim"],
            "supplemental": key in appendices,
            "references": entry["source"],
            "visible_evidence": visible,
            "link": target,
        }
        if key not in appendices:
            row.update(start=time, end=note_end)
            time = note_end
        route.append(row)
    for key, shape, target in buttons:
        shape.click_action.target_slide = actual[target]
    d.save(out)
    reopened = Presentation(out)
    pages = {page.slide_id: j for j, page in enumerate(reopened.slides, start=1)}
    for key, _, target in buttons:
        page = reopened.slides[ids.index(key)]
        link = next(s for s in page.shapes if s.name == "Evidence navigation")
        if pages[link.click_action.target_slide.slide_id] != ids.index(target) + 1:
            raise ValueError(
                "The native PowerPoint link did not survive a save and reopen"
            )
    return {
        "audience": p["audience"],
        "goal": p["goal"],
        "main_seconds": time,
        "talk_pages": route,
    }
