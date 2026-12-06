"""Editable SVG primitives sized in final millimetres."""

from __future__ import annotations
from functools import lru_cache
from io import BytesIO
import base64
import math
import re
import subprocess
import xml.etree.ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
ET.register_namespace("", SVG)
ET.register_namespace("xlink", XLINK)
INK = "#203C3B"
MUTE = "#4D6864"
JADE = "#267A64"
LEAF = "#79BB56"
BLUE = "#416794"
EARTH = "#A75C36"
PURPLE = "#775884"
GRID = "#D6E0DB"
PAPER = "#F9FBF8"
WHITE = "#FFFFFF"
PALE = ("#E8F2E9", "#F3ECE2", "#EBF1F8", "#F1ECF3")
FONT = "Arial Unicode MS, Noto Sans CJK SC, sans-serif"


def tag(parent, kind, **attrs):
    return ET.SubElement(
        parent,
        "{" + SVG + "}" + kind,
        {k.replace("_", "-"): str(v) for k, v in attrs.items() if v is not None},
    )


def g(parent, key):
    return tag(parent, "g", id=str(key))


def rect(parent, x, y, w, h, fill=WHITE, stroke=None, sw=1, rounding=0):
    return tag(
        parent,
        "rect",
        x=x,
        y=y,
        width=w,
        height=h,
        fill=fill,
        stroke=stroke,
        stroke_width=sw,
        rx=rounding,
    )


def circle(parent, x, y, r, fill=JADE, stroke=None, sw=1):
    return tag(
        parent,
        "circle",
        cx=f"{x:.4f}",
        cy=f"{y:.4f}",
        r=r,
        fill=fill,
        stroke=stroke,
        stroke_width=sw,
    )


def poly(parent, points, stroke=JADE, width=1.9, dash=None, fill="none", closed=False):
    return tag(
        parent,
        "polygon" if closed else "polyline",
        points=" ".join(f"{x:.4f},{y:.4f}" for x, y in points),
        stroke=stroke,
        stroke_width=width,
        stroke_dasharray=dash,
        fill=fill,
        stroke_linecap="round",
        stroke_linejoin="round",
    )


def arrow(parent, points, stroke=JADE, width=1.9, mark="arrow", dash=None):
    clean = []
    for xy in points:
        xy = tuple(xy)
        if not clean or xy != clean[-1]:
            clean.append(xy)
    if len(clean) < 2:
        raise ValueError("An edge needs a nonzero physical direction")
    (ax, ay), (bx, by) = clean[-2:]
    arc = math.dist((ax, ay), (bx, by))
    sx, sy = (bx - ax) / arc, (by - ay) / arc
    if mark in ("endbar", "circle"):
        k = min(7, arc * 0.47)
        bx, by = clean[-1] = (bx - k * sx, by - k * sy)
    poly(parent, clean, stroke, width, dash)
    if mark == "arrow":
        poly(
            parent,
            [
                (bx, by),
                (bx - 10 * sx + 4 * sy, by - 10 * sy - 4 * sx),
                (bx - 10 * sx - 4 * sy, by - 10 * sy + 4 * sx),
            ],
            stroke,
            0.5,
            fill=stroke,
            closed=True,
        )
    elif mark == "open":
        poly(
            parent,
            [
                (bx - 10 * sx + 4 * sy, by - 10 * sy - 4 * sx),
                (bx, by),
                (bx - 10 * sx - 4 * sy, by - 10 * sy + 4 * sx),
            ],
            stroke,
            2,
        )
    elif mark == "endbar":
        poly(
            parent,
            [(bx + 8 * sy, by - 8 * sx), (bx - 8 * sy, by + 8 * sx)],
            stroke,
            2.9,
        )
    elif mark == "circle":
        circle(parent, bx, by, 4, WHITE, stroke, 1.9)
    elif mark != "none":
        raise ValueError("Unknown scientific arrow head")
    return clean


@lru_cache(maxsize=30)
def font_for(px):
    try:
        from PIL import ImageFont

        f = subprocess.check_output(
            ["fc-match", "-f", "%{file}", "sans-serif:lang=zh-cn"], timeout=3, text=True
        ).strip()
        return ImageFont.truetype(f, px * 4)
    except (ImportError, OSError, subprocess.SubprocessError):
        return None


