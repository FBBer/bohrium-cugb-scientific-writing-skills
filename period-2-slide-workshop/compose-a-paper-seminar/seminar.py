"""Compose a research talk in real layouts with independently bound native exhibits and speaker notes."""

from io import BytesIO
import math, re
import pymupdf
from pptx import Presentation
from pptx.util import Pt, Inches
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.dml.color import RGBColor
from core import *


def font_east(run, name):
    from pptx.oxml.ns import qn

    if not name:
        return
    run.font.name = name
    a = run._r.get_or_add_rPr()
    e = a.find(qn("a:ea"))
    if e is None:
        e = OxmlElement("a:ea")
        a.insert_element_before(e, "a:cs", "a:sym", "a:hlinkClick")
    e.set("typeface", name)


def write_words(box, text, size, color=None, bold=False, face=None, inherit=False):
    fr = box.text_frame
    fr.clear()
    fr.word_wrap = True
    if not inherit:
        fr.margin_left = fr.margin_right = Pt(2)
        fr.margin_top = fr.margin_bottom = Pt(2)
    for ix, line in enumerate(str(text).split("\n")):
        par = fr.paragraphs[0] if ix == 0 else fr.add_paragraph()
        r = par.add_run()
        r.text = line
        if not inherit:
            r.font.size = Pt(size)
            r.font.bold = bold
            par.space_after = Pt(5)
            if color:
                r.font.color.theme_color = color
            font_east(r, face)
    return box


def add(pg, box, name, text, sz, color=None, bold=False, face=None):
    x = pg.shapes.add_textbox(*(int(v) for v in box))
    x.name = name
    return write_words(x, text, sz, color, bold, face)


def select(ppt, spec):
    if isinstance(spec, list):
        if len(spec) != 2 or any(type(k) != int or k < 0 for k in spec):
            raise ValueError("Use nonnegative indices for master and layout.")
        return ppt.slide_masters[spec[0]].slide_layouts[spec[1]]
    return single(
        [l for m in ppt.slide_masters for l in m.slide_layouts if l.name == spec],
        "template layout " + str(spec),
    )


def get_slot(pg, idx):
    return single(
        [s for s in pg.placeholders if s.placeholder_format.idx == idx],
        "layout placeholder " + str(idx),
    )


def record(root, refs, page, role, evidence):
    found = []
    if not refs:
        raise ValueError("Attach original evidence for page " + str(page))
    for ref in refs:
        _, q = source(root, ref)
        q.update(slide=page, role=role)
        found.append(q)
        evidence.append(q)
    return found


def describe(q):
    if "page" in q:
        return f"{q['file']} · p. {q['page']}" + (f", block {q['block']}" if "block" in q else "")
    if "cell" in q:
        return f"{q['file']} · {q['sheet']}!{q['cell']}"
    if "row" in q:
        return f"{q['file']} · row {q['row']} / {q['field']}"
    if "line" in q:
        return f"{q['file']} · line {q['line']}"
    return q["file"] + " · slide " + str(q["slide"])


def origin_crop(root, pg, visual, frame, ev, idx):
    file = original(root, visual["file"])
    page = int(visual["page"])
    anchor = visual["anchor"]
    if (
        anchor.get("file") != visual["file"]
        or int(anchor.get("page", 0)) != page
        or not anchor.get("block")
    ):
        raise ValueError("Bind the exhibit to a physical block on its own page.")
    _, q = source(root, anchor)
    q.update(slide=idx, role=visual.get("kind", "paper exhibit"))
    with pymupdf.open(file) as doc:
        pageobj = doc[page - 1]
        rect = pymupdf.Rect(visual["clip"])
        ab = pymupdf.Rect(q["bbox"])
        if rect.is_empty or not pageobj.rect.contains(rect):
            raise ValueError("Exhibit crop outside the source page.")
        mode = visual.get("anchor_position", "inside")
        if mode == "inside":
            if (rect & ab).get_area() < 0.55 * ab.get_area():
                raise ValueError("Crop does not contain its original block.")
        elif mode in ("above", "below"):
            overlap = max(0, min(rect.x1, ab.x1) - max(rect.x0, ab.x0))
            gap = (rect.y0 - ab.y1) if mode == "above" else (ab.y0 - rect.y1)
            if overlap <= 0 or not -5 <= gap <= max(55, 0.13 * pageobj.rect.height):
                raise ValueError("Caption is not horizontally aligned and adjacent to its exhibit.")
        else:
            raise ValueError("Choose inside, above, or below for the source anchor.")
        im = pageobj.get_pixmap(matrix=pymupdf.Matrix(4, 4), clip=rect, alpha=False)
        buf = im.tobytes("png")
    x, y, w, h = frame
    factor = min(w / im.width, h / im.height)
    pw = round(im.width * factor)
    ph = round(im.height * factor)
    pic = pg.shapes.add_picture(BytesIO(buf), int(x + (w - pw) / 2), int(y + (h - ph) / 2), pw, ph)
    pic.name = visual.get("name", "Original paper exhibit")
    q.update(clip=list(rect), picture_id=pic.shape_id, crop_sha256=H(buf))
    ev.append(q)
    return q


