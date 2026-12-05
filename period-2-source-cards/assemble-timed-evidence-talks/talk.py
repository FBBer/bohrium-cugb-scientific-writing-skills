"""Use a timed page sequence for the actual audience while retaining scientific evidence and native slides."""

from pathlib import Path
from copy import deepcopy
import io, math, re, subprocess
from pptx import Presentation
from pptx.util import Pt
from pptx.enum.text import MSO_AUTO_SIZE, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_TICK_LABEL_POSITION
from pptx.chart.data import CategoryChartData
from material import source_path, one, norm, finite


def color(s):
    return RGBColor.from_string(s.lstrip("#"))


def layout(pr, spec):
    if isinstance(spec, str):
        return one(
            [x for m in pr.slide_masters for x in m.slide_layouts if x.name == spec],
            "named template layout",
        )
    a, b = spec
    return pr.slide_masters[a].slide_layouts[b]


def box(pr, v):
    x, y, w, h = v
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > 1.00001 or y + h > 1.00001:
        raise ValueError("Presentation object falls outside the target canvas")
    return tuple(
        round(s * n)
        for s, n in zip(
            (x, y, w, h),
            (pr.slide_width, pr.slide_height, pr.slide_width, pr.slide_height),
        )
    )


def ink(s, base):
    for which in (s, s.slide_layout, s.slide_layout.slide_master):
        vs = which._element.xpath("./p:cSld/p:bg/p:bgPr/a:solidFill/a:srgbClr/@val")
        if vs:
            h = vs[0]
            v = [int(h[j : j + 2], 16) / 255 for j in (0, 2, 4)]
            if (
                sum(
                    w * (u / 12.92 if u < 0.04045 else ((u + 0.055) / 1.055) ** 2.4)
                    for u, w in zip(v, [0.2126, 0.7152, 0.0722])
                )
                < 0.22
            ):
                return {"17353B": "F2F5F2", "267A64": "9EDABC", "566A6F": "D1DDDA"}.get(
                    base, base
                )
            break
    return base


def set_text(sh, txt, size, fc=None, bold=False):
    tf = sh.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_top = tf.margin_bottom = Pt(1)
    tf.margin_left = tf.margin_right = Pt(1)
    for j, line in enumerate(str(txt).splitlines() or [""]):
        par = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
        r = par.add_run()
        r.text = line
        if size:
            r.font.size = Pt(size)
        if fc:
            r.font.color.rgb = color(fc)
        if bold:
            r.font.bold = True
        r._r.get_or_add_rPr().set("cap", "none")
    return sh


def label(pr, s, n, txt, rect, size=18, fc="17353B", bold=False):
    x, y, w, h = box(pr, rect)
    sh = s.shapes.add_textbox(x, y, w, h)
    sh.name = n
    from PIL import ImageFont

    try:
        pattern = (
            "sans-serif:lang=zh-cn"
            if re.search(r"[\u3000-\u9fff]", txt)
            else "sans-serif"
        )
        ff = subprocess.check_output(
            ["fc-match", "-f", "%{file}", pattern], text=True
        ).strip()
    except OSError:
        ff = None
    for fs in range(int(size), max(8, int(size * 0.77)) - 1, -1):
        font = ImageFont.truetype(ff, fs * 3) if ff else None
        count = 0
        for ln in txt.splitlines() or [""]:
            count += 1
            used = 0
            for token in re.findall(r"[A-Za-z0-9.%()+−/–-]+|\s+|.", ln):
                wide = font.getlength(token) / 3 if font else len(token) * fs * 0.65
                if wide > w / 12700 - 2:
                    count += 100
                    break
                if used and used + wide > w / 12700 - 2:
                    count += 1
                    used = 0
                used += wide
        if count * fs * 1.25 <= h / 12700 + 1:
            return set_text(sh, txt, fs, ink(s, fc), bold)
    raise ValueError("Shorten or enlarge " + n)


