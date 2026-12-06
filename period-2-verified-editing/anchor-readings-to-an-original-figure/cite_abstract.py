"""Make a graphical abstract that lets readers find each headline measurement on the original figure."""

from decimal import Decimal
from hashlib import sha256
import re
from PIL import Image
from materials import box, decimal, number, plain
from plate import (
    BLUE,
    GREEN,
    INK,
    PALE,
    RULE,
    SLATE,
    dot,
    embed,
    group,
    label,
    page,
    rect,
    save,
    trace,
)


def source_picture(src, loc):
    import pymupdf

    src.fact("exact-original-figure", loc)
    with pymupdf.open(src.path(loc["file"])) as document:
        pg = document[int(loc["page"]) - 1]
        ratio = 2.5
        pix = pg.get_pixmap(
            matrix=pymupdf.Matrix(ratio, ratio),
            clip=pymupdf.Rect(box(loc["box"])),
            alpha=False,
        )
        image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        return image, (pix.x, pix.y), ratio


def claim_evidence(loc, actual, src):
    row = src.fact("reported-measurement-" + loc["name"], loc["record"])
    v = decimal(row)
    if v != decimal(loc["value"]) or not actual["point_domain"]:
        raise ValueError(
            "A proposed annotated value is not the actual original row value"
        )
    x, y = map(number, loc["position"])
    x0, y0, x1, y1 = box(actual["point_domain"])
    if not (x0 < x < x1 and y0 < y < y1):
        raise ValueError("A callout does not mark the plotted original panel")
    a, b = map(number, actual["y_domain"])
    if a >= b:
        raise ValueError("Verify the original linear y-axis calibration")
    actual_y = y1 - (y1 - y0) * (number(v) - a) / (b - a)
    if abs(y - actual_y) > number(actual.get("click_tolerance_pt", 2.5)):
        raise ValueError(
            "The recorded measurement and its physical marker do not agree"
        )
    if "x_by_name" in actual:
        expected = number(actual["x_by_name"][loc["name"]])
        if abs(x - expected) > number(actual.get("click_tolerance_pt", 2.5)):
            raise ValueError(
                "A marker does not match its original categorical position"
            )
    elif "x_calibration" in actual:
        config = actual["x_calibration"]
        lo, hi = map(number, config["domain"])
        left, right = map(number, config["page_bounds"])
        u = number(src.fact("reported-coordinate-" + loc["name"], loc["x_record"]))
        if not lo <= u <= hi or not left < right or lo == hi:
            raise ValueError(
                "The source coordinate is outside the original horizontal calibration"
            )
        if abs(x - (left + (right - left) * (u - lo) / (hi - lo))) > number(
            actual.get("click_tolerance_pt", 2.5)
        ):
            raise ValueError(
                "A marker points to another original horizontal coordinate"
            )
    else:
        raise ValueError(
            "Record original horizontal positions or a quantitative x-axis calibration"
        )
    return v, (x, y)


