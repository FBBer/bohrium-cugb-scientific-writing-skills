"""Build a graphical abstract around a cited physical paper figure or original image."""

import base64, io
import pymupdf
from PIL import Image
from drawing import *


def build(root, out, p, ev):
    z = frame(p["title"], p.get("subtitle", ""), 620)
    item = p["figure"]
    r = item["source"]
    bindrefs(ev, "primary-figure", r, "original evidence panel")
    file = original(root, r["file"])
    if file.suffix.lower() == ".pdf":
        if "page" not in r or "box" not in r:
            raise ValueError("Select the exact original physical figure crop")
        with pymupdf.open(file) as doc:
            pix = doc[r["page"] - 1].get_pixmap(
                clip=pymupdf.Rect(r["box"]), matrix=pymupdf.Matrix(2, 2), alpha=False
            )
            data = pix.tobytes("png")
    else:
        with Image.open(file) as im:
            selected = im.crop(r["image_box"]) if r.get("image_box") else im.copy()
            b = io.BytesIO()
            selected.save(b, format="PNG")
            data = b.getvalue()
    g = el(z, "g", id="primary-figure")
    im = el(
        g,
        "image",
        x=47,
        y=132,
        width=564,
        height=296,
        preserveAspectRatio="xMidYMid meet",
    )
    im.set(
        "{http://www.w3.org/1999/xlink}href",
        "data:image/png;base64," + base64.b64encode(data).decode(),
    )
    text(g, 50, 463, item["caption"], 17, MUTE, maxw=553)
    for i, k in enumerate(("question", "finding", "scope")):
        card = p[k]
        bindrefs(ev, k, card["source"], k)
        gg = el(z, "g", id=k)
        top = 144 + i * 113
        path(gg, [(651, top - 9), (678, top - 9)], TEAL, 3)
        text(gg, 652, top + 17, card["heading"], 18, TEAL, True, maxw=299)
        text(gg, 652, top + 48, card["text"], 19, INK, maxw=303)
    foot(z, p.get("caption", ""), 620)
    save(z, out)
    return {
        "crop": r,
        "source_panel_editability": "original pixels in a movable SVG image; all explanatory labels and groups are native text",
        "claims": {k: p[k]["text"] for k in ("question", "finding", "scope")},
    }
