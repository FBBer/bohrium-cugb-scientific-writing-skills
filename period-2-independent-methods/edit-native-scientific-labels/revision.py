"""Make transactional modifications to an original SVG with stable object IDs and style runs."""

from collections import Counter
from copy import deepcopy
from difflib import SequenceMatcher
from lxml import etree
import hashlib

EDITABLE_ATTRS = {
    "stroke",
    "fill",
    "stroke-width",
    "stroke-dasharray",
    "font-size",
    "font-weight",
    "font-family",
    "opacity",
    "x",
    "y",
    "transform",
    "d",
    "points",
    "width",
    "height",
    "cx",
    "cy",
    "r",
}


def digest(el):
    return hashlib.sha256(etree.tostring(el, method="c14n")).hexdigest()


def top_ids(root):
    ids = root.xpath("//*[@id]")
    counts = Counter(el.get("id") for el in ids)
    if any(x != 1 for x in counts.values()):
        raise ValueError("The original SVG contains duplicate identifiers")
    return {el.get("id"): el for el in ids}


def runs(el):
    return list(run_sequence(el))


def run_sequence(root):
    if root.text:
        yield root, "text", root.text
    for c in root:
        if isinstance(c.tag, str) and etree.QName(c).localname not in (
            "desc",
            "title",
            "metadata",
        ):
            yield from run_sequence(c)
        if c.tail:
            yield c, "tail", c.tail


def rewrite_label(el, was, now):
    if etree.QName(el).localname not in ("text", "tspan", "textPath", "desc", "title"):
        raise ValueError("For label edits target an individual native text object")
    pieces = runs(el)
    original = "".join(x[2] for x in pieces)
    if not was or original.count(was) != 1:
        raise ValueError("Old label text is absent or ambiguous")
    st = original.index(was)
    owners = [i for i, (_, _, s) in enumerate(pieces) for _ in s]
    final_text = original[:st] + now + original[st + len(was) :]
    slots = owners[:st]
    for _, a, b, c, d in SequenceMatcher(None, was, now, autojunk=False).get_opcodes():
        if a == b:
            slots.extend([owners[max(st, st + a - 1)]] * (d - c))
        else:
            slots.extend(
                owners[st + a + min(b - a - 1, j * (b - a) // max(1, d - c))]
                for j in range(d - c)
            )
    slots += owners[st + len(was) :]
    if len(slots) != len(final_text):
        raise ValueError("Text run mapping failed")
    data = [""] * len(pieces)
    for char, owner in zip(final_text, slots):
        data[owner] += char
    for (node, attr, old), new in zip(pieces, data):
        setattr(node, attr, new)
    return original, final_text


def build(p, sources, out):
    source = sources.path(p["original"])
    parser = etree.XMLParser(
        resolve_entities=False, no_network=True, remove_blank_text=False
    )
    tree = etree.parse(str(source), parser)
    root = tree.getroot()
    if etree.QName(root).localname != "svg" or root.xpath("//*[local-name()='script']"):
        raise ValueError("Select an original artwork-only SVG")
    available = top_ids(root)
    edits = p["entries"]
    targeted = {r["id"] for r in edits}
    if not edits or not targeted.issubset(available):
        raise ValueError("Supply the unique original IDs of every requested change")
    protected = set(available) - targeted
    for target in targeted:
        protected.difference_update(
            x.get("id") for x in available[target].iterancestors()
        )
    editable_runs = {}
    for item in edits:
        if item.get("field", "text") != "text":
            continue
        obj = available[item["id"]]
        for node, _, _ in run_sequence(obj):
            if node is not obj and node.get("id"):
                editable_runs[node.get("id")] = (
                    node.tag,
                    dict(node.attrib),
                    node.getparent(),
                )
    protected -= set(editable_runs)
    before = {i: digest(available[i]) for i in protected}
    results = []
    for item in edits:
        obj = available[item["id"]]
        directive = sources.refs(item["id"], item["source"])
        key = item.get("field", "text")
        old, new = item["from"], item["to"]
        for fact in directive:
            if isinstance(fact, dict) and any(
                fact[k] != item.get(k, "text" if k == "field" else None)
                for k in ("id", "field", "from", "to")
                if k in fact
            ):
                raise ValueError(
                    "Requested operation differs from the original instructions"
                )
        if key == "text":
            a, b = rewrite_label(obj, old, new)
        elif key in EDITABLE_ATTRS:
            a, b = obj.get(key), new
            if a != old:
                raise ValueError(
                    "Original style or geometry differs from the declared old value"
                )
            if new is None:
                obj.attrib.pop(key, None)
            else:
                obj.set(key, str(new))
        else:
            raise ValueError("Unsupported native SVG field")
        results.append(
            {
                "object": item["id"],
                "property": key,
                "from": a,
                "to": b,
                "group": obj.getparent().get("id"),
            }
        )
    for i, stamp in before.items():
        if digest(available[i]) != stamp:
            raise ValueError("An unrequested original object changed: " + i)
    for k, (tag, attrs, parent) in editable_runs.items():
        node = available[k]
        if (
            node.tag != tag
            or dict(node.attrib) != attrs
            or node.getparent() is not parent
        ):
            raise ValueError("The native styles or grouping of an edited label changed")
    if set(p.get("retain_ids", [])) - protected:
        raise ValueError(
            "A requested protected SVG ID is missing or involved in an edit"
        )
    tree.write(str(out), encoding="UTF-8", xml_declaration=True)
    return {
        "edits": results,
        "unchanged_object_ids": sorted(protected),
        "retained_sha256": before,
        "style_retained_run_ids": sorted(editable_runs),
        "dimensions": {k: root.get(k) for k in ("width", "height", "viewBox")},
    }
