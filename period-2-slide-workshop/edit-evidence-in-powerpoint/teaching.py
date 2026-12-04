"""Make a small, openly specified teaching source. It has no connection to the organizer's fixed cases."""

from pathlib import Path

from copy import deepcopy

import csv, json, subprocess, shutil

from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

from pptx import Presentation

from pptx.chart.data import CategoryChartData

from pptx.enum.chart import XL_CHART_TYPE

from pptx.enum.text import PP_ALIGN

from pptx.util import Inches, Pt

from pptx.dml.color import RGBColor

from pptx.oxml.xmlchemy import OxmlElement

from pptx.oxml.ns import qn

from core import *


def fontname():
    try:
        return (
            subprocess.check_output(
                ["fc-match", "-f", "%{family}", "sans-serif:lang=zh-cn"], text=True
            )
            .split(",")[0]
            .strip()
            or "Arial"
        )
    except (OSError, subprocess.CalledProcessError):
        return "Arial"


def runfont(r, size, ink="163E48", bold=False):
    r.font.size = Pt(size)
    r.font.name = fontname()
    r.font.bold = bold
    r.font.color.rgb = RGBColor.from_string(ink)
    rp = r._r.get_or_add_rPr()
    face = OxmlElement("a:ea")
    face.set("typeface", fontname())
    rp.append(face)


def body(slide, box, lines, size=21, name="Field text"):
    x = slide.shapes.add_textbox(*[Pt(v) for v in box])
    x.name = name
    x.text_frame.word_wrap = True
    x.text_frame.margin_left = x.text_frame.margin_right = Pt(0)
    x.text_frame.margin_top = Pt(0)
    for i, line in enumerate(lines):
        p = x.text_frame.paragraphs[0] if i == 0 else x.text_frame.add_paragraph()
        for j, t in enumerate(line if isinstance(line, list) else [line]):
            r = p.add_run()
            r.text = t
            runfont(r, size, "9C523B" if j == 1 else "163E48", j == 1)
    return x


def custom_template(dest, width, height, names, accent="246965", mark="Field seminar"):
    p = Presentation()
    p.slide_width = Inches(width)
    p.slide_height = Inches(height)
    W = p.slide_width
    H = p.slide_height
    for ix, title in zip((1, 2), names):
        l = p.slide_layouts[ix]
        l._element.cSld.set("name", title)
        ph = l.placeholders.get(idx=0)
        ph.left = int(0.066 * W)
        ph.top = int(0.063 * H)
        ph.width = int(0.87 * W)
        ph.height = int(0.125 * H)
        for q in l.placeholders:
            if q.placeholder_format.idx == 1:
                q.left = int(0.066 * W)
                q.top = int((0.22 if ix == 1 else 0.25) * H)
                q.width = int(0.865 * W)
                q.height = int((0.61 if ix == 1 else 0.58) * H)
    l = p.slide_layouts[5]
    l._element.cSld.set("name", "Source title")
    ph = l.placeholders.get(idx=0)
    ph.left = int(0.066 * W)
    ph.top = int(0.063 * H)
    ph.width = int(0.87 * W)
    ph.height = int(0.125 * H)
    s = p.slides.add_slide(l)
    foot = body(
        s,
        [0.066 * W / 12700, 0.927 * H / 12700, 0.80 * W / 12700, 0.045 * H / 12700],
        [mark],
        10,
        "Template imprint",
    )
    p.slide_master._element.cSld.spTree.append(deepcopy(foot._element))
    pr = p.slides._sldIdLst[0]
    p.part.drop_rel(pr.rId)
    p.slides._sldIdLst.remove(pr)
    p.save(dest)
    pack = Package(dest)
    pres = pack.primary()
    main = pack.xml(pres)
    m = pack.dest(pres, getxml(main, "./p:sldMasterIdLst/p:sldMasterId")[0].get(tag("r:id")))
    tree = pack.xml(m)
    # Keep the master's own native title styling active after PowerPoint resolves inheritances.
    title = getxml(tree, "./p:txStyles/p:titleStyle/a:lvl1pPr")[0]
    title.set("algn", "l")
    style = title.find(tag("a:defRPr"))
    style.set("sz", "3100")
    style.set("b", "1")
    for a in list(style):
        if E.QName(a).localname in ("solidFill", "latin", "ea", "cs"):
            style.remove(a)
    solid = E.SubElement(style, tag("a:solidFill"))
    E.SubElement(solid, tag("a:srgbClr"), val="163E48")
    for k in ("latin", "ea", "cs"):
        E.SubElement(style, tag("a:" + k), typeface=fontname())
    pack.set(m, tree)
    th = next(resolve(m, r.get("Target")) for r in pack.connections(m) if relkind(r) == "theme")
    theme = pack.xml(th)
    a = getxml(theme, ".//a:clrScheme/a:accent1/*")[0]
    a.set("val", accent)
    for a in getxml(theme, ".//a:majorFont/a:latin|.//a:minorFont/a:latin"):
        a.set("typeface", fontname())
    pack.set(th, theme)
    pack.save(dest)


