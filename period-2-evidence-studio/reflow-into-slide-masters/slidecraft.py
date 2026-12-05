"""Read real presentation layouts and fill native shapes using the target canvas dimensions."""

from pathlib import Path
import io, math, re, subprocess
from functools import lru_cache
import pymupdf
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.enum.text import PP_ALIGN, MSO_AUTO_SIZE, MSO_ANCHOR
from pptx.util import Pt
from pptx.oxml.xmlchemy import OxmlElement
from casework import original, unique, norm

INK = "173C41"
TEAL = "287661"
MUTED = "536D70"
PALE = "E5F0E9"
ORANGE = "964D32"


def color(code):
    return RGBColor.from_string(code.lstrip("#"))


def clear_slides(pr):
    for uid in list(pr.slides._sldIdLst):
        pr.part.drop_rel(uid.rId)
        pr.slides._sldIdLst.remove(uid)


def layout(pr, where):
    if isinstance(where, str):
        return unique(
            (l for m in pr.slide_masters for l in m.slide_layouts if l.name == where),
            "named target layout",
        )
    m, i = where
    return pr.slide_masters[int(m)].slide_layouts[int(i)]


def geometry(pr, rect):
    x, y, w, h = rect
    if w <= 0 or h <= 0 or min(x, y) < 0 or x + w > 1.001 or y + h > 1.001:
        raise ValueError("Object lies outside target canvas")
    return (
        int(x * pr.slide_width),
        int(y * pr.slide_height),
        int(w * pr.slide_width),
        int(h * pr.slide_height),
    )


def styling(run, size=None, bold=False, ink=None, face=None):
    if size:
        run.font.size = Pt(size)
    if bold:
        run.font.bold = True
    if ink:
        run.font.color.rgb = color(ink)
    if face:
        run.font.name = face
    run._r.get_or_add_rPr().set("cap", "none")


def fill(shape, contents, size=None, bold=False, ink=None, face=None, margin=0):
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = Pt(margin)
    tf.margin_top = tf.margin_bottom = Pt(margin)
    for i, line in enumerate(str(contents).splitlines() or [""]):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        run = par.add_run()
        run.text = line
        styling(run, size, bold, ink, face)
    return shape


def slide_ink(sl, ink):
    for source in (sl, sl.slide_layout, sl.slide_layout.slide_master):
        nodes = source._element.xpath("./p:cSld/p:bg/p:bgPr/a:solidFill/a:srgbClr")
        if nodes:
            h = nodes[0].get("val")
            if len(h) == 6:
                rgb = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
                linear = [
                    v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
                    for v in rgb
                ]
                if sum(v * w for v, w in zip(linear, (0.2126, 0.7152, 0.0722))) < 0.23:
                    return {INK: "F2F5F3", MUTED: "CFDAD8", TEAL: "9CDABE"}.get(
                        ink, ink
                    )
            break
    return ink


@lru_cache(maxsize=80)
def typeface(size, han):
    from PIL import ImageFont

    try:
        pattern = "sans-serif:lang=zh-cn" if han else "sans-serif"
        path = subprocess.check_output(
            ["fc-match", "-f", "%{file}", pattern], text=True
        ).strip()
        return ImageFont.truetype(path, size * 4)
    except (OSError, subprocess.SubprocessError):
        return None


def fit_size(pr, rect, txt, size, name):
    available = pr.slide_width * rect[2] / 12700 - 1
    height = pr.slide_height * rect[3] / 12700 + 1
    han = bool(re.search(r"[\u3000-\u9fff]", txt))
    for candidate in range(int(size), max(7, math.ceil(size * 0.76)) - 1, -1):
        f = typeface(candidate, han)
        rows = 0
        for paragraph in txt.splitlines() or [""]:
            used = 0
            rows += 1
            for token in re.findall(r"[A-Za-z0-9+−.°μ%/–-]+|\s+|.", paragraph):
                width = (
                    f.getlength(token) / 4
                    if f
                    else (candidate * len(token) * (0.93 if han else 0.52))
                )
                if width > available:
                    rows += 99
                    break
                if used and used + width > available:
                    rows += 1
                    used = 0
                used += width
        if rows * candidate * 1.21 <= height:
            return candidate
    raise ValueError(
        f"Text does not fit {name}; shorten it, enlarge the target area or split the slide"
    )


