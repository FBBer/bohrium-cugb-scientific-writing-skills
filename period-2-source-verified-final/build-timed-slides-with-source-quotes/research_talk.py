"""Produce timed native research slides with a source quotation attached to each key claim."""

from io import BytesIO
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

from graphic import fit
from source import n


def rgb(s):
    return RGBColor.from_string(s)


def place(deck, p):
    x, y, w, h = map(float, p)
    if not (0 <= x < x + w <= 1 and 0 <= y < y + h <= 1):
        raise ValueError("Slide object extends beyond the actual template")
    return (
        round(x * deck.slide_width),
        round(y * deck.slide_height),
        round(w * deck.slide_width),
        round(h * deck.slide_height),
    )


def panel(deck, slide, coords, paint):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, *place(deck, coords))
    style = s._element.find(
        "{http://schemas.openxmlformats.org/presentationml/2006/main}style"
    )
    if style is not None:
        s._element.remove(style)
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(paint)
    s.line.fill.background()


def words(deck, slide, name, phrase, coords, size, color="233B34", heavy=False):
    x, y, w, h = place(deck, coords)
    for point in range(size, max(10, size - 6) - 1, -1):
        limit = int((h / 12700 - 3) / (1.24 * point))
        try:
            text = fit(
                phrase, point, w / 12700 * (0.93 if heavy else 0.98) - 7, max_rows=limit
            )
            if not text:
                raise ValueError("A visible claim needs actual text")
        except ValueError:
            if point == max(10, size - 6):
                raise
            continue
        break
    obj = slide.shapes.add_textbox(x, y, w, h)
    obj.name = name
    f = obj.text_frame
    f.word_wrap = False
    f.auto_size = MSO_AUTO_SIZE.NONE
    f.margin_top = f.margin_bottom = Pt(2)
    f.margin_left = f.margin_right = Pt(3)
    for i, row in enumerate(text):
        p = f.paragraphs[0] if i == 0 else f.add_paragraph()
        p.line_spacing = 1.13
        p.space_after = Pt(0)
        run = p.add_run()
        run.text = row
        run.font.size = Pt(point)
        run.font.bold = heavy
        run.font.color.rgb = rgb(color)
    return obj


