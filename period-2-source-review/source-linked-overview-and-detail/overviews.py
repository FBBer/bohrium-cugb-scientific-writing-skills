"""Link a source overview and calibrated crop without altering original pixels."""

from PIL import Image
from math import dist
from originals import numeric
from drawing import *


def frame(area, region):
    x, y, w, h = area
    a, b, c, d = region
    factor = min(w / (c - a), h / (d - b))
    lw, lh = (c - a) * factor, (d - b) * factor
    box = (x + (w - lw) / 2, y + (h - lh) / 2, lw, lh)
    convert = lambda q: (box[0] + (q[0] - a) * factor, box[1] + (q[1] - b) * factor)
    return box, convert, factor


def build(plan, src, out):
    d = plan["image"]
    cut = src.at("crop", d)["crop"]
    with Image.open(src.file(d["file"])) as im:
        if im.mode not in {"1", "L", "LA", "P", "RGB", "RGBA", "I;16"}:
            raise ValueError(
                "Use a native PNG-compatible source mode to preserve inspected pixels"
            )
        image = im.copy()
    whole = [0, 0, image.width, image.height]
    A, map_a, ratio_a = frame((48, 152, 430, 302), whole)
    B, map_b, ratio_b = frame((515, 152, 437, 302), cut)
    root = canvas(plan, 629)
    word(root, 48, 130, plan["overview_label"], 429, 18, INK, 700, max_rows=1)
    word(root, 515, 130, plan["crop_label"], 429, 18, INK, 700, max_rows=1)
    picture(g(root, "original-overview"), image, *A)
    picture(g(root, "original-crop"), image.crop(cut), *B)
    x, y = map_a(cut[:2])
    xx, yy = map_a(cut[2:])
    rect(g(root, "overview-region"), x, y, xx - x, yy - y, "none", EARTH, 2.25, 2)
    scale_source = src.at("scale", plan["scale"]["source"])
    a, b = scale_source["a"], scale_source["b"]
    amount = numeric(scale_source["length"])
    unit = scale_source["unit"]
    if (
        not isinstance(unit, str)
        or not unit
        or amount <= 0
        or a == b
        or any(
            not (0 <= q[0] < image.width and 0 <= q[1] < image.height) for q in (a, b)
        )
    ):
        raise ValueError(
            "Use a real positive scale and two distinct original positions"
        )
    pitch = amount / dist(a, b)
    length = numeric(plan["scale"]["display"])
    extent = length / pitch * ratio_b
    if not 1 <= extent <= 336:
        raise ValueError("Choose a scale bar that fits the detail crop")
    markers = plan["markers"]
    if not 1 <= len(markers) <= 5:
        raise ValueError("Split dense imagery into focus panels")
    pos = []
    for i, f in enumerate(markers):
        ident = f["id"]
        spot = src.at(ident, f["source"])
        vals = spot["point"]
        label = spot["label"]
        if "id" in spot and spot["id"] != ident:
            raise ValueError("Original position belongs to another feature")
        px, py = map(numeric, vals)
        if not (cut[0] <= px < cut[2] and cut[1] <= py < cut[3]):
            raise ValueError("A marked point is outside the original half-open crop")
        color = (JADE, EARTH, BLUE, PURPLE, "#665B31")[i]
        aa = map_a(vals)
        bb = map_b(vals)
        for place, (cx, cy) in (("overview", aa), ("detail", bb)):
            marker = g(root, ident + "-" + place)
            circle(marker, cx, cy, 11 if place == "detail" else 7, WHITE, color, 2)
            word(
                marker,
                cx,
                cy + (4 if place == "detail" else 3.5),
                i + 1,
                20,
                13 if place == "detail" else 11,
                color,
                700,
                "middle",
                1,
            )
        pos.append(
            {
                "id": ident,
                "source_pixel": vals,
                "overview": list(aa),
                "detail": list(bb),
                "label": label,
            }
        )
        word(
            root,
            50 + i * (902 / len(markers)),
            557,
            f"{i + 1}  {label}",
            870 / len(markers),
            17,
            INK,
            700,
            max_rows=2,
        )
    x = 517
    y = 487
    bar = g(root, "physical-scale")
    poly(bar, [(x, y - 5), (x, y), (x + extent, y), (x + extent, y - 5)], INK, 2.8)
    word(bar, x + extent + 12, y + 5, f"{length:g} {unit}", 125, 16, INK, max_rows=1)
    save(root, out, plan, 629)
    return {
        "crop_box": cut,
        "original_size": [image.width, image.height],
        "calibration": {
            "physical_length_per_source_pixel": pitch,
            "label_unit": unit,
            "detail_bar_svg_units": extent,
        },
        "points": pos,
    }