def label(pr, sl, rect, txt, name, size=18, ink=INK, bold=False, face=None):
    sh = sl.shapes.add_textbox(*geometry(pr, rect))
    sh.name = name
    return fill(
        sh, txt, fit_size(pr, rect, txt, size, name), bold, slide_ink(sl, ink), face, 0
    )


def add_page(pr, item):
    s = pr.slides.add_slide(layout(pr, item["layout"]))
    title = s.shapes.title
    if title is None:
        title = label(
            pr,
            s,
            [0.063, 0.06, 0.865, 0.15],
            item["claim"],
            "Page claim",
            29,
            INK,
            True,
        )
    else:
        fill(title, item["claim"], item.get("title_size"), margin=1)
        title.name = "Page claim"
    for sh in list(s.shapes):
        if (
            sh != title
            and sh.is_placeholder
            and sh.placeholder_format.type
            not in (
                PP_PLACEHOLDER.DATE,
                PP_PLACEHOLDER.FOOTER,
                PP_PLACEHOLDER.SLIDE_NUMBER,
            )
            and sh.has_text_frame
            and not sh.text
        ):
            parent = sh._element.getparent()
            parent.remove(sh._element)
    return s


def notes(s, message):
    tf = s.notes_slide.notes_text_frame
    if tf is None:
        raise ValueError("Template has no editable notes body")
    tf.text = message


def source(ev, key, ref, role):
    if isinstance(ref, dict):
        ref = [ref]
    if not ref:
        raise ValueError("Missing source for " + key)
    return [ev.bind(key, x, role) for x in ref]


def crop(pr, sl, root, ev, key, item, rect):
    ref = item["source"]
    source(ev, key, ref, "figure crop")
    if "page" not in ref or "box" not in ref:
        raise ValueError(
            "A source figure requires physical PDF page and crop coordinates"
        )
    with pymupdf.open(original(root, ref["file"])) as doc:
        page = doc[ref["page"] - 1]
        area = pymupdf.Rect(ref["box"])
        pix = page.get_pixmap(matrix=pymupdf.Matrix(2.5, 2.5), clip=area, alpha=False)
        data = pix.tobytes("png")
    l, t, w, h = geometry(pr, rect)
    scale = min(w / pix.width, h / pix.height)
    ww = int(pix.width * scale)
    hh = int(pix.height * scale)
    pic = sl.shapes.add_picture(
        io.BytesIO(data), l + (w - ww) // 2, t + (h - hh) // 2, ww, hh
    )
    pic.name = key
    return pic


def table(pr, sl, ev, key, it, rect):
    head = it["headers"]
    raw = it["rows"]
    cells = []
    for i, row in enumerate(raw):
        if len(row) != len(head):
            raise ValueError("Table does not match its headers")
        cells.append(
            [
                str(ev.bind(key + f"-r{i + 1}", v, "table value"))
                if isinstance(v, dict)
                else str(v)
                for v in row
            ]
        )
    tbl = sl.shapes.add_table(len(raw) + 1, len(head), *geometry(pr, rect))
    tbl.name = key
    obj = tbl.table
    for ri, row in enumerate([head, *cells]):
        for ci, val in enumerate(row):
            c = obj.cell(ri, ci)
            c.text = val
            c.margin_left = c.margin_right = Pt(5)
            c.margin_top = c.margin_bottom = Pt(2)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            c.fill.fore_color.rgb = color(
                TEAL if ri == 0 else PALE if ri % 2 else "FFFFFF"
            )
            for para in c.text_frame.paragraphs:
                for run in para.runs:
                    styling(
                        run, it.get("size", 14), ri == 0, "FFFFFF" if ri == 0 else INK
                    )
    return tbl


def locators(refs):
    def loc(r):
        ps = [r["file"]]
        for k, label in (
            ("page", "p."),
            ("block", "¶"),
            ("row", "row "),
            ("column", ""),
            ("slide", "slide "),
            ("line", "line "),
            ("pointer", ""),
        ):
            if k in r:
                ps.append(label + str(r[k]))
        return " ".join(ps)

    if isinstance(refs, dict):
        refs = [refs]
    return " · ".join(dict.fromkeys(loc(r) for r in refs))