def source_visual(deck, slide, src, key, q, coords):
    if q["type"] == "pdf":
        s, c = q["region"], q["caption"]
        if (s["file"], s["page"]) != (c["file"], c["page"]) or q[
            "number"
        ] not in src.get("original-figure-caption", c):
            raise ValueError("The figure reference is not on the linked physical page")
        im = src.crop(key, s)
        x, y, w, h = place(deck, coords)
        scale = min(w / im.width, h / im.height)
        a, b = round(im.width * scale), round(im.height * scale)
        data = BytesIO()
        im.save(data, "PNG")
        data.seek(0)
        obj = slide.shapes.add_picture(data, x + (w - a) // 2, y + (h - b) // 2, a, b)
        obj.name = key
        return {"figure": q["number"], "physical_page": s["page"], "clip": s["clip"]}
    keys = [r["heading"] for r in q["fields"]]
    if len(keys) != len(set(keys)) or any(not k.strip() for k in keys):
        raise ValueError("Original columns need distinct visible names")
    body = src.rows(key, q["table"], {r["heading"]: r["column"] for r in q["fields"]})
    if not 1 <= len(body) <= 7 or not 2 <= len(keys) <= 4:
        raise ValueError("Use a legible selection of native tabular evidence")
    if q["type"] == "column":
        data = CategoryChartData()
        categories = [str(row[keys[0]]) for _, row in body]
        if len(set(categories)) != len(categories):
            raise ValueError("Native categories repeat an original row label")
        data.categories = categories
        for col in keys[1:]:
            data.add_series(col, [n(row[col]) for _, row in body])
        chart = slide.shapes.add_chart(
            XL_CHART_TYPE.COLUMN_CLUSTERED, *place(deck, coords), data
        )
        chart.name = key
        chart.chart.has_legend = len(keys) > 2
        for i, s in enumerate(chart.chart.series):
            s.format.fill.solid()
            s.format.fill.fore_color.rgb = rgb(("267A64", "3F6590", "A55438")[i])
            s.invert_if_negative = False
        if all(n(row[col]) >= 0 for col in keys[1:] for _, row in body):
            chart.chart.value_axis.minimum_scale = 0
    elif q["type"] == "table":
        table = slide.shapes.add_table(len(body) + 1, len(keys), *place(deck, coords))
        table.name = key
        for i, row in enumerate([keys, *[[str(r[k]) for k in keys] for _, r in body]]):
            for j, v in enumerate(row):
                c = table.table.cell(i, j)
                c.text = v
                c.vertical_anchor = MSO_ANCHOR.MIDDLE
                c.fill.solid()
                c.fill.fore_color.rgb = rgb(
                    "267A64" if i == 0 else "EAF2E9" if i % 2 else "FAFCF8"
                )
                p = c.text_frame.paragraphs[0]
                p.font.color.rgb = rgb("FFFFFF" if i == 0 else "233B34")
                p.font.size = Pt(14)
                p.font.bold = i == 0
    else:
        raise ValueError("Choose true chart, table or original figure material")
    return {"columns": keys, "rows": body}


def build(p, src, out):
    talk = p["talk"]
    slides = talk["pages"]
    keys = [s["id"] for s in slides]
    if (
        not 2 <= len(keys) <= 8
        or len(keys) != len(set(keys))
        or any(type(x["seconds"]) is not int or x["seconds"] < 1 for x in slides)
    ):
        raise ValueError("Use distinct, timed academic pages")
    if sum(x["seconds"] for x in slides) != talk["seconds"]:
        raise ValueError(
            "The slide schedule must match the requested actual talk duration"
        )
    if not any(s.get("visual") for s in slides):
        raise ValueError("Include at least one directly sourced research display")
    goal = src.get("presentation-goal", p["goal"])
    original = p.get("template")
    deck = Presentation(src.file(original)) if original else Presentation()
    if original:
        for q in list(deck.slides._sldIdLst):
            deck.part.drop_rel(q.rId)
            deck.slides._sldIdLst.remove(q)
    else:
        deck.slide_width, deck.slide_height = Inches(13.3333), Inches(7.5)
    records = []
    elapsed = 0
    chosen = set()
    for entry in slides:
        key = entry["id"]
        if not set(entry.get("requires", [])) <= chosen:
            raise ValueError(
                "Put required methodological context before the dependent page"
            )
        chosen.add(key)
        claim = src.get("slide-claim-" + key, entry["claim"])
        quoted = src.multiple("visible-result-" + key, entry["evidence"])
        brief = src.get("visible-scope-" + key, entry["scope"])
        before, end = elapsed, elapsed + entry["seconds"]
        elapsed = end
        m, l = entry.get("layout", [0, 6])
        s = deck.slides.add_slide(deck.slide_masters[m].slide_layouts[l])
        for shape in list(s.shapes):
            if shape.is_placeholder and shape.has_text_frame and not shape.text.strip():
                shape._element.getparent().remove(shape._element)
        if not original:
            s.background.fill.solid()
            s.background.fill.fore_color.rgb = rgb("F8FBF6")
        panel(deck, s, (0.051, 0.057, 0.9, 0.145), "E6F0E7")
        words(
            deck, s, "Original claim", claim, (0.069, 0.085, 0.853, 0.1), 30, heavy=True
        )
        vis = entry.get("visual")
        details = None
        if vis:
            panel(deck, s, (0.058, 0.255, 0.55, 0.52), "FFFFFF")
            details = source_visual(
                deck, s, src, key, vis, (0.065, 0.266, 0.534, 0.455)
            )
            words(
                deck,
                s,
                "Original panel or units",
                vis["caption_text"],
                (0.069, 0.728, 0.527, 0.038),
                12,
            )
            panel(deck, s, (0.642, 0.25, 0.308, 0.526), "EEF4EB")
            words(
                deck,
                s,
                "Reading text",
                entry["visible"],
                (0.662, 0.288, 0.273, 0.416),
                19,
            )
        else:
            panel(deck, s, (0.057, 0.265, 0.891, 0.296), "EEF4ED")
            words(
                deck,
                s,
                "Reading text",
                entry["visible"],
                (0.074, 0.305, 0.846, 0.22),
                23,
            )
        words(
            deck,
            s,
            "Specific scope",
            brief,
            (0.067, 0.803, 0.865, 0.066),
            14,
            "267A64",
            True,
        )
        words(
            deck,
            s,
            "Physical provenance",
            entry["credit"],
            (0.067, 0.916, 0.869, 0.037),
            12,
            "556D64",
        )
        phrase = entry["speaker"]
        if not phrase.strip():
            raise ValueError("Each visible claim needs usable speaking notes")
        answers = [
            entry[v] for v in ("transition", "question", "answer") if entry.get(v)
        ]
        schedule = f"{before // 60}:{before % 60:02d}–{end // 60}:{end % 60:02d}"
        proof = [" ".join(str(q).split())[:200] for q in quoted]
        notes = s.notes_slide.notes_text_frame
        notes.text = "\n".join(
            [
                talk["audience"] + " · " + schedule,
                phrase,
                *answers,
                "原始资料核对",
                *proof,
            ]
        )
        records.append(
            {
                "id": key,
                "claim": claim,
                "original_notes_quotes": proof,
                "start_second": before,
                "end_second": end,
                "replayed_visual": details,
                "evidence": entry["evidence"],
            }
        )
    deck.save(out)
    return {
        "goal": goal,
        "audience": talk["audience"],
        "talk_seconds": elapsed,
        "slides": records,
    }
