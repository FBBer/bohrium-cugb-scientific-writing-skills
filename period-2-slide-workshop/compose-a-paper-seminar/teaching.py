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


def make_paper(root):
    import pymupdf

    doc = pymupdf.open()
    a = doc.new_page(width=440, height=320)
    a.insert_text((28, 41), "Repeated readings on a leveling transect", fontsize=17)
    a.insert_text((28, 86), "Three field stations were read twice on one transect.", fontsize=13)
    a.insert_text(
        (28, 122), "Absolute differences compare the two visits at each fixed station.", fontsize=11
    )
    a.insert_text(
        (28, 159),
        "One paired observation per station cannot establish long-term drift.",
        fontsize=11,
    )
    a = doc.new_page(width=440, height=320)
    a.insert_text((28, 40), "Read-to-read differences", fontsize=17)
    a.draw_line((57, 195), (385, 195), color=(0.16, 0.29, 0.29))
    a.draw_line((57, 195), (57, 74), color=(0.16, 0.29, 0.29))
    a.insert_text((65, 81), "Absolute difference (mm)", fontsize=10)
    for j, (name, v) in enumerate([("A", 2), ("B", 0), ("C", 4)]):
        xx = 103 + 103 * j
        yy = 195 - 24 * v
        a.draw_line((xx, 195), (xx, yy), color=(0.26, 0.46, 0.46), width=2)
        a.draw_circle((xx, yy), 4, color=(0.12, 0.38, 0.39), fill=(0.12, 0.38, 0.39))
        a.insert_text((xx - 2, yy - 9), str(v), fontsize=11)
        a.insert_text((xx - 2, 211), name, fontsize=11)
    a.insert_text(
        (29, 241), "Figure 1. Paired absolute differences at stations A, B, and C.", fontsize=11
    )
    a.insert_text(
        (29, 270),
        "The largest of the three observed differences was 4 mm at station C.",
        fontsize=10,
    )
    doc.save(root / "paper.pdf")
    doc.close()
    with (root / "measurements.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["station", "first_mm", "second_mm"])
        w.writerows([["A", 36, 38], ["B", 31, 31], ["C", 45, 41]])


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
    make_paper(root)
    custom_template(
        root / "template.pptx", 13.3333, 7.5, ["地学讲堂", "观测结果"], "226E68", "测量方法研讨班"
    )
    r = lambda p, q: {"file": "paper.pdf", "page": p, "quote": q}
    import pymupdf

    with pymupdf.open(root / "paper.pdf") as paper:
        blocks = [v for v in paper[1].get_text("blocks") if v[6] == 0]
        k = next(i for i, v in enumerate(blocks, 1) if "Figure 1." in v[4])
    c = lambda row, col: {"file": "measurements.csv", "row": row, "field": col}
    p = {
        "operation": "compose",
        "audience": "测量研究生",
        "seconds": 90,
        "slide_count": 3,
        "template": "template.pptx",
        "layout": "地学讲堂",
        "body_placeholder": 1,
        "body_font": fontname(),
        "pace": 175,
        "pages": [
            {
                "title": "同一测点两次读数能差多少？",
                "claim": "在同一条测线上，对三个固定测点各读两次。",
                "seconds": 25,
                "sources": [r(1, "Three field stations")],
                "explanation": {
                    "text": "以同一测点两次读数之差的绝对值衡量这一次复测的差异。",
                    "source": r(1, "Absolute differences"),
                },
                "notes": "先确认比较的单位。每组比较来自同一个点，两次访问产生一对读数。",
                "credit": "教学观测稿 · 数据与方法",
            },
            {
                "title": "C 点的两次读数相差 4 mm",
                "claim": "三个测点中，C 点的复测差最大。B 点两次观测相同。",
                "seconds": 37,
                "layout": "观测结果",
                "sources": [r(2, "4 mm at station C"), c(3, "second_mm")],
                "exhibit": {
                    "type": "crop",
                    "kind": "observation figure",
                    "file": "paper.pdf",
                    "page": 2,
                    "clip": [48, 67, 395, 217],
                    "anchor": {"file": "paper.pdf", "page": 2, "block": k, "quote": "Figure 1."},
                    "anchor_position": "below",
                    "caption": "原稿图 1 · 单位为毫米",
                },
                "notes": "先看横轴上的三个测点，再比较各点的标注。C 点从一组观测中得到四毫米差值，B 点为零。",
                "credit": "教学观测稿 · 图 1",
            },
            {
                "title": "一次复测只能描述本次差异",
                "claim": "每点只有一对读数，尚不足以估计长期漂移。",
                "seconds": 28,
                "sources": [r(1, "long-term drift")],
                "exhibit": {
                    "type": "table",
                    "headers": ["测点", "初读 (mm)", "复读 (mm)"],
                    "rows": [
                        [c(i, k) for k in ("station", "first_mm", "second_mm")] for i in (2, 3, 4)
                    ],
                    "caption": "三组原始读数，可在 PowerPoint 中编辑",
                },
                "notes": "可以复算三个差值。若要回答长期漂移问题，还需要跨时段的独立观测。",
                "question": {
                    "q": "哪一个读数能代表全线路的长期误差？",
                    "a": "现有材料仅支持这三个点在本次复测中的差异。",
                    "source": r(1, "One paired observation"),
                },
                "credit": "测线复测记录 · 原始读数",
            },
        ],
    }
    p["visible"] = [["测点"], ["4 mm"], ["长期漂移"]]
    p["pages"][1]["claim"] = "C 点差值最大，B 点差值为零。"
    p["pages"][0].pop("explanation")
    src = r(1, "Three field stations")
    p["pages"][0]["exhibit"] = {
        "type": "diagram",
        "caption": "同一测点的两次读数构成一对。点位为示意。",
        "layers": [
            {
                "name": "测点标签",
                "source": src,
                "size": 17,
                "marks": [
                    ["label", x - 0.035, 0.09, 0.16, t]
                    for x, t in zip((0.16, 0.48, 0.8), ("A", "B", "C"))
                ],
            },
            {
                "name": "每站的配对读数",
                "source": src,
                "width": 1.4,
                "color": "8BA6A0",
                "marks": [["line", x - 0.035, 0.42, x + 0.035, 0.61] for x in (0.16, 0.48, 0.8)],
            },
            {
                "name": "初读",
                "source": src,
                "diameter": 11,
                "color": "226E68",
                "marks": [["point", x - 0.035, 0.42] for x in (0.16, 0.48, 0.8)]
                + [["label", 0.06, 0.77, 0.38, "● 初读"]],
            },
            {
                "name": "复读",
                "source": src,
                "diameter": 11,
                "color": "A45E40",
                "marks": [["point", x + 0.035, 0.61] for x in (0.16, 0.48, 0.8)]
                + [["label", 0.55, 0.77, 0.40, "● 复读"]],
            },
        ],
    }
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