def table(root, pg, v, frame, ev, idx, face):
    vals = []
    labels = v["headers"]
    if not labels or not v["rows"] or len(labels) > 6 or len(v["rows"]) > 10:
        raise ValueError("Choose a legible source table subset.")
    for i, row in enumerate(v["rows"]):
        if len(row) != len(labels):
            raise ValueError("The selected cells and column headings do not agree.")
        vals.append([])
        for j, ref in enumerate(row):
            value, loc = source(root, ref)
            loc.update(slide=idx, role=f"table {i + 2},{j + 1}")
            ev.append(loc)
            vals[-1].append(str(value))
    sh = pg.shapes.add_table(len(vals) + 1, len(labels), *(int(t) for t in frame))
    sh.name = "Editable evidence table"
    tbl = sh.table
    for i, row in enumerate([labels] + vals):
        for j, value in enumerate(row):
            cell = tbl.cell(i, j)
            cell.text = value
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.theme_color = (
                MSO_THEME_COLOR.ACCENT_1 if i == 0 else MSO_THEME_COLOR.BACKGROUND_1
            )
            par = cell.text_frame.paragraphs[0]
            par.font.size = Pt(16 if len(vals) < 6 else 13)
            par.font.bold = i == 0
            par.font.color.theme_color = (
                MSO_THEME_COLOR.BACKGROUND_1 if i == 0 else MSO_THEME_COLOR.TEXT_1
            )
            for r in par.runs:
                font_east(r, face)
    return {"shape_id": sh.shape_id, "source_cells": len(labels) * len(vals)}


def diagram(root, pg, v, frame, ev, idx, face):
    x, y, w, h = frame
    geometry = []

    def xy(a):
        if len(a) != 2 or any(not 0 <= float(f) <= 1 for f in a):
            raise ValueError("Diagram primitive is outside the named content slot.")
        return int(x + a[0] * w), int(y + a[1] * h)

    for layer in v["layers"]:
        _, q = source(root, layer["source"])
        q.update(slide=idx, role=layer["name"])
        ev.append(q)
        color = RGBColor.from_string(layer.get("color", "286E69"))
        for j, item in enumerate(layer["marks"]):
            typ = item[0]
            if typ == "line":
                s = pg.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, *xy(item[1:3]), *xy(item[3:5]))
                s.line.color.rgb = color
                s.line.width = Pt(layer.get("width", 1.2))
            elif typ == "point":
                cx, cy = xy(item[1:3])
                diam = Pt(layer.get("diameter", 7))
                s = pg.shapes.add_shape(
                    MSO_SHAPE.OVAL, int(cx - diam / 2), int(cy - diam / 2), int(diam), int(diam)
                )
                s.fill.solid()
                s.fill.fore_color.rgb = color
                s.line.fill.background()
            elif typ == "label":
                lx, ly = xy(item[1:3])
                s = add(
                    pg,
                    [lx, ly, item[3] * w, 0.17 * h],
                    layer["name"],
                    item[4],
                    layer.get("size", 13),
                    MSO_THEME_COLOR.TEXT_1,
                    False,
                    face,
                )
                for para in s.text_frame.paragraphs:
                    for run in para.runs:
                        run.font.color.rgb = color
            else:
                raise ValueError("Unknown schematic primitive.")
            s.name = layer["name"] + " " + str(j + 1)
            geometry.append(s.shape_id)
    return {"shape_ids": geometry, "role": "source-based editable schematic"}


