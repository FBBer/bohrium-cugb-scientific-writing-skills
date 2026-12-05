"""Build an editable cross-section or spatial relationship diagram in original coordinates."""

from drawing import *


def build(root, out, plan, ev):
    bounds = plan["extent"]
    xmin, xmax, ymin, ymax = map(float, bounds)
    if xmax <= xmin or ymax <= ymin:
        raise ValueError("Specify the source coordinate extent")
    units = plan.get("units", "")
    W = 665
    H = 305
    left = 75
    bottom = 437

    def point(pt):
        x, y = map(float, pt)
        if not xmin <= x <= xmax or not ymin <= y <= ymax:
            raise ValueError("A feature lies outside the declared source extent")
        return left + (x - xmin) * W / (xmax - xmin), bottom - (y - ymin) * H / (
            ymax - ymin
        )

    svg = frame(plan["title"], plan.get("subtitle", ""))
    g = el(svg, "g", id="section-objects")
    log = []
    for i, f in enumerate(plan["features"]):
        ident = f["id"]
        facts = bindrefs(ev, ident, f["source"], "feature extent or relationship")
        group = el(g, "g", id=ident)
        for orig in facts:
            coords = orig.get("coordinates") if isinstance(orig, dict) else orig
            if (
                isinstance(coords, list)
                and coords
                and all(
                    isinstance(v, list)
                    and len(v) == 2
                    and all(isinstance(n, (int, float)) for n in v)
                    for v in coords
                )
            ):
                if coords != f["points"]:
                    raise ValueError(
                        "Feature vertices disagree with original survey: " + ident
                    )
        pts = [point(p) for p in f["points"]]
        col = f.get("color", [LIGHT, "#d3e3e4", "#ebd9c7"][i % 3])
        if f["type"] == "area":
            if len(pts) < 3:
                raise ValueError("Closed sections need three or more vertices")
            el(
                group,
                "polygon",
                points=" ".join(f"{x},{y}" for x, y in pts),
                fill=col,
                stroke=f.get("edge", "#748c88"),
                stroke_width=1.4,
            )
        elif f["type"] == "path":
            path(group, pts, col, 3, f.get("dash"))
        elif f["type"] == "flow":
            arrow(group, pts, col, "arrow", f.get("dash"))
        elif f["type"] == "point":
            for x, y in pts:
                circ(group, x, y, 6, col, INK, 1)
        else:
            raise ValueError("Use a source area, path, point series or directed flow")
        log.append(
            {
                "id": ident,
                "kind": f["type"],
                "source_coordinates": f["points"],
                "counts": len(pts),
            }
        )
    for i, c in enumerate(plan.get("callouts", [])):
        if c["target"] not in {r["id"] for r in log}:
            raise ValueError("Label target is absent")
        bindrefs(ev, "callout-" + str(i), c["source"], "annotation")
        g = el(svg, "g", id="callout-" + str(i))
        x, y = point(c["at"])
        ty = 151 + 72 * i
        if ty > 450:
            raise ValueError("Use another panel for more than five callouts")
        path(g, [(x, y), (753 + i * 3, y), (772, ty - 5), (790, ty - 5)], MUTE, 1.2)
        circ(g, x, y, 3.3, INK)
        text(g, 800, ty, c["label"], 19, INK, True, maxw=177)
    if plan.get("axes", True):
        a = el(svg, "g", id="coordinates")
        path(a, [(left, 121), (left, bottom + 2), (left + W, bottom + 2)], MUTE, 1.5)
        for v in plan.get("x_ticks", [xmin, xmax]):
            x, y = point([v, ymin])
            path(a, [(x, y), (x, y + 7)], MUTE, 1)
            text(a, x, y + 26, str(v), 17, MUTE, anchor="middle")
        for v in plan.get("y_ticks", [ymin, ymax]):
            x, y = point([xmin, v])
            text(a, x - 9, y + 5, str(v), 17, MUTE, anchor="end")
        text(
            a,
            left + W / 2,
            bottom + 55,
            plan.get("x_title", units),
            19,
            INK,
            anchor="middle",
        )
    if plan.get("scale"):
        b = plan["scale"]
        facts = bindrefs(ev, "scale", b["source"], "horizontal coordinate calibration")
        if any(
            isinstance(v, (int, float)) and float(v) != float(b["length"])
            for v in facts
        ):
            raise ValueError("Scale length disagrees with original calibration")
        sg = el(svg, "g", id="scale")
        length = float(b["length"])
        pw = length * W / (xmax - xmin)
        if not 0 < pw <= W:
            raise ValueError("Scale bar is outside the panel")
        x = 790
        y = 487
        path(sg, [(x, y - 5), (x, y), (x + pw, y), (x + pw, y - 5)], INK, 2)
        if x + pw > 980:
            raise ValueError("Choose a shorter scale bar")
        text(sg, x, y + 23, f"{b['length']} {units}", 17)
    foot(svg, plan.get("caption", ""), 570)
    save(svg, out)
    return {"extent": bounds, "horizontal_units": units, "features": log}
