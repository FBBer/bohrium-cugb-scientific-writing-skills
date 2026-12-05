"""Link a graphical abstract to measured point patterns or a precisely cited paper figure."""

from statistics import mean, median
from PIL import Image
from vector import *
from material import finite


def estimate(pairs):
    x = [p[0] for p in pairs]
    y = [p[1] for p in pairs]
    mx, my = mean(x), mean(y)
    sx = sum((u - mx) ** 2 for u in x)
    sy = sum((v - my) ** 2 for v in y)
    cv = sum((u - mx) * (v - my) for u, v in zip(x, y))
    return {
        "n": len(x),
        "mean_x": mx,
        "mean_y": my,
        "median_y": median(y),
        "slope": cv / sx if sx else None,
        "intercept": my - cv / sx * mx if sx else None,
        "correlation": cv / math.sqrt(sx * sy) if sx and sy else None,
    }


def build(root, out, p, L):
    s = art(p, 695)
    left = 48
    stat = {}
    rowrefs = {}
    limits = None
    if p.get("paper_figure"):
        import pymupdf

        f = p["paper_figure"]
        ref = f["source"]
        L.take("original-panel", ref, "published figure extent")
        L.refs("figure-caption", f["caption_source"], "original figure legend")
        if "page" in ref and "box" in ref:
            with pymupdf.open(source_path(root, ref["file"])) as d:
                pix = d[ref["page"] - 1].get_pixmap(
                    clip=pymupdf.Rect(ref["box"]),
                    matrix=pymupdf.Matrix(2, 2),
                    alpha=False,
                )
                im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        elif "pixels" in ref:
            with Image.open(source_path(root, ref["file"])) as img:
                im = img.crop(ref["pixels"]).convert("RGB")
        else:
            raise ValueError("Identify the original figure crop")
        embed(group(s, "original-panel"), im, left, 138, 570, 329)
        text(
            group(s, "figure-caption"),
            left,
            509,
            f["caption"],
            16,
            570,
            MUTE,
            maxlines=3,
        )
    else:
        d = p["data"]
        series = p["panels"]
        if not 1 <= len(series) <= 4 or len(set(a["label"] for a in series)) != len(
            series
        ):
            raise ValueError("Use one to four uniquely named panels")
        sets = {}
        excluded = {}
        for j, f in enumerate(series):
            pts = []
            bad = []
            for rn, row in L.table(d):
                if any(str(row[k]) != str(v) for k, v in f.get("where", {}).items()):
                    continue
                k = f"panel-{j + 1}-row-{rn}"
                a = L.cell(k, d, rn, f["x"])
                b = L.cell(k, d, rn, f["y"])
                if (
                    a is None
                    or b is None
                    or str(a).strip() in ("", "NA", "NaN")
                    or str(b).strip() in ("", "NA", "NaN")
                ):
                    bad.append(rn)
                    continue
                pts.append((finite(a), finite(b), rn))
            if not pts:
                raise ValueError("Empty data panel: " + f["label"])
            k = f["label"]
            sets[k] = pts
            stat[k] = estimate(pts)
            rowrefs[k] = [r for x, y, r in pts]
            excluded[k] = bad

        def span(vals):
            a, b = min(vals), max(vals)
            pad = max(abs(a) * 0.08, 1) if a == b else (b - a) * 0.07
            return a - pad, b + pad

        xa, xb = span([x for v in sets.values() for x, y, r in v])
        ya, yb = span([y for v in sets.values() for x, y, r in v])
        limits = [xa, xb, ya, yb]
        cols = 2 if len(sets) > 1 else 1
        rows = math.ceil(len(sets) / cols)
        w = 279 if cols == 2 else 568
        hh = 145 if rows == 2 else 276
        for j, (label, pts) in enumerate(sets.items()):
            xx = left + (j % cols) * 297
            yy = 155 + (j // cols) * 190
            g = group(s, "panel-" + str(j + 1))
            text(
                g,
                xx,
                yy - 10,
                label + "   n = " + str(len(pts)),
                16,
                w,
                INK,
                True,
                maxlines=1,
            )
            x0 = xx + 37
            y0 = yy + hh
            X = lambda x: x0 + (x - xa) / (xb - xa) * (w - 50)
            Y = lambda y: y0 - (y - ya) / (yb - ya) * (hh - 11)
            rect(g, x0, yy + 6, w - 49, hh - 5, "#f5f7f3")
            points(g, [(x0, yy + 6), (x0, y0), (xx + w - 11, y0)], MUTE, 1.1)
            for value in p.get("x_ticks", []):
                if not xa <= value <= xb:
                    raise ValueError("Tick outside original x range")
                loc = X(value)
                text(
                    g,
                    loc,
                    y0 + 17,
                    f"{value:g}",
                    12,
                    46,
                    MUTE,
                    anchor="middle",
                    maxlines=1,
                )
            for value in p.get("y_ticks", []):
                if not ya <= value <= yb:
                    raise ValueError("Tick outside original y range")
                loc = Y(value)
                points(g, [(x0, loc), (xx + w - 11, loc)], GRID, 0.8)
                text(
                    g,
                    x0 - 5,
                    loc + 4,
                    f"{value:g}",
                    12,
                    38,
                    MUTE,
                    anchor="end",
                    maxlines=1,
                )
            vals = stat[label]
            if p.get("show_fit") and vals["slope"] is not None:
                a, b = min(q[0] for q in pts), max(q[0] for q in pts)
                m, c = vals["slope"], vals["intercept"]
                if m:
                    lo, hi = sorted(((ya - c) / m, (yb - c) / m))
                    a, b = max(a, lo), min(b, hi)
                if a <= b:
                    points(
                        g,
                        [(X(a), Y(a * m + c)), (X(b), Y(b * m + c))],
                        MUTE,
                        1.4,
                        dash="5 4",
                    )
            for x, y, r in pts:
                dot(
                    group(g, f"panel-{j + 1}-row-{r}"),
                    X(x),
                    Y(y),
                    4.5,
                    PALETTE[j],
                    PAPER,
                )
        text(s, left, 548, p["axes"], 16, 565, MUTE, maxlines=2)
    for j, item in enumerate(p["story"]):
        if j >= 3:
            raise ValueError("Use at most three short interpretation blocks")
        id = "claim-" + str(j + 1)
        L.refs(id, item["source"], "original statement or interpretation basis")
        g = group(s, id)
        yy = 150 + j * 137
        points(g, [(659, yy - 15), (697, yy - 15)], JADE, 3)
        text(g, 659, yy + 9, item["heading"], 17, 297, JADE, True, maxlines=1)
        body = item["body"]
        if item.get("metric"):
            m = item["metric"]
            v = stat[m["panel"]][m["field"]]
            if v is None:
                raise ValueError("Statistic is undefined for the original panel")
            body = body.replace("{value}", f"{v:.{int(m.get('digits', 2))}f}")
        text(g, 659, yy + 46, body, 20, 287, INK, maxlines=3)
    if p.get("limit"):
        q = p["limit"]
        L.refs("boundary", q["source"], "claim boundary")
        text(group(s, "boundary"), 48, 611, q["text"], 17, 889, MUTE, maxlines=2)
    footer(s, p, 695)
    store_svg(s, out)
    return {
        "statistics": stat,
        "original_rows": rowrefs,
        "incomplete_rows": excluded if not p.get("paper_figure") else {},
        "common_axis_extent": limits,
        "original_panel": p.get("paper_figure", {}).get("source"),
    }