def plot(pg, rect, cats, ys, title="Reading (mm)"):
    data = CategoryChartData()
    data.categories = cats
    data.add_series("Reading", ys)
    sh = pg.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, *[Pt(a) for a in rect], data)
    sh.name = "Measured values"
    ch = sh.chart
    ch.has_legend = False
    ch.has_title = True
    ch.chart_title.text_frame.text = title
    ch.value_axis.tick_labels.font.size = Pt(11)
    ch.category_axis.tick_labels.font.size = Pt(12)
    ser = ch.series[0]
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = RGBColor.from_string("277773")
    ser.format.line.color.rgb = RGBColor.from_string("277773")
    return sh


def table(pg, rect, cats, ys):
    s = pg.shapes.add_table(4, 2, *[Pt(t) for t in rect])
    s.name = "Observation table"
    for i, row in enumerate([("Station", "Reading (mm)"), *zip(cats, ys)]):
        for j, val in enumerate(row):
            cell = s.table.cell(i, j)
            cell.text = str(val)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor.from_string(
                "246965" if not i else ("E3EFEA" if i % 2 else "F4F8F5")
            )
            for r in cell.text_frame.paragraphs[0].runs:
                runfont(r, 16, "FFFFFF" if not i else "163E48", not i)
    return s


def original_deck(root, wide=False, alternate=False):
    dest = root / "draft.pptx"
    custom_template(
        dest,
        13.3333 if wide else 10,
        7.5,
        ["Lab body", "Lab evidence"],
        "246965",
        "Observations laboratory",
    )
    doc = Presentation(dest)
    layout = doc.slide_layouts[5]
    W = doc.slide_width / 12700
    H = doc.slide_height / 12700
    cats = ["A", "B", "C"] if not alternate else ["East", "Bench 2", "North"]
    vals = [7, 18, 14] if not alternate else [2, 3, 5]
    pages = []
    s = doc.slides.add_slide(layout)
    s.shapes.title.text = "水位尺复核" if not alternate else "Offset measurements"
    intro = "B 站读数" if not alternate else "The second offset"
    tx = body(
        s,
        [0.067 * W, 0.32 * H, 0.36 * W, 0.24 * H],
        [[intro, "为 18" if not alternate else " is 3", " mm。" if not alternate else " mm."]],
        21,
        "Reading statement",
    )
    ch = plot(s, [0.445 * W, 0.22 * H, 0.48 * W, 0.53 * H], cats, vals)
    s.notes_slide.notes_text_frame.text = (
        "Check the intermediate reading against the original field sheet."
    )
    pages.append({"title": s.shapes.title.shape_id, "text": tx.shape_id, "chart": ch.shape_id})
    s = doc.slides.add_slide(layout)
    s.shapes.title.text = "逐站读数" if not alternate else "Readings by station"
    tb = table(s, [0.22 * W, 0.25 * H, 0.56 * W, 0.46 * H], cats, vals)
    s.notes_slide.notes_text_frame.text = "Read rows in their original station order."
    pages.append({"title": s.shapes.title.shape_id, "table": tb.shape_id})
    s = doc.slides.add_slide(layout)
    s.shapes.title.text = "观测与外推的边界" if not alternate else "Limits of the observation"
    tx = body(
        s,
        [0.067 * W, 0.30 * H, 0.36 * W, 0.3 * H],
        [
            "本次记录只涵盖三个测点。"
            if not alternate
            else "The record covers the three observed sites."
        ],
        22,
        "Scope of observations",
    )
    im = Image.new("RGB", (600, 260), "#f5f5ed")
    pen = ImageDraw.Draw(im)
    pts = [(60, 156), (270, 95), (520, 141)]
    pen.line(pts, fill="#3a716c", width=5)
    try:
        font_path = subprocess.check_output(
            ["fc-match", "-f", "%{file}", "sans-serif"], text=True
        ).strip()
        label_font = ImageFont.truetype(font_path, 24)
    except (OSError, subprocess.CalledProcessError):
        label_font = ImageFont.load_default()
    for j, (x, y) in enumerate(pts):
        pen.ellipse((x - 9, y - 9, x + 9, y + 9), fill="#9c5d43")
        pen.text((x - 7, y + 13), "ABC"[j], fill="#234c48", font=label_font)
    buf = BytesIO()
    im.save(buf, "PNG")
    buf.seek(0)
    pic = s.shapes.add_picture(buf, Pt(0.46 * W), Pt(0.30 * H), width=Pt(0.45 * W))
    pic.name = "Schematic field transect"
    s.notes_slide.notes_text_frame.text = (
        "The line locates stations schematically. It is not an interpolated measurement."
    )
    pages.append({"title": s.shapes.title.shape_id, "text": tx.shape_id, "picture": pic.shape_id})
    doc.save(dest)
    return pages, [0.047 * W, 0.19 * H, 0.91 * W, 0.66 * H]