def build(root, plan, out):
    tp = plan.get("template")
    ppt = Presentation(original(root, tp)) if tp else Presentation()
    if not tp:
        ppt.slide_width = Inches(13.3333)
        ppt.slide_height = Inches(7.5)
    for sid in list(ppt.slides._sldIdLst):
        ppt.part.drop_rel(sid.rId)
        ppt.slides._sldIdLst.remove(sid)
    pages = plan["pages"]
    total = plan["seconds"]
    aud = plan["audience"]
    W, Ht = ppt.slide_width, ppt.slide_height
    face = plan.get("body_font")
    if (
        not aud
        or not pages
        or len(pages) != plan["slide_count"]
        or sum(s["seconds"] for s in pages) != total
    ):
        raise ValueError("Audience, page count and speaker time must agree with the case.")
    evidence = []
    described = []
    now = 0
    for i, p in enumerate(pages, 1):
        if type(p["seconds"]) != int or p["seconds"] <= 0:
            raise ValueError("Each speaking slot needs a positive length.")
        claim = p["claim"]
        speech = p["notes"]
        refs = record(root, p["sources"], i, "claim", evidence)
        units = len(
            re.findall(
                r"[一-龥]|[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*", speech + " " + p.get("transition", "")
            )
        )
        if 60 * units / max(1, plan.get("pace", 155)) > p["seconds"] + 1:
            raise ValueError("Spoken words exceed this slide time.")
        lay = select(ppt, p.get("layout", plan.get("layout", [0, 5])))
        pg = ppt.slides.add_slide(lay)
        title = pg.shapes.title
        if title is None:
            title = add(
                pg,
                [0.063 * W, 0.055 * Ht, 0.86 * W, 0.13 * Ht],
                "Claim heading",
                p["title"],
                31,
                MSO_THEME_COLOR.TEXT_1,
                True,
                face,
            )
        else:
            write_words(title, p["title"], 0, inherit=True)
        scientific_case(title._element)
        slot = p.get("body_placeholder", plan.get("body_placeholder"))
        if slot is not None:
            holder = get_slot(pg, slot)
            x, y, w, h = [getattr(holder, k) for k in ("left", "top", "width", "height")]
            if holder == title:
                raise ValueError("Content and title need distinct placeholders.")
            # Exhibit and text share the geometry of the template body slot.
            holder.text_frame.clear() if holder.has_text_frame else None
        else:
            x = 0.065 * W
            w = 0.87 * W
            y = max(0.235 * Ht, title.top + title.height + 0.022 * Ht)
            h = 0.83 * Ht - y
        if min(w, h) <= 0:
            raise ValueError("No usable body space in selected layout.")
        visual = p.get("exhibit")
        obs = p.get("explanation")
        meta = None
        if visual:
            add(
                pg,
                [x, y + 0.06 * h, 0.34 * w, 0.72 * h],
                "Scientific claim",
                claim,
                24 if len(claim) < 66 else 19,
                MSO_THEME_COLOR.TEXT_1,
                True,
                face,
            )
            fr = [x + 0.395 * w, y + 0.06 * h, 0.60 * w, 0.77 * h]
            if visual["type"] == "crop":
                meta = origin_crop(root, pg, visual, fr, evidence, i)
            elif visual["type"] == "table":
                meta = table(root, pg, visual, fr, evidence, i, face)
            elif visual["type"] == "diagram":
                meta = diagram(root, pg, visual, fr, evidence, i, face)
            else:
                raise ValueError("Use a source crop, an editable table, or a source-based diagram.")
            if visual.get("caption"):
                add(
                    pg,
                    [fr[0], y + 0.85 * h, fr[2], 0.13 * h],
                    "Evidence caption",
                    visual["caption"],
                    13,
                    MSO_THEME_COLOR.ACCENT_1,
                    False,
                    face,
                )
        else:
            add(
                pg,
                [x, y + 0.08 * h, 0.88 * w, 0.44 * h],
                "Scientific claim",
                claim,
                31 if len(claim) < 71 else 25,
                MSO_THEME_COLOR.TEXT_1,
                True,
                face,
            )
            if obs:
                refs += record(root, [obs["source"]], i, "interpretation", evidence)
                add(
                    pg,
                    [x, y + 0.58 * h, 0.89 * w, 0.35 * h],
                    "Interpretation",
                    obs["text"],
                    20,
                    MSO_THEME_COLOR.ACCENT_1,
                    False,
                    face,
                )
        if p.get("credit"):
            add(
                pg,
                [x, min(0.91 * Ht, y + h + 0.03 * Ht), 0.88 * W, 0.057 * Ht],
                "Source credit",
                p["credit"],
                11,
                MSO_THEME_COLOR.TEXT_1,
                False,
                face,
            )
        note = f"{now}–{now + p['seconds']} s\n{speech}"
        if p.get("transition"):
            note += "\n" + p["transition"]
        if p.get("question"):
            qa = p["question"]
            refs += record(root, [qa["source"]], i, "question", evidence)
            note += "\nQ. " + qa["q"] + "\nA. " + qa["a"]
        note += "\n\n" + "\n".join(
            dict.fromkeys(describe(q) for q in evidence if q.get("slide") == i)
        )
        pg.notes_slide.notes_text_frame.text = note
        described.append(
            {
                "slide": i,
                "heading": p["title"],
                "claim": claim,
                "layout": lay.name,
                "start_seconds": now,
                "seconds": p["seconds"],
                "references": refs,
                "exhibit": meta,
            }
        )
        now += p["seconds"]
    ppt.save(out / "presentation.pptx")
    writej(
        out / "page-map.json",
        {
            "audience": aud,
            "seconds": now,
            "template_sha256": H(original(root, tp).read_bytes()) if tp else None,
            "pages": described,
        },
    )
    return evidence
