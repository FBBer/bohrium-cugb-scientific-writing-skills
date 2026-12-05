"""Find a timed subset of an existing editable presentation and preserve its content."""

from itertools import combinations
from lxml import etree
from pptx import Presentation
import hashlib
from sourceio import norm


def choose(candidates, track):
    ids = list(candidates)
    needed = set(track.get("required_pages", []))
    roles = set(track.get("required_roles", []))
    if not needed <= set(ids) or not roles <= {x["role"] for x in candidates.values()}:
        raise ValueError("Required original claims are absent")
    lo = track.get("min_pages", 1)
    hi = track.get("max_pages", len(ids))
    if not 1 <= lo <= hi or hi > len(ids) or len(ids) > 16:
        raise ValueError(
            "Select a coherent pool of up to sixteen candidate evidence pages"
        )
    audience = track["audience"]
    seconds = {
        k: int(
            item.get("audience", {}).get(audience, {}).get("seconds", item["seconds"])
        )
        for k, item in candidates.items()
    }
    if any(x <= 0 for x in seconds.values()):
        raise ValueError("Every original page needs positive planned seconds")
    weight = {
        k: int(x.get("relevance", {}).get(audience, x.get("value", 1)))
        for k, x in candidates.items()
    }
    if any(x < 0 for x in weight.values()):
        raise ValueError("Relevance values must be nonnegative")
    index = {key: i for i, key in enumerate(ids)}
    order_key = lambda k: (candidates[k]["order"], index[k])
    best = None
    picked = []
    for n in range(lo, hi + 1):
        for group in combinations(ids, n):
            g = set(group)
            if not needed <= g or not roles <= {candidates[k]["role"] for k in g}:
                continue
            if any(
                req not in g or order_key(req) >= order_key(k)
                for k in g
                for req in candidates[k].get("needs", [])
            ):
                continue
            elapsed = sum(seconds[k] for k in g)
            if elapsed > track["max_seconds"]:
                continue
            approval = (
                sum(weight[k] for k in g),
                len({candidates[k]["role"] for k in g}),
                -elapsed,
            )
            if best is None or approval > best:
                best = approval
                picked = group
    if best is None:
        raise ValueError(
            "No complete audience route fits the time budget and required pages"
        )
    route = sorted(picked, key=order_key)
    return route, seconds, {k: weight[k] for k in ids}


def signature(slide):
    return hashlib.sha256(
        etree.tostring(slide.shapes._spTree, method="c14n")
    ).hexdigest()


def build(p, sources, out):
    d = Presentation(sources.path(p["original"]))
    original = list(d.slides)
    orig_ids = list(d.slides._sldIdLst)
    card_set = p["cards"]
    cards = {k["id"]: k for k in card_set}
    if len(cards) != len(card_set):
        raise ValueError("Each research claim needs its own ID")
    routes = p["routes"]
    track = routes[p["route"]]
    selected, seconds, weights = choose(cards, track)
    physical = [cards[k]["slide"] for k in selected]
    if len(set(physical)) != len(physical) or any(
        type(i) is not int or not 1 <= i <= len(original) for i in physical
    ):
        raise ValueError("Live original pages must be distinct and available")
    for el in orig_ids:
        d.slides._sldIdLst.remove(el)
    for i in physical:
        d.slides._sldIdLst.append(orig_ids[i - 1])
    for i, x in enumerate(orig_ids, 1):
        if i not in physical:
            d.part.drop_rel(x.rId)
    plan = []
    total = 0
    for k, i in zip(selected, physical):
        item = cards[k]
        page = original[i - 1]
        check = sources.take(
            k, {"file": p["original"], "slide": i, "expect": item["original_title"]}
        )
        sources.refs(k, item["evidence"])
        if page.notes_slide.notes_text_frame is None:
            raise ValueError("Original notes layout has no text slot")
        clip = item.get("audience", {}).get(track["audience"], {})
        remarks = clip.get("remarks", item["remarks"])
        if not remarks.strip():
            raise ValueError("Each selected research claim needs spoken interpretation")
        frame = page.notes_slide.notes_text_frame
        parts = [
            f"{track['audience']} · {total // 60}:{total % 60:02}–{(total + seconds[k]) // 60}:{(total + seconds[k]) % 60:02}",
            remarks,
        ]
        for k0 in ("transition", "question", "answer"):
            spoken = clip.get(k0, item.get(k0))
            if spoken:
                parts.append(spoken)
        if frame.text.strip():
            parts.extend(["", frame.text])
        if item.get("evidence"):
            locator = item["evidence"]
            if not isinstance(locator, list):
                locator = [locator]
            parts.extend(
                f"{r['file']} "
                + " ".join(
                    str(r.get(q, ""))
                    for q in (
                        "slide",
                        "shape",
                        "page",
                        "line",
                        "row",
                        "field",
                        "pointer",
                    )
                ).strip()
                for r in locator
            )
        frame.text = "\n".join(parts)
        plan.append(
            {
                "id": k,
                "claim": item["claim"],
                "source_title": check,
                "original_slide": i,
                "role": item["role"],
                "start": total,
                "end": total + seconds[k],
                "shapes_sha256": signature(page),
            }
        )
        total += seconds[k]
    d.save(out)
    reopened = Presentation(out)
    if len(reopened.slides) != len(plan) or any(
        signature(sl) != q["shapes_sha256"] for sl, q in zip(reopened.slides, plan)
    ):
        raise ValueError("A retained original page was altered")
    return {
        "goal": track["goal"],
        "audience": track["audience"],
        "budget": track["max_seconds"],
        "selected_seconds": total,
        "selected": plan,
        "omitted": [
            {
                "id": x,
                "role": cards[x]["role"],
                "seconds": seconds[x],
                "audience_relevance": weights[x],
            }
            for x in cards
            if x not in selected
        ],
    }