def width(s, px):
    f = font_for(px)
    return (
        f.getlength(s) / 4 if f else sum(px * (1 if ord(a) > 255 else 0.62) for a in s)
    )


def lines(s, px, w):
    out = []
    for paragraph in str(s).splitlines():
        inn = []
        for part in re.findall(
            r"[-<>≤≥−+]?\d+(?:\.\d+)?(?:[–−-]\d+(?:\.\d+)?)?(?:[ ]*(?:[A-Za-zµ°%]+(?:/[A-Za-zµ°%]+)*|分钟|英尺|毫米|秒))?|[A-Za-z0-9_.:×/()-]+|\s+|.",
            paragraph,
        ):
            if inn and len(part) == 1 and part in "，。、：？！；）》":
                inn[-1] += part
            else:
                inn.append(part)
        row = ""
        for val in inn:
            next_ = row + val if row else val.lstrip()
            if row and width(next_, px) > w:
                out.append(row.rstrip())
                row = val.lstrip()
            else:
                row = next_
        out.append(row.rstrip())
    return out or [""]


def word(
    parent, x, y, value, w=900, px=17, fill=INK, weight=400, align="start", max_rows=2
):
    if value is None or not str(value).strip():
        return None
    while px >= 11:
        rows = lines(value, px, w)
        if len(rows) <= max_rows and max(width(i, px) for i in rows) <= w + 1:
            break
        px -= 1
    else:
        raise ValueError(f"Shorten the text for its allocated area: {str(value)[:80]}")
    q = tag(
        parent,
        "text",
        x=x,
        y=y,
        font_family=FONT,
        font_size=px,
        font_weight=weight,
        fill=fill,
        text_anchor=align,
    )
    for i, v in enumerate(rows):
        tag(q, "tspan", x=x, dy="0" if not i else "1.26em").text = v
    return q


def picture(parent, image, x, y, w, h):
    s = BytesIO()
    image.save(s, format="PNG")
    ob = tag(
        parent,
        "image",
        x=f"{x:.4f}",
        y=f"{y:.4f}",
        width=f"{w:.4f}",
        height=f"{h:.4f}",
        preserveAspectRatio="xMidYMid meet",
    )
    ob.set(
        "{" + XLINK + "}href",
        "data:image/png;base64," + base64.b64encode(s.getvalue()).decode(),
    )
    return ob


def canvas(plan, height):
    mm = float(plan.get("width_mm", 181))
    if not 60 <= mm <= 400 or not 260 <= height <= 1800:
        raise ValueError("Invalid paper canvas dimensions")
    root = ET.Element(
        "{" + SVG + "}svg",
        {
            "viewBox": f"0 0 1000 {height}",
            "width": f"{mm:g}mm",
            "height": f"{mm * height / 1000:g}mm",
        },
    )
    tag(root, "title").text = plan["title"]
    rect(root, 0, 0, 1000, height, plan.get("paper", PAPER))
    word(root, 46, 53, plan["title"], 907, 30, JADE, 700, max_rows=1)
    word(root, 46, 88, plan.get("subtitle"), 907, 17, MUTE, max_rows=1)
    return root


def save(root, file, plan, height):
    if plan.get("credit"):
        poly(root, [(46, height - 43), (954, height - 43)], GRID, 0.9)
        word(root, 47, height - 20, plan["credit"], 908, 14, MUTE, max_rows=1)
    ids = [v.get("id") for v in root.iter() if v.get("id")]
    if len(ids) != len(set(ids)):
        raise ValueError("Every editable SVG object needs a unique ID")
    ET.ElementTree(root).write(file, encoding="utf-8", xml_declaration=True)


def scale(a, b, nt=5):
    if not math.isfinite(a) or not math.isfinite(b) or b < a:
        raise ValueError("Invalid display range")
    if b == a:
        v = max(abs(a) * 0.1, 0.5)
        a, b = a - v, b + v
    delta = (b - a) / nt
    mag = 10 ** math.floor(math.log10(delta))
    step = next(i * mag for i in (1, 2, 2.5, 5, 10) if i * mag >= delta * (1 - 1e-12))
    lo = step * math.floor(a / step)
    hi = step * math.ceil(b / step)
    ticks = [
        0 if abs(lo + j * step) < 1e-9 * step else lo + j * step
        for j in range(round((hi - lo) / step) + 1)
    ]
    return lo, hi, ticks
