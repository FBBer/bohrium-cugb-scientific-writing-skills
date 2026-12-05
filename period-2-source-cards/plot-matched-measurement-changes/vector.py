"""Readable editing primitives in a 1,000-unit vector coordinate system."""

from functools import lru_cache
from pathlib import Path
from copy import deepcopy
from difflib import SequenceMatcher
from lxml import etree as E
import re, subprocess, math, base64, io
from material import one, xdoc, source_path, norm

SVG = "http://www.w3.org/2000/svg"
XL = "http://www.w3.org/1999/xlink"
INK = "#18353c"
JADE = "#267a64"
BLUE = "#366b90"
OCHRE = "#aa6338"
MUTE = "#586d70"
GRID = "#ccd9d4"
PAPER = "#ffffff"
PALETTE = [JADE, BLUE, OCHRE, "#84658c", "#8a7536", "#2c7c7f"]


@lru_cache()
def face():
    for f in [
        "Noto Sans CJK SC",
        "Arial Unicode MS",
        "Source Han Sans SC",
        "Songti SC",
        "DejaVu Sans",
    ]:
        try:
            fam, _, path = (
                subprocess.check_output(
                    ["fc-match", "-f", "%{family}|%{file}", f], text=True
                )
                .strip()
                .partition("|")
            )
            if f in fam.split(","):
                return f, path
        except OSError:
            break
    return "sans-serif", None


@lru_cache(maxsize=90)
def font(size):
    from PIL import ImageFont

    return ImageFont.truetype(face()[1], int(size)) if face()[1] else None


def measure(s, size):
    ft = font(size)
    return (
        ft.getlength(s)
        if ft
        else sum(size * (0.98 if ord(c) > 255 else 0.56) for c in s)
    )


def wrap(s, size, limit):
    ret = []
    for line in str(s).splitlines() or [""]:
        row = ""
        for bit in re.findall(r"[A-Za-z0-9µμ°±.+/%−–-]+|\s+|.", line):
            if (
                row
                and measure(row + bit, size) > limit
                and bit not in "。，、；.,;:！？"
            ):
                ret.append(row.rstrip())
                row = bit.lstrip()
            else:
                row += bit
        ret.append(row.rstrip())
    return ret


def tag(g, k, **kv):
    q = E.SubElement(g, "{" + SVG + "}" + k)
    for a, v in kv.items():
        if v is not None:
            q.set(a.replace("_", "-"), str(v))
    return q


def group(g, id):
    return tag(g, "g", id=id)


def text(
    g, x, y, s, size=20, width=920, color=INK, bold=False, anchor="start", maxlines=5
):
    lines = wrap(s, size, width)
    if len(lines) > maxlines or any(measure(t, size) > width + 3 for t in lines):
        raise ValueError("Shorten or reposition label: " + str(s)[:80])
    q = tag(
        g,
        "text",
        x=x,
        y=y,
        font_family=face()[0],
        font_size=size,
        fill=color,
        font_weight="bold" if bold else "normal",
        text_anchor=anchor,
    )
    for i, l in enumerate(lines):
        tag(q, "tspan", x=x, dy=0 if not i else round(size * 1.28, 2)).text = l
    return len(lines)


def rect(g, x, y, w, h, fill=PAPER, stroke="none", sw=1, rx=0):
    return tag(
        g,
        "rect",
        x=x,
        y=y,
        width=w,
        height=h,
        fill=fill,
        stroke=stroke,
        stroke_width=sw,
        rx=rx,
    )


def points(g, xy, stroke=INK, sw=2, fill="none", dash=None, closed=False):
    return tag(
        g,
        "polygon" if closed else "polyline",
        points=" ".join(f"{x:.3f},{y:.3f}" for x, y in xy),
        fill=fill,
        stroke=stroke,
        stroke_width=sw,
        stroke_dasharray=dash,
        stroke_linejoin="round",
    )


def dot(g, x, y, r=4, fill=JADE, stroke="none"):
    return tag(g, "circle", cx=x, cy=y, r=r, fill=fill, stroke=stroke, stroke_width=1)


