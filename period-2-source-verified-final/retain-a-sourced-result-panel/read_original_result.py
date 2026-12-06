"""Compose a study visual summary beside an unchanged original result panel."""

from source import exact, t
from graphic import (
    FG,
    SUB,
    TEAL,
    SKY,
    GRID,
    PALE,
    WHITE,
    block,
    deck,
    end,
    group,
    raster,
    stroke,
    txt,
    arrow,
)


def build(p, src, out):
    record = p["panel"]
    roi = record["original"]
    cite = record["caption"]
    if (roi["file"], roi["page"]) != (cite["file"], cite["page"]):
        raise ValueError(
            "The main visual and quoted figure caption must refer to the same physical original page"
        )
    cap = src.get("original-figure-label", cite)
    if record["label"] not in t(cap):
        raise ValueError("Original caption does not identify the named result panel")
    native = src.get("legends-and-units", roi)
    if record["label"] not in t(native):
        raise ValueError(
            "Keep the referenced physical figure caption in the displayed source region"
        )
    for required in record.get("keep", []):
        if t(required) not in t(native):
            raise ValueError(
                f"The selected source panel omits the required original element {required}"
            )
    source_image = src.crop("complete-original-panel", roi)
    parts = [src.get("study-step", q) for q in p["methods"]]
    if not 2 <= len(parts) <= 3 or len({x["label"] for x in parts}) != len(parts):
        raise ValueError(
            "Show two or three distinct and explicitly sourced research steps"
        )
    pair = [src.get("comparison-source", q) for q in p["comparison"]]
    if len(pair) != 2 or len({q["label"] for q in pair}) != 2:
        raise ValueError("Identify two original results for the reported comparison")
    facts = []
    for j, q in enumerate(pair, 1):
        if q["figure"] != record["label"] or q["page"] != roi["page"]:
            raise ValueError(
                "A displayed result identifies a different original figure"
            )
        value = exact(src.get(f"reading-{j}", q["value"]))
        unit = src.get(f"unit-{j}", q["unit"])
        compare_source = src.get(f"condition-{j}", q["condition"])
        facts.append(
            {
                "label": q["label"],
                "value": str(value),
                "unit": unit,
                "condition": compare_source,
            }
        )
    if (
        len({q["unit"] for q in facts}) != 1
        or len({q["condition"] for q in facts}) != 1
    ):
        raise ValueError(
            "The figure's values use distinct units or incompatible comparison scopes"
        )
    change = exact(facts[1]["value"]) - exact(facts[0]["value"])
    summary = src.get("source-scientific-summary", p["conclusion"]).format(
        a=facts[0]["value"],
        b=facts[1]["value"],
        delta=f"{change:+f}",
        unit=facts[0]["unit"],
    )
    scope = src.get("scientific-scope", p["scope"])
    H = 754
    root = deck(p, H)
    label = group(root, "studied-method")
    txt(label, 49, 124, p["method_heading"], 901, 18, FG, True)
    W = (906 - (len(parts) - 1) * 34) / len(parts)
    for i, q in enumerate(parts):
        x = 48 + i * (W + 34)
        block(label, x, 140, W, 67, PALE[i], rx=6)
        txt(label, x + 12, 163, q["label"], W - 24, 16, TEAL, True)
        txt(label, x + 12, 185, q["text"], W - 24, 14, FG, rows=2)
        if i < len(parts) - 1:
            arrow(label, [(x + W + 4, 175), (x + W + 28, 175)], SUB)
    txt(root, 48, 244, record["heading"], 613, 17, FG, True)
    block(root, 48, 259, 616, 346, WHITE, GRID, 7)
    audit = raster(
        group(root, "preserved-original-figure"), source_image, (57, 267, 597, 330)
    )
    ctx = group(root, "measured-outcome")
    block(ctx, 685, 259, 268, 346, PALE[0], rx=7)
    txt(ctx, 700, 286, p["readout_heading"], 237, 17, FG, True)
    txt(ctx, 700, 318, summary, 240, 17, TEAL, True, rows=3)
    stroke(ctx, [(698, 375), (936, 375)], GRID, 1)
    for j, q in enumerate(facts):
        y = 409 + 91 * j
        txt(ctx, 702, y, q["label"], 235, 17, (SKY, TEAL)[j], True)
        txt(ctx, 700, y + 33, q["value"] + " " + q["unit"], 238, 24, FG, True)
    txt(root, 49, 648, scope, 896, 15, SUB, rows=2)
    end(root, out, p, H)
    return {
        "original_panel": roi,
        "original_pixels": audit,
        "scientific_summary": summary,
        "measurements": facts,
        "second_minus_first": str(change),
        "steps": parts,
        "scope": scope,
    }