def native_table(pr, s, vis, L, key):
    columns = vis["columns"]
    ds = vis["data"]
    allrows = L.table(ds)
    nums = vis.get("rows", [n for n, _ in allrows])
    if (
        len(nums) != len(set(nums))
        or not nums
        or not set(nums) <= set(n for n, _ in allrows)
    ):
        raise ValueError("Unknown or duplicated data-table row")
    tbl = s.shapes.add_table(
        len(nums) + 1,
        len(columns),
        *box(pr, vis.get("rect", [0.058, 0.29, 0.52, 0.38])),
    )
    tbl.name = key
    for i, items in enumerate(
        [
            [c.get("label", c["name"]) for c in columns],
            *[[L.cell(key, ds, n, c["name"]) for c in columns] for n in nums],
        ]
    ):
        for j, val in enumerate(items):
            cell = tbl.table.cell(i, j)
            cell.text = str(val)
            cell.margin_left = Pt(4)
            cell.margin_top = Pt(2)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = color(
                "267A64" if i == 0 else "E5F0EB" if i % 2 else "FFFFFF"
            )
            for pa in cell.text_frame.paragraphs:
                for r in pa.runs:
                    r.font.size = Pt(vis.get("size", 15))
                    r.font.color.rgb = color("FFFFFF" if i == 0 else "17353B")
                    r.font.bold = i == 0


def native_chart(pr, s, vis, L, key):
    ds = vis["data"]
    rows = L.table(ds)
    nums = vis.get("rows", [n for n, r in rows])
    present = {n for n, _ in rows}
    if not nums or len(set(nums)) != len(nums) or not set(nums) <= present:
        raise ValueError("Unrecognized chart data row")
    cats = [str(L.cell(key, ds, n, vis["category"])) for n in nums]
    cd = CategoryChartData()
    cd.categories = cats
    for v in vis["series"]:
        values = [finite(L.cell(key, ds, n, v["column"])) for n in nums]
        cd.add_series(v.get("label", v["column"]), values)
    frame = s.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED,
        *box(pr, vis.get("rect", [0.05, 0.27, 0.53, 0.48])),
        cd,
    )
    frame.name = key
    ch = frame.chart
    ch.has_legend = len(vis["series"]) > 1
    ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    for j, series in enumerate(ch.series):
        series.invert_if_negative = False
        series.format.fill.solid()
        series.format.fill.fore_color.rgb = color(
            ["267A64", "AB633A", "366B90", "816087"][j % 4]
        )


def slide_signature(sl):
    import hashlib
    from lxml import etree as E

    shape = E.tostring(sl.shapes._spTree, method="c14n")
    return hashlib.sha256(shape).hexdigest()