def route(g, xy, color, mark="arrow", dash=None):
    xy = [t for j, t in enumerate(xy) if j == 0 or t != xy[j - 1]]
    if len(xy) < 2:
        raise ValueError("Connection has no length")
    points(g, xy, color, 2.7, dash=dash)
    x, y = xy[-1]
    a, b = xy[-2]
    length = math.hypot(x - a, y - b)
    dx = (x - a) / length
    dy = (y - b) / length
    if mark == "arrow":
        points(
            g,
            [
                (x, y),
                (x - dx * 12 + dy * 5, y - dy * 12 - dx * 5),
                (x - dx * 12 - dy * 5, y - dy * 12 + dx * 5),
            ],
            color,
            1,
            color,
            closed=True,
        )
    elif mark == "bar":
        points(g, [(x + dy * 8, y - dx * 8), (x - dy * 8, y + dx * 8)], color, 3)
    elif mark != "none":
        raise ValueError("Unknown endpoint shape")


def art(p, height=610):
    width = float(p.get("width_mm", 180))
    root = E.Element(
        "{" + SVG + "}svg",
        nsmap={None: SVG, "xlink": XL},
        width=f"{width:g}mm",
        height=f"{width * height / 1000:g}mm",
        viewBox=f"0 0 1000 {height}",
    )
    tag(root, "title").text = p["title"]
    rect(root, 0, 0, 1000, height)
    g = group(root, "figure-heading")
    text(g, 45, 50, p["title"], 30, 910, bold=True, maxlines=1)
    text(g, 46, 86, p.get("subtitle", ""), 17, 902, MUTE, maxlines=1)
    return root


def footer(g, p, h):
    text(
        group(g, "source-caption"),
        45,
        h - 24,
        p.get("caption", ""),
        15,
        916,
        MUTE,
        maxlines=1,
    )


def store_svg(g, out):
    E.ElementTree(g).write(str(out), encoding="utf-8", xml_declaration=True)


def embed(g, image, x, y, w, h):
    b = io.BytesIO()
    image.save(b, format="PNG")
    a = tag(
        g, "image", x=x, y=y, width=w, height=h, preserveAspectRatio="xMidYMid meet"
    )
    a.set(
        "{" + XL + "}href",
        "data:image/png;base64," + base64.b64encode(b.getvalue()).decode(),
    )
    return a


def patch(root, out, p, ledger):
    src = source_path(root, p["original"])
    ledger.take(
        "original-art", {"file": p["original"], "whole": True}, "editable source"
    )
    s = xdoc(src)
    logs = []
    for i, edit in enumerate(p["edits"], 1):
        target = edit["id"]
        e = one(s.xpath("//*[@id=$k]", k=target), "editable source object")
        ledger.refs(target, edit["source"], "change request")
        if "attr" in edit:
            k = edit["attr"]
            if e.get(k) != edit["old"]:
                raise ValueError("Original SVG attribute differs")
            if edit.get("new") is None:
                e.attrib.pop(k, None)
            else:
                e.set(k, str(edit["new"]))
        else:
            ns = [a for a in e.iter() if a.text is not None]
            if any(q.tail and q.tail.strip() for q in e.iterdescendants()):
                raise ValueError("Select a single run for SVG mixed content")
            chunks = [a.text or "" for a in ns]
            txt = "".join(chunks)
            old = edit["old"]
            new = edit["new"]
            if not old or txt.count(old) != 1:
                raise ValueError("Original label is ambiguous")
            st = txt.index(old)
            owners = [j for j, v in enumerate(chunks) for _ in v]
            newowners = list(owners[:st])
            for tagname, a, b, c, d in SequenceMatcher(
                None, old, new, autojunk=False
            ).get_opcodes():
                if a == b:
                    newowners.extend(
                        [owners[st + a - 1] if a else owners[st]] * (d - c)
                    )
                else:
                    newowners.extend(
                        owners[st + a + (k * (b - a)) // (d - c)] for k in range(d - c)
                    )
            newowners += owners[st + len(old) :]
            rgb = [""] * len(ns)
            for j, ch in zip(newowners, txt[:st] + new + txt[st + len(old) :]):
                rgb[j] += ch
            for e, v in zip(ns, rgb):
                e.text = v
        logs.append(
            {
                "id": target,
                "field": edit.get("attr", "text"),
                "before": edit["old"],
                "after": edit.get("new"),
            }
        )
    if not logs:
        raise ValueError("List the requested edits to the original")
    store_svg(s.getroot(), out)
    return {"changes": logs}
