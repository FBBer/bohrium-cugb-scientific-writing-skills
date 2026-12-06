"""Attach condition-specific evidence to editable pathway objects while preserving source artwork."""

from hashlib import sha256
from lxml import etree as xml
from materials import box, number
from plate import (
    BLUE,
    GREEN,
    INK,
    PALE,
    RULE,
    SLATE,
    SVG,
    add,
    dot,
    group,
    label,
    page,
    rect,
    save,
    trace,
)


def signature(element):
    return sha256(xml.tostring(element, method="c14n", exclusive=True)).hexdigest()


def origin_anchor(native, node):
    explicit = node.get("data-anchor")
    if explicit:
        return tuple(map(number, explicit.replace(",", " ").split()))
    if any(item.get("transform") for item in [node, *node.iterancestors()]):
        raise ValueError("Use a source-declared global anchor for a transformed target")
    kind = xml.QName(node).localname
    if kind in {"circle", "ellipse"}:
        return number(node.get("cx")), number(node.get("cy"))
    if kind == "rect":
        return number(node.get("x", "0")) + number(node.get("width")) / 2, number(
            node.get("y", "0")
        )
    raise ValueError("Provide an unambiguous exact anchor for this original node")


def build(plan, src, out):
    file = src.path(plan["diagram"])
    parser = xml.XMLParser(resolve_entities=False, no_network=True)
    art = xml.parse(str(file), parser).getroot()
    if art.tag != f"{{{SVG}}}svg" or art.xpath("//*[local-name()='script']"):
        raise ValueError("A safe, portable native SVG pathway is required")
    target_ids = art.xpath("//*[@id]")
    index = {o.get("id"): o for o in target_ids if o is not art}
    if len(index) != len([o for o in target_ids if o is not art]):
        raise ValueError("Original pathway identifiers are duplicated")
    if art.get("id") in index:
        raise ValueError("The original viewport uses another object's identifier")
    x0, y0, w, h = map(number, art.get("viewBox", "").replace(",", " ").split())
    box([x0, y0, x0 + w, y0 + h])
    items = plan["annotations"]
    if not 1 <= len(items) <= 4:
        raise ValueError(
            "One view should show one to four distinct interpretation cards"
        )
    if len({r["target"] for r in items}) != len(items) or any(
        r["target"] not in index for r in items
    ):
        raise ValueError("Each observation needs a distinct original target ID")
    before = {k: signature(v) for k, v in index.items()}
    whole = page(plan, 670)
    objects = group(whole, "retained-source-pathway")
    rect(objects, 48, 137, 614, 397, "white", RULE, 7)
    sf = min(594 / w, 377 / h)
    x, y = 48 + (614 - sf * w) / 2, 137 + (397 - sf * h) / 2
    art.set("x", str(x))
    art.set("y", str(y))
    art.set("width", str(sf * w))
    art.set("height", str(sf * h))
    objects.append(art)
    outvals = []
    label(whole, 691, 147, plan["cards_title"], 254, 17, INK, True)
    for i, item in enumerate(items, start=1):
        loc = src.fact("condition-" + str(i), item["source"])
        target = index[item["target"]]
        key = loc.get("identity")
        if (
            not isinstance(key, str)
            or not key.strip()
            or loc.get("target") != item["target"]
            or key != target.get("data-identity")
        ):
            raise ValueError(
                "The source observation names a different scientific entity"
            )
        anchor = origin_anchor(art, target)
        ax, ay = anchor
        if not (x0 <= ax <= x0 + w and y0 <= ay <= y0 + h):
            raise ValueError("A pathway callout belongs to a different viewport")
        xy = (x + (ax - x0) * sf, y + (ay - y0) * sf)
        col = (GREEN, BLUE, SLATE, "#A45235")[i - 1]
        pin = group(whole, "callout-marker-" + str(i))
        dot(pin, *xy, 9, "white", col, 1.7)
        label(pin, xy[0], xy[1] + 4, i, 22, 11, col, True, "middle")
        here = 168 + (i - 1) * 88
        card = group(whole, "source-card-" + str(i))
        rect(card, 690, here, 262, 76, PALE[i - 1], radius=6)
        dot(card, 709, here + 19, 8, col, None)
        label(card, 709, here + 23, i, 19, 11, "white", True, "middle")
        label(card, 725, here + 24, loc["context"], 216, 15, col, True)
        label(card, 705, here + 49, loc["observation"], 233, 14, INK, max_lines=2)
        if item.get("bound_passage"):
            src.sources(f"pathway-observation-{i}", item["bound_passage"])
        outvals.append(
            dict(
                target=item["target"],
                source_identity=loc["identity"],
                at=anchor,
                output=xy,
                observed_in=loc["context"],
                observation=loc["observation"],
            )
        )
    if any(signature(index[k]) != v for k, v in before.items()):
        raise ValueError("A retained original pathway object was changed")
    ids = whole.xpath("//*[@id]/@id")
    if len(set(ids)) != len(ids):
        raise ValueError(
            "An original object conflicts with the appended callout identifiers"
        )
    scope = src.fact("evidence-scope", plan["scope"])
    label(whole, 49, 578, scope, 900, 16, INK, max_lines=2)
    save(whole, out, plan, 670)
    return {
        "retained_source_objects": before,
        "native_viewport": [x0, y0, w, h],
        "condition_annotations": outvals,
        "scope": scope,
    }
