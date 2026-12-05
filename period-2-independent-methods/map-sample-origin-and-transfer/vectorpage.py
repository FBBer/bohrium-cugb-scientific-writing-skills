"""Physical-size SVG pages with named datums, text, and shape-based marks."""

import re
import subprocess
from functools import lru_cache
from xml.etree import ElementTree as E
from pathlib import Path

SVG = "http://www.w3.org/2000/svg"
E.register_namespace("", SVG)
INK = "#203C3B"
MUTE = "#536B67"
TEAL = "#267A64"
GREEN = "#79BB56"
BLUE = "#365F8B"
ORANGE = "#9E532E"
VIOLET = "#79597F"
GRID = "#D5DFDA"
PAPER = "#FBFCF9"
FAMILY = "Arial Unicode MS, Noto Sans CJK SC, sans-serif"
PALE = ["#E9F2EB", "#F3EEE5", "#EAF0F6", "#F1EDF5"]


@lru_cache(maxsize=35)
def _font(size, text_is_cjk):
    try:
        from PIL import ImageFont

        family = "sans-serif:lang=zh-cn" if text_is_cjk else "sans-serif"
        file = subprocess.check_output(
            ["fc-match", "-f", "%{file}", family], text=True, timeout=3
        ).strip()
        return ImageFont.truetype(file, size * 4)
    except (ImportError, OSError, subprocess.SubprocessError):
        return None


def measure(txt, size):
    font = _font(int(size), True)
    if font:
        return font.getlength(txt) / 4
    return sum(size * (1 if ord(x) > 255 else 0.62) for x in txt)


def wrap(txt, width, size):
    rows = []
    for strip in str(txt).split("\n"):
        words = re.findall(
            r"[<>≤≥−+-]?\d+(?:\.\d+)?(?:[  ]*(?:[A-Za-z°%]+(?:/[A-Za-z°%]+)*|秒|分钟|毫米|毫升|厘米|千克|英尺|伏特))?|[A-Za-z0-9.+/%−–°×_-]+|\s+|.",
            strip,
        )
        closing = frozenset("，。！？：；、）》”」』％")
        chunks = []
        for word in words:
            if len(word) == 1 and word in closing and chunks:
                chunks[-1] += word
            else:
                chunks.append(word)
        words = chunks
        line = ""
        for word in words:
            if not line or measure(line + word, size) <= width:
                line += word if line else word.lstrip()
            else:
                rows.append(line.rstrip())
                line = word.lstrip()
        rows.append(line.rstrip())
    return rows


def add(root, kind, **p):
    return E.SubElement(
        root,
        "{" + SVG + "}" + kind,
        {k.replace("_", "-"): str(v) for k, v in p.items() if v is not None},
    )


def box(root, x, y, w, h, fill=PAPER, stroke=None, sw=1, r=0):
    return add(
        root,
        "rect",
        x=x,
        y=y,
        width=w,
        height=h,
        fill=fill,
        stroke=stroke,
        stroke_width=sw,
        rx=r,
    )


def ellipse(root, x, y, rx, ry, fill, stroke=None, sw=1.45):
    return add(
        root,
        "ellipse",
        cx=round(x, 4),
        cy=round(y, 4),
        rx=rx,
        ry=ry,
        fill=fill,
        stroke=stroke,
        stroke_width=sw,
    )


def path(root, pts, color=INK, width=1.7, dash=None, fill="none"):
    return add(
        root,
        "polyline",
        points=" ".join(f"{x:.4f},{y:.4f}" for x, y in pts),
        fill=fill,
        stroke=color,
        stroke_width=width,
        stroke_dasharray=dash,
        stroke_linejoin="round",
        stroke_linecap="round",
    )


def label(
    root, x, y, value, size=17, width=600, shade=INK, weight=400, align="start", rows=2
):
    content = str(value)
    if not content:
        return
    while size >= 11:
        layout = wrap(content, width, size)
        if (
            len(layout) <= rows
            and max(map(lambda q: measure(q, size), layout), default=0) <= width + 1
        ):
            break
        size -= 1
    else:
        raise ValueError(f"Text exceeds its space: {content[:72]}")
    ob = add(
        root,
        "text",
        x=x,
        y=y,
        font_size=size,
        font_family=FAMILY,
        font_weight=weight,
        fill=shade,
        text_anchor=align,
    )
    for j, value in enumerate(layout):
        add(ob, "tspan", x=x, dy="0" if j == 0 else "1.28em").text = value
    return ob


def group(root, key):
    return add(root, "g", id=key)


