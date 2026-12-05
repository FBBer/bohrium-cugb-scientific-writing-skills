"""Editable vector primitives and reference-preserving local edits to an original SVG."""

from pathlib import Path
from functools import lru_cache
import math, re, shutil, subprocess
from lxml import etree as E
from casework import xml, unique, local, original, norm, digest, replace_runs

NS = "http://www.w3.org/2000/svg"
INK = "#183d43"
TEAL = "#267a64"
BLUE = "#316a8c"
ORANGE = "#9c5637"
LIGHT = "#e7f1e9"
MUTE = "#516a6d"
PALE = "#f4f1e8"
PINK = "#f6e9df"


def el(parent, tag, **attrs):
    node = E.SubElement(parent, "{" + NS + "}" + tag)
    for k, v in attrs.items():
        if v is not None:
            node.set(k.replace("_", "-"), str(v))
    return node


@lru_cache()
def font():
    try:
        for family in (
            "Noto Sans CJK SC",
            "Arial Unicode MS",
            "Source Han Sans SC",
            "Songti SC",
        ):
            found = (
                subprocess.check_output(
                    ["fc-match", "-f", "%{family}", family], text=True
                )
                .strip()
                .split(",")
            )
            if family in found:
                return family
        f = (
            subprocess.check_output(
                ["fc-match", "-f", "%{family}", "sans-serif:lang=zh-cn"], text=True
            )
            .strip()
            .split(",")[0]
        )
        if f:
            return f
    except (OSError, subprocess.CalledProcessError):
        pass
    return "sans-serif"


@lru_cache(maxsize=64)
def face(size):
    try:
        from PIL import ImageFont

        p = subprocess.check_output(
            ["fc-match", "-f", "%{file}", font()], text=True
        ).strip()
        return ImageFont.truetype(p, int(size))
    except (OSError, ImportError, subprocess.CalledProcessError):
        return None


def width(txt, size):
    f = face(size)
    return (
        f.getlength(str(txt))
        if f
        else sum(size * (1 if ord(c) > 255 else 0.58) for c in str(txt))
    )


def lines(txt, size, width_limit):
    result = []
    for source in str(txt).splitlines() or [""]:
        words = re.findall(
            r"[A-Za-z0-9µμ°±.+/%−–-]+(?:['’][A-Za-z]+)?|[ \t]+|.", source
        )
        current = ""
        for word in words:
            if word in "，。、：；！？）】〉”’.,;:!?" and current.strip():
                current += word
                continue
            if current and width(current + word, size) > width_limit:
                result.append(current.rstrip())
                current = word.lstrip()
            else:
                current += word
        result.append(current.rstrip())
    return result


def text(
    g, x, y, txt, size=20, color=INK, bold=False, anchor="start", maxw=None, id=None
):
    rows = lines(txt, size, maxw) if maxw else str(txt).split("\n")
    node = el(
        g,
        "text",
        x=x,
        y=y,
        font_size=size,
        font_family=font(),
        fill=color,
        font_weight="bold" if bold else "normal",
        text_anchor=anchor,
        id=id,
    )
    for j, row in enumerate(rows):
        el(node, "tspan", x=x, dy=0 if j == 0 else round(size * 1.33, 1)).text = row
    return node


def box(g, x, y, w, h, fill="none", edge="none", sw=1, rx=0, **kw):
    return el(
        g,
        "rect",
        x=x,
        y=y,
        width=w,
        height=h,
        fill=fill,
        stroke=edge,
        stroke_width=sw,
        rx=rx,
        **kw,
    )


def path(g, pts, stroke=INK, sw=2, dash=None, fill="none"):
    return el(
        g,
        "polyline",
        points=" ".join(f"{x:.2f},{y:.2f}" for x, y in pts),
        fill=fill,
        stroke=stroke,
        stroke_width=sw,
        stroke_dasharray=dash,
        stroke_linejoin="round",
    )


def circ(g, x, y, r, color=TEAL, edge="none", sw=1):
    return el(g, "circle", cx=x, cy=y, r=r, fill=color, stroke=edge, stroke_width=sw)


