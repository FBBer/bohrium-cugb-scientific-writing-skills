"""Bind an abstract to one faithfully cropped original figure and its actual caption."""

from pathlib import Path
from io import BytesIO
from base64 import b64encode
from PIL import Image
from vectorpage import (
    start,
    finish,
    label,
    group,
    path,
    box,
    add,
    TEAL,
    INK,
    MUTE,
    GRID,
    PALE,
)


def crop(source, l):
    ref = l["region"]
    if "page" in ref:
        source.take("original-graphic", ref)
    f = source.path(ref["file"])
    if "page" in ref and "box" in ref:
        import pymupdf

        with pymupdf.open(f) as r:
            page = r[int(ref["page"]) - 1]
            px = page.get_pixmap(
                clip=pymupdf.Rect(ref["box"]),
                matrix=pymupdf.Matrix(2.3, 2.3),
                alpha=False,
            )
            return Image.frombytes("RGB", (px.width, px.height), px.samples)
    if "pixels" in ref:
        with Image.open(f) as i:
            a, b, c, d = ref["pixels"]
            if not 0 <= a < c <= i.width or not 0 <= b < d <= i.height:
                raise ValueError("Figure crop exceeds the actual source image")
            source.records.append(
                {
                    "target": "original-graphic",
                    "locator": ref,
                    "value": {"source_size": list(i.size)},
                }
            )
            return i.crop((a, b, c, d)).convert("RGB")
    raise ValueError("Use a physical PDF page crop or original image pixel rectangle")


def build(p, sources, out):
    spec = p["figure"]
    chosen = crop(sources, spec)
    caption = sources.refs("original-figure-caption", spec["caption_source"])
    region = spec["region"]
    refs = (
        spec["caption_source"]
        if isinstance(spec["caption_source"], list)
        else [spec["caption_source"]]
    )
    for locator, excerpt in zip(refs, caption):
        if (
            "page" not in region
            or "page" not in locator
            or sources.path(locator["file"]) != sources.path(region["file"])
            or int(locator["page"]) == int(region["page"])
        ):
            continue
        figure_id = spec.get("cross_page_figure_id")
        if (
            not figure_id
            or figure_id not in str(excerpt)
            or figure_id not in spec["visible_label"]
        ):
            raise ValueError(
                "Original cross-page caption does not identify the figure shown"
            )
    if not any(isinstance(x, str) and x.strip() for x in caption):
        raise ValueError("Locate the original figure's textual caption")
    H = 688
    root = start(p, H)
    appendix = p["claim_scope"]
    sources.refs("scope", appendix["source"])
    blocks = p["interpretations"]
    if not 1 <= len(blocks) <= 3:
        raise ValueError("Keep one to three interpretive steps")
    panel = group(root, "original-panel")
    w, h = 575, 324
    f = min(w / chosen.width, h / chosen.height)
    bw, bh = chosen.width * f, chosen.height * f
    x = 52 + (w - bw) / 2
    y = 140 + (h - bh) / 2
    box(panel, 49, 133, 580, 340, "#FFFFFF", GRID, 1.1, 5)
    stream = BytesIO()
    chosen.save(stream, format="PNG")
    image = add(
        panel,
        "image",
        x=x,
        y=y,
        width=bw,
        height=bh,
        preserveAspectRatio="xMidYMid meet",
    )
    image.set(
        "{http://www.w3.org/1999/xlink}href",
        "data:image/png;base64," + b64encode(stream.getvalue()).decode(),
    )
    label(root, 51, 505, spec["visible_label"], 16, 573, INK, 700, rows=2)
    if spec.get("credit"):
        label(root, 51, 555, spec["credit"], 14, 573, MUTE, rows=1)
    for j, b in enumerate(blocks):
        begin = 138 + j * 140
        group_id = f"reading-{j + 1}"
        sources.refs(group_id, b["source"])
        g = group(root, group_id)
        box(g, 662, begin, 289, 119, PALE[j], None, r=7)
        label(g, 677, begin + 26, b["heading"], 16, 255, TEAL, 700, rows=1)
        label(g, 677, begin + 57, b["text"], 17, 257, INK, rows=3)
    label(group(root, "scope"), 51, 604, appendix["text"], 17, 904, INK, rows=2)
    finish(root, p, H, out)
    return {
        "original_figure": spec["region"],
        "original_crop_pixels": list(chosen.size),
        "panel_render": [x, y, bw, bh],
        "figure_label": spec["visible_label"],
        "reported_readings": [b["text"] for b in blocks],
        "scope": appendix["text"],
    }
