"""Reconstruct reported intervals and optional original samples on a shared numeric axis."""

from math import isclose
from statistics import mean
from sourceio import number, norm
from vectorpage import (
    start,
    finish,
    chart_axis,
    path,
    box,
    ellipse,
    label,
    group,
    TEAL,
    BLUE,
    GRID,
    INK,
    PAPER,
    MUTE,
    ORANGE,
)


def build(p, sources, out):
    data = p["intervals"]
    sources.refs("quantity-and-interval", p["definition"])
    fields = data["fields"]
    missing = {norm(x) for x in data.get("missing", [None, "", "NA", "NaN"])}
    series = {}
    for r, row in sources.table(data).items():
        if any(norm(row[k]) != norm(v) for k, v in data.get("where", {}).items()):
            continue
        key = norm(row[fields["key"]])
        if key in series or key in missing:
            raise ValueError("Report rows must have a unique group identifier")
        facts = {
            k: sources.cell("interval-" + str(r), data, r, field)
            for k, field in fields.items()
        }
        triple = [
            None if norm(facts[k]) in missing else number(facts[k])
            for k in ("low", "value", "high")
        ]
        if any(v is None for v in triple) and any(v is not None for v in triple):
            raise ValueError(
                "Partial reported interval. Supply both bounds and the estimate"
            )
        if (
            all(v is not None for v in triple)
            and not triple[0] <= triple[1] <= triple[2]
        ):
            raise ValueError(
                "Reported interval bounds are reversed or exclude the estimate"
            )
        n = facts.get("n")
        N = number(n) if n is not None and norm(n) not in missing else None
        if N is not None and (not N.is_integer() or N < 1):
            raise ValueError("Sample size must be a positive count")
        series[key] = {
            "key": key,
            "row": r,
            "low": triple[0],
            "value": triple[1],
            "high": triple[2],
            "n": int(N) if N is not None else None,
            "samples": [],
        }
    if not 1 <= len(series) <= 22:
        raise ValueError("Use one to 22 named interval rows per panel")
    spec = p.get("raw")
    if spec:
        roles = spec["fields"]
        visited = set()
        for rn, row in sources.table(spec).items():
            if any(norm(row[f]) != norm(v) for f, v in spec.get("where", {}).items()):
                continue
            key = norm(row[roles["key"]])
            if key not in series:
                continue
            vals = {
                k: sources.cell("sample-" + str(rn), spec, rn, field)
                for k, field in roles.items()
            }
            if norm(vals["value"]) in missing:
                continue
            uid = (key, norm(vals.get("id", rn)))
            if uid in visited:
                raise ValueError("Duplicate original observation in the same group")
            visited.add(uid)
            series[key]["samples"].append([rn, uid[1], number(vals["value"])])
        for r in series.values():
            raw = r["samples"]
            if r["n"] is not None and len(raw) != r["n"]:
                raise ValueError(
                    f"Original available samples disagree with n in {r['key']}"
                )
            if raw and spec.get("verify_range"):
                vals = [item[2] for item in raw]
                tolerance = number(spec.get("abs_tolerance", 1e-6))
                if any(
                    v is None or not isclose(v, bound, rel_tol=0, abs_tol=tolerance)
                    for v, bound in ((r["low"], min(vals)), (r["high"], max(vals)))
                ):
                    raise ValueError(
                        f"Reported range differs from the actual sample extrema in {r['key']}"
                    )
            if (
                raw
                and spec.get("verify_mean")
                and (
                    r["value"] is None
                    or not isclose(
                        mean(x[2] for x in raw),
                        r["value"],
                        rel_tol=0,
                        abs_tol=float(spec.get("abs_tolerance", 1e-6)),
                    )
                )
            ):
                raise ValueError(
                    f"Reported estimate differs from the original group mean in {r['key']}"
                )
    order = p.get("order", list(series))
    if sorted(order) != sorted(series):
        raise ValueError("Use each source group exactly once")
    vals = [r[k] for r in series.values() for k in ("low", "high") if r[k] is not None]
    vals.extend(v for r in series.values() for _, _, v in r["samples"])
    if not vals:
        raise ValueError("No numeric source results")
    if p.get("reference_value") is not None:
        ref = number(p["reference_value"])
        reference_facts = sources.refs("reference-value", p["reference_source"])
        fields = [x.get("value") if isinstance(x, dict) else x for x in reference_facts]
        comparable = []
        for value in fields:
            try:
                comparable.append(number(value))
            except (ValueError, TypeError):
                continue
        if comparable and not all(
            isclose(v, ref, rel_tol=0, abs_tol=1e-12) for v in comparable
        ):
            raise ValueError(
                "Plotted reference disagrees with the original numeric datum"
            )
        vals.append(ref)
    else:
        ref = None
    a, b, ticks = chart_axis(min(vals), max(vals), 5)
    plot_x = lambda v: 236 + number(v - a) / (b - a) * 638
    H = max(425, 316 + len(order) * 46)
    root = start(p, H)
    end = 166 + len(order) * 46
    for tick in ticks:
        x = plot_x(tick)
        path(root, [(x, 151), (x, end)], GRID, 1)
        label(root, x, end + 24, f"{tick:g}", 14, 95, MUTE, align="middle", rows=1)
    if ref is not None:
        x = plot_x(ref)
        path(group(root, "reference-line"), [(x, 151), (x, end)], ORANGE, 1.8, "6 4")
    label(root, 49, 139, p["row_label"], 16, 165, MUTE, 700, rows=1)
    if any(r["n"] is not None for r in series.values()):
        label(root, 925, 139, "n", 16, 45, MUTE, 700, "middle", 1)
    for j, key in enumerate(order):
        r = series[key]
        yy = 181 + j * 46
        g = group(root, "interval-" + str(r["row"]))
        label(g, 49, yy + 5, key, 15, 176, INK, 700, rows=1)
        if r["n"] is not None:
            label(g, 925, yy + 5, r["n"], 15, 65, MUTE, align="middle", rows=1)
        if r["value"] is None:
            label(
                g, 249, yy + 4, p.get("unavailable", "Missing"), 15, 135, MUTE, rows=1
            )
        else:
            l, m, h = (plot_x(r[k]) for k in ("low", "value", "high"))
            path(g, [(l, yy), (h, yy)], TEAL, 2.2)
            path(g, [(l, yy - 5), (l, yy + 5)], TEAL, 1.6)
            path(g, [(h, yy - 5), (h, yy + 5)], TEAL, 1.6)
            ellipse(g, m, yy, 5.3, 5.3, TEAL)
        buckets = {}
        for i, _, v in r["samples"]:
            xx = plot_x(v)
            band = round(xx / 8)
            rank = buckets.get(band, 0)
            seen = int(rank // 2 + 1) * (1 if rank % 2 else -1) if rank else 0
            buckets[band] = rank + 1
            ellipse(
                group(g, "sample-" + str(i)),
                xx,
                yy + 14 + max(-2, min(2, seen)) * 3,
                3.0,
                3.0,
                PAPER,
                BLUE,
                1.1,
            )
    label(root, 554, end + 51, p["axis_label"], 16, 550, INK, 700, "middle", 1)
    leg = group(root, "legend")
    path(leg, [(50, H - 80), (87, H - 80)], TEAL, 2.2)
    ellipse(leg, 68, H - 80, 4.9, 4.9, TEAL)
    label(leg, 98, H - 75, p["interval_label"], 15, 575, MUTE, rows=1)
    if spec:
        ellipse(leg, 679, H - 80, 3.6, 3.6, PAPER, BLUE, 1.1)
        label(
            leg,
            692,
            H - 75,
            p.get("raw_label", "Original observations"),
            15,
            236,
            MUTE,
            rows=1,
        )
    finish(root, p, H, out)
    return {
        "axis": [a, b],
        "interval_definition": p["interval_label"],
        "series": [series[k] for k in order],
        "reference": ref,
    }