def arrow(g, pts, color=INK, kind="arrow", dash=None):
    if len(pts) < 2 or pts[-1] == pts[-2]:
        raise ValueError("A relation needs distinct endpoints")
    path(g, pts, color, 2.5, dash)
    x, y = pts[-1]
    u, v = pts[-2]
    d = math.hypot(x - u, y - v)
    a, b = (x - u) / d, (y - v) / d
    if kind == "bar":
        path(g, [(x - 8 * b, y + 8 * a), (x + 8 * b, y - 8 * a)], color, 3.7)
    elif kind == "arrow":
        el(
            g,
            "polygon",
            points=f"{x},{y} {x - 11 * a + 5 * b},{y - 11 * b - 5 * a} {x - 11 * a - 5 * b},{y - 11 * b + 5 * a}",
            fill=color,
        )
    elif kind != "none":
        raise ValueError("Unknown relationship mark")


def frame(title, subtitle="", height=570):
    tree = E.Element(
        "{" + NS + "}svg",
        nsmap={None: NS},
        width="180mm",
        height=f"{height * 0.18:.2f}mm",
        viewBox=f"0 0 1000 {height}",
        version="1.1",
    )
    el(tree, "title").text = title
    box(tree, 0, 0, 1000, height, "#ffffff")
    g = el(tree, "g", id="heading")
    text(g, 43, 53, title, 32, INK, True, maxw=915)
    if subtitle:
        text(g, 44, 89, subtitle, 18, MUTE, maxw=910)
    return tree


def foot(g, content, height):
    if content:
        text(g, 43, height - 25, content, 16, MUTE, maxw=916, id="caption-source")


def save(doc, file):
    Path(file).parent.mkdir(parents=True, exist_ok=True)
    E.ElementTree(doc).write(str(file), encoding="utf-8", xml_declaration=True)


def bindrefs(ev, obj, refs, role):
    if isinstance(refs, dict):
        refs = [refs]
    if not refs:
        raise ValueError("Supply original evidence for " + obj)
    return [ev.bind(obj, r, role) for r in refs]


def edit_svg(root, file, plan, ev):
    src = original(root, plan["original"])
    doc = xml(src)
    log = []
    for i, op in enumerate(plan["edits"]):
        if "id" in op:
            sel = doc.xpath("//*[@id=$target]", target=op["id"])
        elif "path" in op:
            sel = doc.xpath(
                op["path"],
                namespaces={k: v for k, v in doc.getroot().nsmap.items() if k},
            )
        else:
            raise ValueError("Identify the original SVG object from inspect")
        node = unique(sel, "original SVG object")
        where = doc.getpath(node)
        bindrefs(ev, op.get("id", where), op["source"], "edit justification")
        if "attribute" in op:
            key = op["attribute"]
            current = node.get(key)
            if current != op["old"]:
                raise ValueError(f"{where}: original {key} differs")
            if op.get("new") is None:
                node.attrib.pop(key, None)
            else:
                node.set(key, str(op["new"]))
        else:
            slots = [
                (el, "text")
                for el in node.iter()
                if isinstance(el.tag, str) and el.text
            ]
            if any(
                child.tail and child.tail.strip() for child in node.iterdescendants()
            ):
                raise ValueError(
                    "Select the precise nested text run for mixed SVG text"
                )
            old = op["old"]
            new = op["new"]
            full = "".join(getattr(e, k) or "" for e, k in slots)
            if not old or full.count(old) != 1:
                raise ValueError("Text edit is ambiguous in the original")
            replace_runs([e for e, k in slots], old, new)
        log.append(
            {
                "target": where,
                "object": node.get("id"),
                "attribute": op.get("attribute", "text"),
                "before": op["old"],
                "after": op.get("new"),
            }
        )
    if not log:
        raise ValueError("Supply the actual edits requested")
    save(doc.getroot(), file)
    return {"source_sha256": digest(src), "edits": log}
