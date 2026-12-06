"""Reconstruct a scientific cross-section on original coordinates and verify sample strata."""

from bisect import bisect_right
from materials import number
from plate import (
    INK,
    SLATE,
    GREEN,
    BLUE,
    RULE,
    PALE,
    arrow,
    dot,
    group,
    label,
    page,
    rect,
    save,
    scaled,
    trace,
)


def interp(points, where):
    index = min(len(points) - 2, bisect_right([x for x, _ in points], where) - 1)
    a, b = points[index : index + 2]
    return a[1] + (where - a[0]) * (b[1] - a[1]) / (b[0] - a[0])


def find_stratum(boundaries, distance, depth):
    within = [interp(points, distance) for points in boundaries]
    if any(abs(v - depth) < 1e-9 for v in within):
        raise ValueError(
            "A sample on a boundary needs an explicit ambiguous classification"
        )
    for i, (a, b) in enumerate(zip(within, within[1:])):
        if a < depth < b:
            return i
    raise ValueError("The sample is outside the source profile")


def ticks(first, last, manual):
    vals = list(map(number, manual))
    if vals != sorted(set(vals)) or min(vals) < first or max(vals) > last:
        raise ValueError(
            "Original coordinate markings need distinct ordered ticks inside the profile"
        )
    return vals


def build(plan, src, out):
    data = src.fact("coordinate-survey", plan["profile"])
    xv = tuple(map(number, data["distance_domain"]))
    yv = tuple(map(number, data["depth_domain"]))
    if not (len(xv) == len(yv) == 2 and xv[0] < xv[1] and yv[0] < yv[1]):
        raise ValueError("Provide ordered original profile axes")
    surfaces = []
    for entry in data["boundaries"]:
        points = [tuple(map(number, pt)) for pt in entry["vertices"]]
        distances = [q[0] for q in points]
        if (
            len(points) < 2
            or distances != sorted(set(distances))
            or (distances[0], distances[-1]) != xv
        ):
            raise ValueError(
                "Each boundary must span the observed profile at increasing coordinates"
            )
        if any(not yv[0] <= d <= yv[1] for _, d in points):
            raise ValueError("Original depth lies outside the source extent")
        surfaces.append(points)
    units = data["strata"]
    if len(surfaces) != len(units) + 1 or not 1 <= len(units) <= 4:
        raise ValueError("Provide two bounds for each physically distinct stratum")
    if len({r["id"] for r in units}) != len(units):
        raise ValueError("Stratum identifiers must be unique")
    for a, b in zip(surfaces, surfaces[1:]):
        for distance in sorted({p[0] for p in a + b}):
            if interp(a, distance) > interp(b, distance):
                raise ValueError(
                    "An original geological boundary crosses its neighboring boundary"
                )
    probes = data["samples"]
    if not 1 <= len(probes) <= 5 or len({z["id"] for z in probes}) != len(probes):
        raise ValueError("Show one to five distinct located samples")
    if len({z["station"] for z in probes}) != len(probes):
        raise ValueError(
            "Use one displayed probe per station or split the study selections"
        )
    assignments = []
    for idx, p in enumerate(probes, start=1):
        s, d = number(p["station"]), number(p["depth"])
        if not xv[0] <= s <= xv[1]:
            raise ValueError("A sampling point lies beyond the original distance range")
        i = find_stratum(surfaces, s, d)
        if units[i]["id"] != p["stratum"]:
            raise ValueError(
                f"Original sample {p['id']} is assigned to a different layer by its coordinates"
            )
        assignments.append(
            dict(
                id=p["id"],
                station=s,
                depth=d,
                stratum=p["stratum"],
                layer=units[i]["label"],
                index=idx,
            )
        )
    xt = ticks(*xv, data["distance_ticks"])
    yt = ticks(*yv, data["depth_ticks"])
    h = 675
    r = page(plan, h)
    xlim, ylim = (122, 710), (190, 486)
    x = lambda z: scaled(z, xv, xlim)
    depth = lambda q: scaled(q, yv, ylim)
    label(r, 122, 155, data["depth_label"], 450, 17, INK, True)
    for i, (entry, a, b) in enumerate(zip(units, surfaces, surfaces[1:])):
        q = group(r, "layer-" + entry["id"])
        poly = [(x(z), depth(d)) for z, d in a + b[::-1]]
        trace(q, poly, None, 0, fill=PALE[i], closed=True)
    for i, boundary in enumerate(surfaces, 1):
        trace(
            group(r, f"boundary-{i}"),
            [(x(s), depth(d)) for s, d in boundary],
            SLATE,
            1.55,
        )
    for d in yt:
        trace(r, [(115, depth(d)), (710, depth(d))], RULE, 0.8, "3 5")
        label(r, 106, depth(d) + 4, f"{d:g}", 55, 14, SLATE, align="end")
    for d in xt:
        xx = x(d)
        trace(r, [(xx, 487), (xx, 494)], SLATE, 1.25)
        label(r, xx, 516, f"{d:g}", 85, 15, SLATE, align="middle")
    trace(r, [(122, 190), (122, 486), (710, 486)], SLATE, 1.4)
    label(r, 416, 549, data["distance_label"], 450, 16, INK, align="middle")
    label(r, 759, 157, plan["sample_heading"], 195, 17, INK, True)
    for q in assignments:
        xx, yy = x(q["station"]), depth(q["depth"])
        outline = group(r, "probe-" + q["id"])
        trace(outline, [(xx, 186), (xx, yy)], BLUE, 1.4, "5 4")
        dot(outline, xx, yy, 8, BLUE)
        label(outline, xx, yy + 4, q["index"], 22, 11, "white", True, "middle")
        y = 185 + (q["index"] - 1) * 59
        dot(r, 769, y, 8, BLUE)
        label(r, 769, y + 4, q["index"], 20, 11, "white", True, "middle")
        label(r, 787, y + 4, q["id"], 151, 15, INK, True)
        label(
            r,
            759,
            y + 25,
            f"{q['depth']:g} {data['depth_unit']} · {q['layer']}",
            185,
            14,
            SLATE,
        )
    for i, unit in enumerate(units):
        x0 = 49 + i * 210
        rect(r, x0, 579, 27, 14, PALE[i], RULE, 2)
        label(r, x0 + 37, 592, unit["label"], 158, 15)
    exaggeration = None
    if data["depth_unit"] == data["distance_unit"]:
        exaggeration = (
            (ylim[1] - ylim[0])
            / (yv[1] - yv[0])
            / ((xlim[1] - xlim[0]) / (xv[1] - xv[0]))
        )
    foot = plan["axis_note"].format(
        exaggeration=f"{exaggeration:.2f}" if exaggeration else "–"
    )
    label(r, 49, 619, foot, 904, 14, SLATE)
    if plan.get("datum"):
        src.sources("depth-datum", plan["datum"])
    save(r, out, plan, h)
    return {
        "domain": {"distance": xv, "depth": yv},
        "boundaries": surfaces,
        "sample_assignment": assignments,
        "vertical_exaggeration": exaggeration,
    }
