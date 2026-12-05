"""Map original image pixels to a registered field of view and attach editable callouts."""

from PIL import Image
from vector import *
from material import finite


def build(root, out, p, L):
    pic = p["image"]
    r = pic["source"]
    bbox = r["pixels"]
    x0, y0, x1, y1 = bbox
    L.take("original-image", r, "original pixel rectangle")
    with Image.open(source_path(root, r["file"])) as img:
        original_size = img.size
        crop = img.crop(bbox).convert("RGB")
    sc = p.get("calibration")
    scale = None
    if sc:
        record = L.take("scale", sc["source"], "calibration standards")
        if (
            not isinstance(record, dict)
            or not {"points", "distance", "unit"} <= record.keys()
        ):
            raise ValueError(
                "Select the original calibration record containing distances, endpoints and units"
            )
        pair = record
        a, b = pair["points"]
        dist = math.dist(a, b)
        value = finite(pair["distance"])
        unit = pair["unit"]
        if (
            not isinstance(unit, str)
            or not unit.strip()
            or any(
                len(pt) != 2
                or not (
                    0 <= finite(pt[0]) < original_size[0]
                    and 0 <= finite(pt[1]) < original_size[1]
                )
                for pt in (a, b)
            )
        ):
            raise ValueError("Standards must occupy original image pixels")
        if dist <= 0 or value <= 0:
            raise ValueError(
                "Calibration needs two distinct positions and a positive length"
            )
        scale = value / dist
    H = 620
    doc = art(p, H)
    g = group(doc, "original-image")
    left, top = 50, 120
    maxw, maxh = 607, 365
    fit = min(maxw / crop.width, maxh / crop.height)
    dw, dh = crop.width * fit, crop.height * fit
    xx = left + (maxw - dw) / 2
    yy = top + (maxh - dh) / 2
    embed(g, crop, xx, yy, dw, dh)

    def trans(v):
        x, y = map(finite, v)
        if not x0 <= x < x1 or not y0 <= y < y1:
            raise ValueError("Annotation outside the original crop")
        return xx + (x - x0) * fit, yy + (y - y0) * fit

    log = []
    labels = p["features"]
    if not labels or len(labels) > 5:
        raise ValueError("Use a separate panel for additional annotation groups")
    for i, item in enumerate(labels):
        ident = item["id"]
        row = L.take(ident, item["source"], "original geometry and feature identity")
        if not isinstance(row, dict):
            raise ValueError(
                "Supply the coordinates as an original JSON feature record or author the native overlay independently"
            )
        if "id" in row and row["id"] != item.get("source_id", ident):
            raise ValueError("Original feature identity disagrees")
        if "kind" in item and "kind" in row and item["kind"] != row["kind"]:
            raise ValueError("Original geometry disagrees")
        label = item.get("caption", row.get("label"))
        v = row["points"]
        pts = [trans(k) for k in v]
        kind = item.get("kind", row.get("kind", "point"))
        col = PALETTE[i % len(PALETTE)]
        g = group(doc, ident)
        if len(pts) < {"outline": 3, "axis": 2, "trace": 2, "point": 1}.get(kind, 1):
            raise ValueError("Insufficient original feature vertices")
        if kind == "outline":
            points(g, pts, col, 3, closed=True)
        elif kind == "axis":
            route(g, pts, col)
        elif kind == "trace":
            points(g, pts, col, 3)
        elif kind == "point":
            for x, y in pts:
                dot(g, x, y, 7, "#fff", col)
                dot(g, x, y, 3, col)
        else:
            raise ValueError("Unknown overlay geometry")
        lx = 691
        ly = 151 + i * 74
        ix = item.get("anchor", 0)
        if type(ix) is not int or not 0 <= ix < len(pts):
            raise ValueError("Anchor is outside this feature")
        anchor_ref = item.get("anchor_source")
        anchor = (
            L.take(ident, anchor_ref, "required leader pixel")
            if anchor_ref
            else row.get("anchor_pixel")
        )
        if anchor is not None and list(anchor) != list(v[ix]):
            raise ValueError("Leader does not meet its original anchor pixel")
        ax, ay = pts[ix]
        points(
            g,
            [
                (ax, ay),
                (max(xx + dw + 9, ax + 9), ay),
                (lx - 14, ly - 7),
                (lx - 2, ly - 7),
            ],
            col,
            1.35,
        )
        text(g, lx + 8, ly, label, 19, 247, INK, True, maxlines=2)
        if item.get("note"):
            text(g, lx + 8, ly + 30, item["note"], 15, 246, MUTE, maxlines=2)
        log.append(
            {
                "id": ident,
                "original_pixels": v,
                "on_canvas": pts,
                "source_label": row.get("label"),
                "drawn_label": label,
            }
        )
    if sc:
        g = group(doc, "scale")
        length = finite(sc["bar"])
        sw = length / scale * fit
        if not 0 < sw <= 509:
            raise ValueError("Scale bar does not fit this viewport")
        y = 526
        points(g, [(xx, y - 6), (xx, y), (xx + sw, y), (xx + sw, y - 6)], INK, 2.4)
        text(g, xx + sw + 12, y + 6, f"{length:g} {unit}", 17, 160)
    if p.get("orientation"):
        oo = p["orientation"]
        L.refs("orientation", oo["source"], "orientation")
        text(group(doc, "orientation"), 690, 525, oo["label"], 17, 270, MUTE)
    footer(doc, p, H)
    store_svg(doc, out)
    return {
        "pixel_crop": bbox,
        "points": log,
        "distance_per_source_pixel": scale,
        "unit": unit if sc else None,
    }