def build(p, src, out):
    section = p["panel"]
    region = section["original"]
    cite = section["caption"]
    region_bounds = box(region["box"])
    if cite["file"] != region["file"] or cite.get("page") != region.get("page"):
        raise ValueError(
            "Bind the crop and the quoted label to their actual original PDF page"
        )
    original_caption = src.fact("source-caption", cite)
    fig_label = section["label"]
    if plain(fig_label) not in plain(original_caption):
        raise ValueError("The original caption does not identify the requested figure")
    panel_map = src.fact("original-panel-axis-map", section["calibration"])
    if (
        panel_map["figure"] != fig_label
        or panel_map["file"] != region["file"]
        or panel_map["page"] != region["page"]
    ):
        raise ValueError("Axis mapping belongs to a different original figure")
    graph = box(panel_map["point_domain"])
    if (
        graph[0] < region_bounds[0]
        or graph[1] < region_bounds[1]
        or graph[2] > region_bounds[2]
        or graph[3] > region_bounds[3]
    ):
        raise ValueError("Keep the complete quantitative plot inside the original crop")
    src.sources("study-method", p["method_source"])
    scope = src.fact("study-scope", p["scope"])
    if len(p["points"]) != 2:
        raise ValueError("Use two evidence anchors for one defensible comparison")
    measure = []
    for marker in p["points"]:
        loc = src.fact("panel-mark", marker)
        if (
            loc["figure"] != fig_label
            or loc["page"] != region["page"]
            or loc["unit"] != panel_map["unit"]
        ):
            raise ValueError(
                "Each point must reference the same confirmed panel and measurement unit"
            )
        value, xy = claim_evidence(loc, panel_map, src)
        measure.append((loc, value, xy))
    if len({x[0]["name"] for x in measure}) != 2 or measure[0][2] == measure[1][2]:
        raise ValueError(
            "Choose distinct compared readings and physical panel positions"
        )
    im, pix_origin, density = source_picture(src, region)
    # The annotation transform uses the actual pixmap pixel origin, including clip rounding.
    width, height = im.size
    x0, y0, w, h = 49, 209, 590, 342
    k = min(w / width, h / height)
    pict = (x0 + (w - width * k) / 2, y0 + (h - height * k) / 2, width * k, height * k)
    H = 703
    r = page(p, H)
    delta = measure[1][1] - measure[0][1]
    headline = src.fact("source-claim-template", p["claim"]).format(
        first=str(measure[0][1]),
        second=str(measure[1][1]),
        change=f"{delta:+f}",
        unit=panel_map["unit"],
    )
    rect(r, 47, 114, 906, 59, PALE[0], radius=6)
    label(r, 62, 150, headline, 878, 19, GREEN, True, max_lines=2)
    label(r, 48, 198, section["panel_heading"], 580, 17, INK, True)
    label(r, 663, 198, p["readings_heading"], 290, 17, INK, True)
    rect(r, x0, y0, w, h, "white", RULE, 5)
    embed(group(r, "unmodified-original-figure"), im, pict)
    result = []
    for i, (loc, value, (sx, sy)) in enumerate(measure, start=1):
        xx = pict[0] + (sx * density - pix_origin[0]) * k
        yy = pict[1] + (sy * density - pix_origin[1]) * k
        tint = panel_map.get("series_colors", {}).get(loc["name"], (BLUE, GREEN)[i - 1])
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", tint):
            raise ValueError("Use the original six-digit RGB series palette")
        g = group(r, "measurement-" + str(i))
        dx, dy = map(number, loc.get("badge_offset", [18, -20]))
        a, b = xx + dx, yy + dy
        if not (x0 + 12 < a < x0 + w - 12 and y0 + 12 < b < y0 + h - 12):
            raise ValueError("A marker label falls outside the original-panel window")
        dot(g, xx, yy, 5.5, "none", tint, 1.6)
        trace(g, [(xx, yy), (a, b)], tint, 1.1)
        dot(g, a, b, 9, "white", tint, 1.65)
        label(g, a, b + 4, i, 19, 11, tint, True, "middle")
        y = 225 + (i - 1) * 130
        rect(g, 664, y, 289, 108, "#EEF4EF", radius=5)
        dot(g, 686, y + 27, 9, tint, None)
        label(g, 686, y + 31, i, 19, 11, "white", True, "middle")
        label(g, 705, y + 31, loc["name"], 229, 16, INK, True)
        label(g, 678, y + 69, f"{value} {loc['unit']}", 247, 23, tint, True)
        label(g, 679, y + 92, loc["context"], 248, 14, SLATE)
        result.append(
            {
                "name": loc["name"],
                "page_xy": [sx, sy],
                "plot_xy": [xx, yy],
                "actual_row_value": str(value),
                "unit": loc["unit"],
                "source": loc["record"],
            }
        )
    label(r, 48, 582, p["method"], 900, 15, INK, max_lines=2)
    label(r, 48, 620, scope, 900, 15, SLATE, max_lines=2)
    save(r, out, p, H)
    return {
        "claim": headline,
        "original_figure": region,
        "figure_label": fig_label,
        "original_raster_sha256": sha256(im.tobytes()).hexdigest(),
        "readings": result,
        "change_second_minus_first": str(delta),
        "scope": scope,
    }