def build(root, out, p, L):
    tracks = p["tracks"]
    track = tracks[p["track"]]
    order = track["sequence"]
    ids = [a["id"] for a in p["pages"]]
    pages = {x["id"]: x for x in p["pages"]}
    if (
        len(ids) != len(set(ids))
        or len(order) != len(set(order))
        or not order
        or not set(order) <= set(pages)
    ):
        raise ValueError("Ambiguous page or missing selected page")
    if not set(track.get("required", [])) <= set(order):
        raise ValueError("A required claim is absent")
    if "page_count" in track and len(order) != track["page_count"]:
        raise ValueError("The selected presentation violates the required page count")
    budget = int(track["seconds"])
    times = [
        int(pages[k].get("durations", {}).get(p["track"], pages[k].get("seconds", 0)))
        for k in order
    ]
    total = sum(times)
    if (
        any(v <= 0 for v in times)
        or total > budget
        or (track.get("exact") and total != budget)
    ):
        raise ValueError("Selected page timing disagrees with the brief")
    edit = p.get("mode") == "sequence-original"
    src = p.get("original") if edit else p.get("template")
    pr = Presentation(source_path(root, src)) if src else Presentation()
    if src:
        L.take(
            "presentation-source",
            {"file": src, "whole": True},
            "original deck or template",
        )
    selected = []
    records = []
    elapsed = 0
    if edit:
        original = list(pr.slides)
        before = list(pr.slides._sldIdLst)
        wanted = [int(pages[k]["original_slide"]) for k in order]
        if len(wanted) != len(set(wanted)) or any(
            i < 1 or i > len(original) for i in wanted
        ):
            raise ValueError("Original slide absent or repeated")
        for e in before:
            pr.slides._sldIdLst.remove(e)
        for pos in wanted:
            pr.slides._sldIdLst.append(before[pos - 1])
            selected.append(original[pos - 1])
        for i, e in enumerate(before, 1):
            if i not in wanted:
                pr.part.drop_rel(e.rId)
    else:
        for e in list(pr.slides._sldIdLst):
            pr.part.drop_rel(e.rId)
            pr.slides._sldIdLst.remove(e)
    for j, k in enumerate(order):
        it = pages[k]
        refs = it["source"]
        L.refs(k, refs, "page-level claim")
        st = elapsed
        elapsed += times[j]
        signature = None
        if edit:
            sl = selected[j]
            signature = slide_signature(sl)
            slide_no = int(it["original_slide"])
            title = sl.shapes.title.text if sl.shapes.title is not None else ""
            if "original_title" in it and norm(title) != norm(it["original_title"]):
                raise ValueError("Selected original slide has a different title")
            anchor = it.get("original_anchor")
            if anchor:
                if anchor.get("file") != src or anchor.get("slide") != slide_no:
                    raise ValueError("Original anchor points at a different slide")
                L.take(k, anchor, "original page identity")
            listed = refs if isinstance(refs, list) else [refs]
            title_refs = []
            for rr in listed:
                if (
                    rr.get("file") != src
                    or "slide" not in rr
                    or "shape" not in rr
                    or rr.get("role") == "cross-reference"
                ):
                    continue
                number = int(rr["slide"])
                oldtitle = original[number - 1].shapes.title
                if oldtitle is not None and str(rr["shape"]) in (
                    str(oldtitle.shape_id),
                    oldtitle.name,
                ):
                    title_refs.append(number)
            if title_refs and slide_no not in title_refs:
                raise ValueError("Original title evidence belongs to another slide")
            if (
                norm(title) != norm(it["claim"])
                and not anchor
                and "original_title" not in it
                and slide_no not in title_refs
            ):
                raise ValueError(
                    "For a paraphrased claim supply the original title or a source slide anchor"
                )
            L.take(k, {"file": src, "slide": slide_no}, "retained original page")
        else:
            sl = pr.slides.add_slide(layout(pr, it["layout"]))
            title = sl.shapes.title
            if title is None:
                label(
                    pr,
                    sl,
                    "Page claim",
                    it["claim"],
                    [0.06, 0.065, 0.88, 0.13],
                    28,
                    bold=True,
                )
            else:
                set_text(title, it["claim"], it.get("title_size", 27))
            for sh in list(sl.shapes):
                if (
                    sh.is_placeholder
                    and sh != title
                    and sh.has_text_frame
                    and not sh.text.strip()
                ):
                    sh._element.getparent().remove(sh._element)
            visual = it.get("visual")
            body_rect = [0.10, 0.30, 0.78, 0.32]
            if visual:
                typ = visual.get("kind")
                body_rect = [0.63, 0.30, 0.305, 0.37]
                if typ == "table":
                    native_table(pr, sl, visual, L, k + "-table")
                elif typ == "chart":
                    native_chart(pr, sl, visual, L, k + "-chart")
                elif typ == "reading":
                    spec = visual
                    slots = spec["values"]
                    if not 1 <= len(slots) <= 3:
                        raise ValueError(
                            "Choose one to three source values for the headline"
                        )
                    vals = [
                        L.take(k + "-readout", v, "visible source value") for v in slots
                    ]
                    if any(
                        isinstance(v, (dict, list)) or v is None or not str(v).strip()
                        for v in vals
                    ):
                        raise ValueError("Headline value is empty or not scalar")
                    label(
                        pr,
                        sl,
                        "Source reading",
                        spec.get("separator", " / ").join(map(str, vals)),
                        spec.get("rect", [0.068, 0.32, 0.49, 0.19]),
                        spec.get("size", 54),
                        "267A64",
                        True,
                    )
                    label(
                        pr,
                        sl,
                        "Reading definition",
                        spec["caption"],
                        spec.get("caption_box", [0.074, 0.55, 0.48, 0.09]),
                        16,
                        "566A6F",
                    )
                elif typ == "pdf":
                    import pymupdf

                    r = visual["source"]
                    L.take(k + "-figure", r, "original physical crop")
                    L.refs(
                        k + "-caption",
                        visual["caption_source"],
                        "original figure caption",
                    )
                    with pymupdf.open(source_path(root, r["file"])) as doc:
                        pix = doc[r["page"] - 1].get_pixmap(
                            clip=pymupdf.Rect(r["box"]),
                            matrix=pymupdf.Matrix(2.15, 2.15),
                            alpha=False,
                        )
                    x, y, w, h = box(pr, visual.get("rect", [0.055, 0.25, 0.52, 0.47]))
                    scale = min(w / pix.width, h / pix.height)
                    ww = round(pix.width * scale)
                    hh = round(pix.height * scale)
                    sh = sl.shapes.add_picture(
                        io.BytesIO(pix.tobytes("png")),
                        x + (w - ww) // 2,
                        y + (h - hh) // 2,
                        ww,
                        hh,
                    )
                    sh.name = k + "-figure"
                else:
                    raise ValueError("Unrecognized content visual")
            if it.get("body"):
                label(
                    pr,
                    sl,
                    "Evidence interpretation",
                    it["body"],
                    it.get("body_box", body_rect),
                    it.get("body_size", 20),
                )
            if it.get("boundary"):
                label(
                    pr,
                    sl,
                    "Scope",
                    it["boundary"],
                    [0.075, 0.79, 0.84, 0.075],
                    13,
                    "267A64",
                    True,
                )
            if it.get("credit"):
                label(
                    pr,
                    sl,
                    "Source",
                    it["credit"],
                    [0.064, 0.91, 0.865, 0.06],
                    10,
                    "566A6F",
                )
        note = it.get("notes_by_track", {}).get(p["track"], it.get("notes", ""))
        tf = sl.notes_slide.notes_text_frame
        if not note.strip() or tf is None:
            raise ValueError("Provide notes for the selected audience")
        spoken = [
            f"{track['audience']} · {st // 60}:{st % 60:02}–{elapsed // 60}:{elapsed % 60:02}",
            note,
        ]
        if it.get("transition"):
            spoken.append(it["transition"])
        if it.get("question"):
            spoken.append(it["question"])
        if it.get("answer"):
            spoken.append(it["answer"])
        source_info = [r for r in L.log if r["target"] == k]
        spoken.extend(
            str(r["file"])
            + " "
            + ", ".join(
                f"{f} {r[f]}"
                for f in ("page", "block", "row", "column", "line", "slide", "pointer")
                if f in r
            )
            for r in source_info
        )
        if edit and track.get("retain_original_notes", True) and tf.text.strip():
            spoken.insert(1, tf.text)
        tf.text = "\n".join(spoken)
        records.append(
            {
                "id": k,
                "claim": it["claim"],
                "start": st,
                "end": elapsed,
                "layout": sl.slide_layout.name,
                "kept_shape_tree": signature,
            }
        )
    pr.save(out)
    new = Presentation(out)
    for j, rr in enumerate(records):
        if rr["kept_shape_tree"] and rr["kept_shape_tree"] != slide_signature(
            new.slides[j]
        ):
            raise ValueError("Original slide objects changed during selection")
    return {
        "audience": track["audience"],
        "goal": track.get("goal"),
        "seconds": elapsed,
        "budget": budget,
        "sequence": records,
        "omitted": [k for k in ids if k not in order],
        "omission_reasons": {
            k: track.get("omission_reasons", {}).get(k) for k in ids if k not in order
        },
    }
