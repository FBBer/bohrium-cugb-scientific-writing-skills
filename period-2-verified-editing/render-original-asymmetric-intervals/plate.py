"""Editable SVG components for legible printed research figures."""

from functools import lru_cache
from io import BytesIO
from lxml import etree as xml
from math import ceil, hypot, log10
import base64
import re
import subprocess

SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
INK = "#253B39"
SLATE = "#516960"
GREEN = "#267A64"
LEAF = "#79BB56"
BLUE = "#3F6692"
OCHRE = "#A45235"
PLUM = "#725D85"
RULE = "#D1DFD7"
LIGHT = "#F7FAF6"
CREAM = "#F8F5EF"
PALE = ("#E5F0E8", "#E9F0F8", "#F2E9DE", "#F1EBF5")
FONT = "Noto Sans CJK SC, Arial Unicode MS, sans-serif"


def add(parent, name, **props):
    return xml.SubElement(
        parent,
        f"{{{SVG}}}{name}",
        {k.replace("_", "-"): str(v) for k, v in props.items() if v is not None},
    )


def group(parent, key):
    return add(parent, "g", id=key)


def rect(parent, x, y, w, h, fill, stroke=None, radius=0):
    return add(
        parent, "rect", x=x, y=y, width=w, height=h, rx=radius, fill=fill, stroke=stroke
    )


def trace(parent, coords, color, thickness=1.5, dash=None, fill="none", closed=False):
    return add(
        parent,
        "polygon" if closed else "polyline",
        points=" ".join(f"{x:.3f},{y:.3f}" for x, y in coords),
        fill=fill,
        stroke=color,
        stroke_width=thickness,
        stroke_dasharray=dash,
        stroke_linecap="round",
        stroke_linejoin="round",
    )


def dot(parent, x, y, size=4.5, fill=GREEN, stroke="white", width=0.9):
    return add(
        parent,
        "circle",
        cx=x,
        cy=y,
        r=size,
        fill=fill,
        stroke=stroke,
        stroke_width=width,
    )


def arrow(parent, coords, color=GREEN, thickness=1.65, dash=None, head=7):
    a, b = coords[-2:]
    d = hypot(b[0] - a[0], b[1] - a[1])
    if d == 0:
        raise ValueError("The visible endpoint of an arrow needs a direction")
    head = min(head, d / 2)
    ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
    tail = (b[0] - ux * head, b[1] - uy * head)
    trace(parent, [*coords[:-1], tail], color, thickness, dash=dash)
    trace(
        parent,
        [
            b,
            (tail[0] - uy * head * 0.51, tail[1] + ux * head * 0.51),
            (tail[0] + uy * head * 0.51, tail[1] - ux * head * 0.51),
        ],
        color,
        0.5,
        fill=color,
        closed=True,
    )


@lru_cache(maxsize=1)
def font_choice():
    try:
        for request in ("Arial Unicode MS", "sans-serif:lang=zh-cn"):
            file, names = subprocess.check_output(
                ["fc-match", "-f", "%{file}\n%{family}", request], text=True, timeout=4
            ).splitlines()[:2]
            first = names.split(",")[0]
            if request != "Arial Unicode MS" or first == request:
                return file, first
    except (OSError, subprocess.SubprocessError, ValueError):
        return "", ""
    return "", ""


@lru_cache(maxsize=36)
def browser_font(size):
    from PIL import ImageFont

    try:
        return ImageFont.truetype(font_choice()[0], size)
    except OSError:
        return None


def measure(value, size):
    p = browser_font(size)
    if p:
        return p.getlength(value)
    return sum(size * (0.61 if ord(c) < 128 else 1) for c in value)


def wrap(phrase, size, room):
    lines = []
    for para in str(phrase).splitlines():
        line = ""
        units = re.findall(
            r"[-+−]?\d+(?:\.\d+)?(?:[–-]\d+(?:\.\d+)?)?(?:[ ]*(?:[A-Za-zµ°%]+)+)?|[A-Za-z]+[A-Za-z_/.·'-]*|\s+|.",
            para,
        )
        for unit in units:
            candidate = line + unit
            if (
                line
                and measure(candidate, size) > room
                and unit not in "，。！？、：；）】％"
            ):
                lines.append(line.rstrip())
                line = unit.lstrip()
            else:
                line = candidate
        if line.strip():
            lines.append(line.rstrip())
    return lines


def label(
    parent,
    x,
    y,
    value,
    room=850,
    size=16,
    ink=INK,
    bold=False,
    align="start",
    max_lines=1,
    minimum=None,
    leading=1.32,
):
    if value in (None, ""):
        return
    least = minimum if minimum is not None else max(9, size - 2)
    for test in range(size, least - 1, -1):
        lines = wrap(value, test, room * (0.92 if bold else 0.99))
        if (
            len(lines) <= max_lines
            and max((measure(l, test) for l in lines), default=0) <= room
        ):
            break
    else:
        raise ValueError(f"Text exceeds its actual page zone: {value}")
    for i, line in enumerate(lines):
        x0 = add(
            parent,
            "text",
            x=x,
            y=round(y + i * test * leading, 2),
            fill=ink,
            font_size=test,
            font_weight="700" if bold else None,
            text_anchor=align,
        )
        x0.text = line


def embed(parent, image, area):
    x, y, w, h = area
    f = BytesIO()
    image.save(f, format="PNG")
    p = add(parent, "image", x=x, y=y, width=w, height=h)
    p.set(
        f"{{{XLINK}}}href",
        "data:image/png;base64," + base64.b64encode(f.getvalue()).decode("ascii"),
    )


def page(text, h, width=1000):
    r = xml.Element(
        f"{{{SVG}}}svg",
        nsmap={None: SVG, "xlink": XLINK},
        viewBox=f"0 0 {width} {h}",
        width=f"{text.get('width_mm', 181)}mm",
        height=f"{text.get('width_mm', 181) / width * h:.3f}mm",
    )
    family = font_choice()[1]
    r.set("font-family", f"{family}, {FONT}" if family else FONT)
    rect(r, 0, 0, width, h, text.get("background", LIGHT))
    add(r, "title").text = text["title"]
    label(r, 48, 55, text["title"], width - 96, 31, GREEN, True, minimum=25)
    label(r, 49, 88, text.get("subtitle"), width - 98, 16, SLATE)
    return r


def save(root, file, text, h, width=1000):
    if text.get("credit"):
        trace(root, [(48, h - 46), (width - 48, h - 46)], RULE, 0.9)
        label(root, 48, h - 21, text["credit"], width - 96, 14, SLATE)
    xml.ElementTree(root).write(str(file), encoding="UTF-8", xml_declaration=True)


def linear_ticks(minimum, maximum, count=5):
    if minimum == maximum:
        buffer = max(1, abs(maximum) * 0.2)
        minimum, maximum = minimum - buffer, maximum + buffer
    inc = (maximum - minimum) / (count - 1)
    stride = 10 ** int(log10(inc) // 1)
    step = next(stride * i for i in (1, 2, 2.5, 5, 10) if stride * i >= inc)
    hi = ceil(maximum / step)
    lo = -ceil(-minimum / step)
    if lo == hi:
        hi += 1
    ticks = [float(f"{i * step:.11g}") for i in range(lo, hi + 1)]
    return ticks[0], ticks[-1], ticks


def scaled(value, domain, extent):
    return extent[0] + (value - domain[0]) * (extent[1] - extent[0]) / (
        domain[1] - domain[0]
    )