def arrow(root, coords, color=TEAL, width=2, dash=None, end="arrow"):
    import math

    good = []
    for point in coords:
        if not good or point != good[-1]:
            good.append(point)
    if len(good) < 2:
        raise ValueError("Link has no length")
    x, y = good[-1]
    ax, ay = good[-2]
    length = math.dist((ax, ay), (x, y))
    dx, dy = (x - ax) / length, (y - ay) / length
    if end in ("bar", "ring"):
        retreat = min(6, length * 0.55)
        x, y = x - dx * retreat, y - dy * retreat
        good[-1] = (x, y)
    path(root, good, color, width, dash)
    if end == "arrow":
        add(
            root,
            "polygon",
            points=f"{x},{y} {x - dx * 12 + dy * 4:.3f},{y - dy * 12 - dx * 4:.3f} {x - dx * 12 - dy * 4:.3f},{y - dy * 12 + dx * 4:.3f}",
            fill=color,
        )
    elif end == "bar":
        path(root, [(x + dy * 7, y - dx * 7), (x - dy * 7, y + dx * 7)], color, 3)
    elif end == "open":
        path(
            root,
            [
                (x - dx * 9 + dy * 5, y - dy * 9 - dx * 5),
                (x, y),
                (x - dx * 9 - dy * 5, y - dy * 9 + dx * 5),
            ],
            color,
            1.8,
        )
    elif end == "ring":
        ellipse(root, x, y, 4.5, 4.5, PAPER, color, 2)


def start(plan, height):
    w = float(plan.get("width_mm", 180))
    if not 65 <= w <= 400 or not 190 <= height <= 2000:
        raise ValueError("Check final paper dimensions")
    s = E.Element(
        "{" + SVG + "}svg",
        {
            "width": f"{w:g}mm",
            "height": f"{w * height / 1000:g}mm",
            "viewBox": f"0 0 1000 {height}",
        },
    )
    add(s, "title").text = plan["title"]
    box(s, 0, 0, 1000, height)
    label(s, 48, 54, plan["title"], 31, 900, INK, 700, rows=1)
    if plan.get("subtitle"):
        label(s, 49, 87, plan["subtitle"], 17, 902, MUTE, rows=1)
    return s


def finish(root, plan, height, out):
    if plan.get("caption"):
        path(root, [(47, height - 45), (953, height - 45)], GRID, 0.8)
        label(
            group(root, "caption"),
            48,
            height - 22,
            plan["caption"],
            15,
            905,
            MUTE,
            rows=1,
        )
    keys = [x.get("id") for x in root.iter() if x.get("id")]
    if len(keys) != len(set(keys)):
        raise ValueError("Editable SVG object IDs must be unique")
    E.ElementTree(root).write(out, encoding="utf-8", xml_declaration=True)


def lane_heading(root, baseline, content, routes, left=65, right=942, size=16):
    obstacles = []
    ymin, ymax = baseline - size - 3, baseline + 4
    for route in routes:
        for (x1, y1), (x2, y2) in zip(route, route[1:]):
            if y1 == y2:
                if ymin <= y1 <= ymax:
                    obstacles.append((min(x1, x2) - 8, max(x1, x2) + 8))
                continue
            a, b = sorted(((ymin - y1) / (y2 - y1), (ymax - y1) / (y2 - y1)))
            a, b = max(0, a), min(1, b)
            if a <= b:
                u, v = x1 + (x2 - x1) * a, x1 + (x2 - x1) * b
                obstacles.append((min(u, v) - 9, max(u, v) + 9))
    x = left
    width = measure(content, size) + 7
    for lo, hi in sorted(obstacles):
        if hi <= x:
            continue
        if x + width <= lo:
            break
        x = hi
    if x + width > right:
        raise ValueError(
            "Leave room for the compartment label beside routed connectors"
        )
    label(root, x, baseline, content, size, width, MUTE, 700, rows=1)
    return x


def chart_axis(lo, hi, count=4):
    import math

    if hi < lo or not all(math.isfinite(x) for x in (lo, hi)):
        raise ValueError("Invalid axis extent")
    if lo == hi:
        pad = max(abs(lo) / 8, 0.5)
        lo, hi = lo - pad, hi + pad
    want = (hi - lo) / count
    mag = 10 ** math.floor(math.log10(want))
    interval = next(
        x * mag for x in (1, 2, 2.5, 5, 10) if x * mag >= want * (1 - 1e-12)
    )
    a = math.floor(lo / interval) * interval
    b = math.ceil(hi / interval) * interval
    ticks = [
        0.0 if abs(a + i * interval) < interval * 1e-8 else a + i * interval
        for i in range(round((b - a) / interval) + 1)
    ]
    return a, b, ticks
