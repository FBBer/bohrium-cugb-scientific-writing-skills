"""Summarize a result using two original figure regions and independently bound citations."""

from PIL import Image
from drawing import *
from originals import text


def crop(src, location, ident):
    src.at(ident, location)
    if "pixels" in location:
        with Image.open(src.file(location["file"])) as image:
            return image.crop(location["pixels"]).convert("RGB")
    if "page" in location and "box" in location:
        import pymupdf

        with pymupdf.open(src.file(location["file"])) as doc:
            pg = doc[int(location["page"]) - 1]
            pic = pg.get_pixmap(
                clip=pymupdf.Rect(location["box"]),
                matrix=pymupdf.Matrix(2.2, 2.2),
                alpha=False,
            )
            return Image.frombytes("RGB", (pic.width, pic.height), pic.samples)
    raise ValueError("Provide a precise image region or physical-page box")


def build(p, src, out):
    main = p["claim"]
    src.refs("main-claim", main["source"])
    src.refs("scope", p["limit"]["source"])
    panels = p["panels"]
    if len(panels) != 2:
        raise ValueError("This abstract compares exactly two cited panels")
    locations = [
        (
            src.file(q["region"]["file"]),
            q["region"].get("page"),
            q["region"].get("box", q["region"].get("pixels")),
        )
        for q in panels
    ]
    if locations[0] == locations[1]:
        raise ValueError("Distinct result panels need distinct physical locations")
    match = []
    for i, panel in enumerate(panels):
        region = panel["region"]
        captions = panel["figure_caption"]
        for locator in captions if isinstance(captions, list) else [captions]:
            if (
                locator["file"] == region["file"]
                and "page" in locator
                and locator["page"] != region.get("page")
            ):
                binding = (
                    src.at(f"panel-binding-{i + 1}", panel["panel_binding"])
                    if panel.get("panel_binding")
                    else {}
                )
                identity = {
                    "figure": panel["figure_label"],
                    "document": region["file"],
                    "panel_page": region["page"],
                    "caption_page": locator["page"],
                }
                if any(binding.get(k) != v for k, v in identity.items()):
                    raise ValueError(
                        "A cross-page caption needs its original panel binding"
                    )
        refs = src.refs(f"caption-{i + 1}", captions)
        if not any(
            isinstance(s, str) and text(panel["figure_label"]) in text(s) for s in refs
        ):
            raise ValueError("Exact source figure number is absent from the caption")
        match.append(
            src.at(f"axis-{i + 1}", panel["axes"]) if panel.get("axes") else None
        )
    if p.get("axis_comparison") == "equal" and (None in match or match[0] != match[1]):
        raise ValueError(
            "To call both scales identical, check equality against the actual original axes"
        )
    H = 645
    root = canvas(p, H)
    rect(root, 46, 113, 908, 61, PALE[0], None, rounding=6)
    word(root, 61, 148, main["text"], 876, 18, INK, 700, max_rows=2)
    logs = []
    for i, item in enumerate(panels):
        base = 48 + i * 461
        box = (base, 224, 445, 247)
        image = crop(src, item["region"], f"original-panel-{i + 1}")
        sf = min(box[2] / image.width, box[3] / image.height)
        X = base + (box[2] - image.width * sf) / 2
        Y = box[1] + (box[3] - image.height * sf) / 2
        pane = g(root, "panel-" + str(i + 1))
        word(pane, base, 208, item["heading"], 445, 18, INK, 700, max_rows=1)
        rect(pane, box[0], box[1], box[2], box[3], WHITE, GRID, 1, 5)
        picture(pane, image, X, Y, image.width * sf, image.height * sf)
        src.refs(f"observation-{i + 1}", item["finding_source"])
        word(pane, base + 1, 500, item["observation"], 436, 16, INK, 700, max_rows=2)
        word(pane, base + 1, 549, item["credit"], 436, 14, MUTE, max_rows=1)
        logs.append(
            {
                "label": item["figure_label"],
                "location": item["region"],
                "pixels": list(image.size),
                "display": [X, Y, image.width * sf, image.height * sf],
                "observation": item["observation"],
                "axes": match[i],
            }
        )
    word(root, 46, 583, p["limit"]["text"], 906, 16, MUTE, max_rows=2)
    save(root, out, p, H)
    return {
        "claim": main["text"],
        "panels": logs,
        "scope": p["limit"]["text"],
        "axes_comparison": p.get("axis_comparison"),
    }
