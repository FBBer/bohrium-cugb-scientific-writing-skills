"""Draw control and treatment branches with exact sample and readout records."""

from collections import defaultdict
from materials import decimal, plain
from plate import (
    BLUE,
    GREEN,
    INK,
    OCHRE,
    PALE,
    RULE,
    SLATE,
    arrow,
    group,
    label,
    page,
    rect,
    save,
    trace,
)


def build(p, src, out):
    base = src.fact("original-protocol", p["protocol"])
    lanes = base["lanes"]
    labels = {x["id"]: x for x in lanes}
    if len(lanes) != len(labels) or not 2 <= len(lanes) <= 3:
        raise ValueError(
            "Choose two or three documented and individually named comparison routes"
        )
    roles = {k: v["role"] for k, v in labels.items()}
    if not {"control", "treatment"} <= set(roles.values()) or set(roles.values()) - {
        "control",
        "treatment",
    }:
        raise ValueError("The original design must specify a control and a treatment")
    actions = {row["treatment_signature"] for row in lanes}
    if len(actions) != len(lanes):
        raise ValueError("Original design does not distinguish its comparison routes")
    for row in lanes:
        label_parts = row["readout_label"].split(" / ", 1)
        if len(label_parts) == 2 and plain(label_parts[1]) != plain(
            base["measurement_unit"]
        ):
            raise ValueError("The display label changes the actual measurement unit")
    row_data = defaultdict(list)
    keys = {}
    for i, vals in src.selected_rows("sample-allocation", p["allocation"], p["fields"]):
        key = plain(vals["sample"])
        branch = plain(vals["lane"])
        if not key or key == "None" or key in keys or branch not in labels:
            raise ValueError("Inconsistent original allocation or repeated sample")
        if plain(vals["readout"]) != labels[branch]["channel"]:
            raise ValueError("Sample record points to a different measurement endpoint")
        if plain(vals["unit"]) != base["measurement_unit"]:
            raise ValueError("Keep actual measured units comparable across routes")
        if "repetitions" in vals:
            n = decimal(vals["repetitions"])
            if n < 1 or n != int(n):
                raise ValueError("Use an explicit integer repeated-read count")
        keys[key] = (branch, i)
        row_data[branch].append(
            {
                "id": key,
                "row": i,
                "readout": vals["readout"],
                "repetitions": vals.get("repetitions"),
            }
        )
    if labels.keys() != row_data.keys():
        raise ValueError("Every displayed route needs an actual source allocation")
    H = 377 + len(lanes) * 128
    r = page(p, H)
    section = group(r, "shared-conditions")
    rect(section, 47, 119, 905, 61, PALE[0], radius=5)
    label(section, 61, 142, base["shared_heading"], 858, 17, GREEN, True)
    label(section, 61, 164, base["shared_condition"], 860, 14, INK, max_lines=1)
    headings = p["column_headings"]
    if len(headings) != 3:
        raise ValueError("Show group, procedure and measured output headings")
    for (x, w), text_ in zip([(48, 235), (355, 333), (757, 195)], headings):
        label(r, x, 223, text_, w, 17, SLATE, True)
    results = []
    for j, lane in enumerate(lanes):
        ident = lane["id"]
        samples = row_data[ident]
        y = 244 + j * 128
        color = BLUE if lane["role"] == "control" else GREEN
        band = group(r, "route-" + ident)
        rect(
            band,
            47,
            y,
            258,
            94,
            PALE[1] if lane["role"] == "control" else PALE[0],
            radius=5,
        )
        rect(band, 355, y, 323, 94, "white", RULE, radius=5)
        rect(band, 738, y, 214, 94, "white", RULE, radius=5)
        arrow(band, [(306, y + 48), (353, y + 48)], color)
        arrow(band, [(679, y + 48), (736, y + 48)], color)
        label(band, 60, y + 26, lane["label"], 233, 17, color, True)
        label(
            band,
            61,
            y + 52,
            ", ".join(q["id"] for q in samples),
            230,
            14,
            INK,
            max_lines=2,
        )
        label(band, 369, y + 28, lane["action"], 295, 16, INK, True, max_lines=2)
        label(band, 369, y + 68, lane["check"], 291, 14, SLATE, max_lines=2)
        label(band, 751, y + 30, lane["channel"], 187, 16, color, True)
        label(band, 751, y + 57, lane["readout_label"], 181, 14, SLATE, max_lines=2)
        results.append(
            {
                "id": ident,
                "role": lane["role"],
                "treatment": lane["treatment_signature"],
                "readout": lane["channel"],
                "samples": samples,
            }
        )
    scope = src.fact("comparison-boundary", p["scope"])
    label(r, 49, H - 79, scope, 900, 15, INK, max_lines=2)
    save(r, out, p, H)
    return {
        "routes": results,
        "shared_protocol": base["shared_condition"],
        "printed_units": base["measurement_unit"],
        "scope": scope,
    }
