"""Build an audience-specific route from native evidence pages with a transparent speaking clock."""

from fractions import Fraction
from hashlib import sha256
from lxml import etree
from pptx import Presentation
from originals import text


def signature(slide):
    return sha256(etree.tostring(slide.shapes._spTree, method="c14n")).hexdigest()


def pacing(pages, budget):
    minimum = sum(int(p["min_seconds"]) for p in pages)
    if (
        any(int(p["min_seconds"]) < 1 or int(p["focus"]) < 0 for p in pages)
        or minimum > budget
    ):
        raise ValueError("Required original pages cannot fit the speaking window")
    weights = [p["focus"] for p in pages]
    if not any(weights):
        weights = [1] * len(pages)
    remainder = budget - minimum
    splits = [Fraction(remainder * w, sum(weights)) for w in weights]
    allocated = [int(x) for x in splits]
    cutoff = remainder - sum(allocated)
    order = sorted(
        range(len(splits)), key=lambda i: (splits[i] - allocated[i], -i), reverse=True
    )
    for i in order[:cutoff]:
        allocated[i] += 1
    return [int(p["min_seconds"]) + z for p, z in zip(pages, allocated)]


def build(p, src, out):
    old = src.file(p["original_deck"])
    prs = Presentation(old)
    original = list(prs.slides)
    ids = list(prs.slides._sldIdLst)
    track = p["audiences"][p["use"]]
    required = track["sequence_roles"]
    if len(set(required)) != len(required) or not required:
        raise ValueError("Choose distinct required roles in speaking order")
    by_id = {v["id"]: v for v in p["cards"]}
    if len(by_id) != len(p["cards"]):
        raise ValueError("Duplicate original slide IDs")
    roles = []
    chosen = []
    for role in required:
        matching = [
            v
            for v in by_id.values()
            if v["role"] == role and p["use"] in v["audiences"]
        ]
        if not matching:
            raise ValueError("No valid evidence page for " + role)
        v = max(
            matching,
            key=lambda z: (z["audiences"][p["use"]]["priority"], -z["original_page"]),
        )
        chosen.append(v)
        roles.append(v["role"])
    ids_here = [v["id"] for v in chosen]
    seen = set()
    for v in chosen:
        if not set(v.get("requires", [])) <= seen:
            raise ValueError("A page appears before an essential original premise")
        seen.add(v["id"])
    numbers = [p["original_page"] for p in chosen]
    if len(numbers) != len(set(numbers)) or any(
        type(i) is not int or not 1 <= i <= len(original) for i in numbers
    ):
        raise ValueError("Use distinct real original pages")
    budget = int(track["seconds"])
    timings = pacing([v["audiences"][p["use"]] for v in chosen], budget)
    for v in ids:
        prs.slides._sldIdLst.remove(v)
    for i in numbers:
        prs.slides._sldIdLst.append(ids[i - 1])
    for i, el in enumerate(ids, 1):
        if i not in numbers:
            prs.part.drop_rel(el.rId)
    records = []
    elapsed = 0
    for idx, (v, i, seconds) in enumerate(zip(chosen, numbers, timings), 1):
        key = v["id"]
        s = original[i - 1]
        this = v["audiences"][p["use"]]
        source = src.at(
            key, {"file": p["original_deck"], "slide": i, "expected": v["origin_title"]}
        )
        src.refs(key, v["evidence"])
        note = s.notes_slide.notes_text_frame
        if not this["spoken"].strip() or note is None:
            raise ValueError("Selected source page has no usable speaker notes")
        original_notes = note.text
        pieces = [
            f"{track['audience']} · {elapsed // 60}:{elapsed % 60:02d}–{(elapsed + seconds) // 60}:{(elapsed + seconds) % 60:02d}",
            this["spoken"],
        ]
        for x in ("transition", "question", "answer"):
            val = this.get(x) or v.get(x)
            if val:
                pieces.append(val)
        if original_notes.strip():
            pieces += ["原讲者备注", original_notes]
        note.text = "\n".join(pieces)
        records.append(
            {
                "page": idx,
                "original_page": i,
                "claim": v["claim"],
                "actual_title": source,
                "role": v["role"],
                "start_seconds": elapsed,
                "end_seconds": elapsed + seconds,
                "shape_sha256": signature(s),
                "notes_include_original": bool(original_notes.strip()),
            }
        )
        elapsed += seconds
    prs.save(out)
    replay = Presentation(out)
    if (
        elapsed != budget
        or len(replay.slides) != len(records)
        or any(
            r["shape_sha256"] != signature(sl) for r, sl in zip(records, replay.slides)
        )
    ):
        raise ValueError("A retained slide changed or the speaking clock is invalid")
    return {
        "audience": track["audience"],
        "decision": track["goal"],
        "planned_seconds": elapsed,
        "pages": records,
        "omitted": [
            {"id": x, "role": v["role"]} for x, v in by_id.items() if x not in ids_here
        ],
    }