def case(root, n, kind):
    root.mkdir(parents=True, exist_ok=True)
    writej(
        root / "case.json",
        {
            "case_id": f"teaching-{n}-{kind}",
            "output_contract": {
                "type": "object",
                "required": [
                    "case_id",
                    "status",
                    "main_result",
                    "sources",
                    "artifacts",
                    "uncertainty",
                ],
                "properties": {
                    "case_id": {"const": f"teaching-{n}-{kind}"},
                    "status": {"enum": ["success", "partial"]},
                    "sources": {"type": "array", "minItems": 1},
                    "main_result": {"type": "object", "required": ["file", "pages"]},
                },
            },
        },
    )


def teaching(n, dest, other=False):
    root = dest / "input"
    case(root, n, "secondary" if other else "primary")
    objs, fr = original_deck(root, wide=other, alternate=other)
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "复核数据"
    ws.append(["Station", "Corrected mm"])
    ws.append(["A", 7] if not other else ["East", 2])
    ws.append(["B", 12] if not other else ["West", -2])
    ws.append(["C", 14] if not other else ["North", 5])
    wb.save(root / "checked.xlsx")
    (root / "review.txt").write_text(
        "复核 B 站读数为 12 mm，更新图、表和正文。\nUse West for the second station. Its corrected offset is -2 mm.\n"
    )
    rf = {"file": "checked.xlsx", "sheet": "复核数据", "cell": "B3"}
    rr = {"file": "review.txt", "line": 2 if other else 1}
    p = {
        "operation": "edit",
        "deck": "draft.pptx",
        "slide_count": 3,
        "changes": [
            {
                "slide": 1,
                "shape_id": objs[0]["text"],
                "kind": "text",
                "old": "3 mm" if other else "18 mm",
                "new": "-2 mm" if other else "12 mm",
                "source": rr,
            },
            {
                "slide": 1,
                "shape_id": objs[0]["chart"],
                "kind": "chart_cell",
                "sheet": "Sheet1",
                "cell": "B3",
                "old": 3 if other else 18,
                "source": rf,
                "value_from_source": True,
            },
            {
                "slide": 2,
                "shape_id": objs[1]["table"],
                "kind": "table_cell",
                "table_cell": [3, 2],
                "old": "3" if other else "18",
                "source": rf,
            },
        ],
        "visible": [
            ["-2 mm" if other else "12 mm"],
            ["-2" if other else "12"],
            ["Limits" if other else "观测与外推"],
        ],
    }
    if other:
        p["changes"] += [
            {
                "slide": 1,
                "shape_id": objs[0]["chart"],
                "kind": "chart_cell",
                "sheet": "Sheet1",
                "cell": "A3",
                "old": "Bench 2",
                "source": {"file": "checked.xlsx", "sheet": "复核数据", "cell": "A3"},
            },
            {
                "slide": 2,
                "shape_id": objs[1]["table"],
                "kind": "table_cell",
                "table_cell": [3, 1],
                "old": "Bench 2",
                "source": {"file": "checked.xlsx", "sheet": "复核数据", "cell": "A3"},
            },
        ]
    if other:
        p["changes"][1].update(negative_fill="same_series", category_labels="below_plot")
    p["column_checks"] = [{"slide": 1, "shape_id": objs[0]["chart"], "series": 0, "fill": "277773"}]
    writej(dest / "plan.json", p)
    (root / "task.md").write_text(
        {
            6: "按所给模板制作可核验的短汇报，保留图表、出处和备注。",
            7: "依复核记录修订原有读数，保留其他页面、格式和可编辑图表。",
            9: "将整套原稿绑定到指定模板。保留原内容、图片比例和可编辑图表。",
        }[n]
        + "\n",
        encoding="utf8",
    )
    return p
