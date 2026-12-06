"""Native diagram elements and physical typography for research plates."""

from functools import lru_cache
from io import BytesIO
from lxml import etree as X
from pathlib import Path
from PIL import ImageFont
import base64
import re
import subprocess

S = "http://www.w3.org/2000/svg"
XL = "http://www.w3.org/1999/xlink"
FG = "#233C36"
SUB = "#526A60"
TEAL = "#267A64"
MOSS = "#79BB56"
SKY = "#40658E"
CLAY = "#A55438"
LILAC = "#755781"
GRID = "#D7E1D7"
PAPER = "#F8FAF5"
WHITE = "#FFFFFF"
PALE = ("#E7F2E9", "#E8EEF8", "#F2E9DE", "#F0EAF5")
TONES = (TEAL, SKY, CLAY, LILAC)


@lru_cache(maxsize=1)
def face():
    try:
        for family in ("Arial Unicode MS", "sans-serif:lang=zh-cn"):
            name, path = subprocess.check_output(
                ["fc-match", "-f", "%{family}\n%{file}", family], timeout=3, text=True
            ).splitlines()[:2]
            name = name.split(",")[0]
            if family != "Arial Unicode MS" or name == family:
                return name, path
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    return "Noto Sans CJK SC", ""


@lru_cache(maxsize=48)
def _font(size):
    try:
        return ImageFont.truetype(face()[1], size)
    except OSError:
        return None


def width(value, size):
    f = _font(size)
    return (
        f.getlength(value)
        if f
        else sum(size * (0.62 if ord(k) < 128 else 1) for k in value)
    )


def fit(value, size, max_width, max_rows=1):
    lines = []
    for text in str(value).splitlines():
        line = ""
        for v in re.findall(
            r"[+\-−]?\d+(?:\.\d+)?(?:[–-]\d+(?:\.\d+)?)?(?:[ ]*[A-Za-zµμ°%]+)?|[A-Za-z]+[A-Za-z_/’.:-]*|\s+|.",
            text,
        ):
            q = line + v
            if line and width(q, size) > max_width and v not in "。！？，；、）】％":
                lines.append(line.rstrip())
                line = v.lstrip()
            else:
                line = q
        if line:
            lines.append(line.rstrip())
    if len(lines) > max_rows or any(width(x, size) > max_width * 1.04 for x in lines):
        raise ValueError(f"Label does not fit at a readable size: {value}")
    return lines


def e(root, tag, **a):
    return X.SubElement(
        root,
        f"{{{S}}}{tag}",
        {k.replace("_", "-"): str(v) for k, v in a.items() if v is not None},
    )


def group(root, name):
    return e(root, "g", id=name)


def block(r, x, y, w, h, fill, stroke=None, rx=0):
    return e(r, "rect", x=x, y=y, width=w, height=h, fill=fill, stroke=stroke, rx=rx)


def txt(r, x, y, s, w=850, px=16, c=FG, b=False, anchor="start", rows=1):
    if s in (None, ""):
        return
    for size in range(px, max(9, px - 2) - 1, -1):
        try:
            lines = fit(s, size, w * (0.94 if b else 0.99), rows)
        except ValueError:
            if size == max(9, px - 2):
                raise
            continue
        break
    for i, v in enumerate(lines):
        e(
            r,
            "text",
            x=x,
            y=y + i * size * 1.27,
            fill=c,
            font_size=size,
            font_weight=700 if b else None,
            text_anchor=anchor,
        ).text = v


def stroke(r, xy, c=TEAL, sw=1.5, ds=None, fill="none", closed=False):
    return e(
        r,
        "polygon" if closed else "polyline",
        points=" ".join(f"{x:.3f},{y:.3f}" for x, y in xy),
        fill=fill,
        stroke=c,
        stroke_width=sw,
        stroke_dasharray=ds,
        stroke_linecap="round",
        stroke_linejoin="round",
    )


def circle(r, x, y, rad, c=TEAL, outline=WHITE):
    return e(r, "circle", cx=x, cy=y, r=rad, fill=c, stroke=outline, stroke_width=1.3)


def arrow(r, xy, c=TEAL, ds=None):
    import math

    a, b = xy[-2:]
    q = math.dist(a, b)
    if q < 1e-7:
        raise ValueError("A directional segment is degenerate")
    dx, dy = (b[0] - a[0]) / q, (b[1] - a[1]) / q
    d = min(q * 0.5, 9)
    z = (b[0] - d * dx, b[1] - d * dy)
    stroke(r, [*xy[:-1], z], c, 1.7, ds)
    stroke(
        r,
        [
            b,
            (z[0] + d * 0.43 * dy, z[1] - d * 0.43 * dx),
            (z[0] - d * 0.43 * dy, z[1] + d * 0.43 * dx),
        ],
        c,
        0.8,
        fill=c,
        closed=True,
    )


def raster(r, image, frame):
    from hashlib import sha256

    x, y, w, h = frame
    k = min(w / image.width, h / image.height)
    q = (
        x + (w - image.width * k) / 2,
        y + (h - image.height * k) / 2,
        image.width * k,
        image.height * k,
    )
    data = BytesIO()
    image.save(data, format="PNG")
    item = e(r, "image", x=q[0], y=q[1], width=q[2], height=q[3])
    item.set(
        f"{{{XL}}}href",
        "data:image/png;base64," + base64.b64encode(data.getvalue()).decode(),
    )
    return {
        "pixels": [image.width, image.height],
        "rgb_sha256": sha256(image.tobytes()).hexdigest(),
        "output_area": q,
    }


def deck(title, height, width_mm=181):
    root = X.Element(
        f"{{{S}}}svg",
        nsmap={None: S, "xlink": XL},
        viewBox=f"0 0 1000 {height}",
        width=f"{width_mm}mm",
        height=f"{width_mm * height / 1000:.3f}mm",
    )
    root.set("font-family", f"{face()[0]}, Arial Unicode MS, sans-serif")
    block(root, 0, 0, 1000, height, PAPER)
    e(root, "title").text = title["title"]
    txt(root, 48, 52, title["title"], 903, 30, TEAL, True)
    txt(root, 49, 85, title.get("subtitle"), 899, 16, SUB)
    return root


def end(root, out, plan, height):
    if plan.get("credit"):
        stroke(root, [(48, height - 46), (952, height - 46)], GRID, 1)
        txt(root, 48, height - 22, plan["credit"], 900, 14, SUB)
    X.ElementTree(root).write(str(out), encoding="utf-8", xml_declaration=True)
