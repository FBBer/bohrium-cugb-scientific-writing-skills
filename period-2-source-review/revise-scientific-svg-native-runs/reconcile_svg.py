"""Apply requested scientific SVG changes while verifying the original structure."""

from lxml import etree as e
from difflib import SequenceMatcher
from copy import deepcopy
import hashlib
import math
from originals import numeric

FIELDS = {
    "fill",
    "stroke",
    "stroke-width",
    "stroke-dasharray",
    "opacity",
    "display",
    "font-size",
    "points",
    "d",
    "transform",
    "x",
    "y",
    "cx",
    "cy",
    "width",
    "height",
    "marker-end",
}


def digest(el):
    return hashlib.sha256(e.tostring(el, method="c14n")).hexdigest()


def atomic_runs(node):
    if node.text:
        yield node, "text", node.text
    for child in node:
        if isinstance(child.tag, str) and e.QName(child).localname in (
            "tspan",
            "textPath",
            "a",
        ):
            yield from atomic_runs(child)
        if child.tail:
            yield child, "tail", child.tail


def replace(node, a, b):
    parts = list(atomic_runs(node))
    original = "".join(x[2] for x in parts)
    if not a or original.count(a) != 1:
        raise ValueError(
            "The requested original string must match one visible occurrence"
        )
    start = original.index(a)
    owners = [i for i, q in enumerate(parts) for _ in q[2]]
    mapping = owners[:start]
    for ty, i, j, m, n in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if ty == "insert":
            mapping.extend([owners[max(start, start + i - 1)]] * (n - m))
        elif ty in ("replace", "equal"):
            mapping.extend(
                owners[start + i + min(j - i - 1, k * (j - i) // (n - m))]
                for k in range(n - m)
            )
    mapping.extend(owners[start + len(a) :])
    target = original[:start] + b + original[start + len(a) :]
    if len(mapping) != len(target):
        raise ValueError("Native run mapping became ambiguous")
    fragments = [""] * len(parts)
    for c, k in zip(target, mapping):
        fragments[k] += c
    for (v, field, _), data in zip(parts, fragments):
        setattr(v, field, data)
    return target


def build(plan, src, out):
    path = src.file(plan["art"])
    parser = e.XMLParser(
        resolve_entities=False, no_network=True, remove_blank_text=False
    )
    tree = e.parse(str(path), parser)
    root = tree.getroot()
    if e.QName(root).localname != "svg" or root.xpath("//*[local-name()='script']"):
        raise ValueError("Open the original editable SVG artwork")
    tags = root.xpath("//*[@id]")
    inventory = {t.get("id"): t for t in tags}
    if len(tags) != len(inventory):
        raise ValueError("Original object identifiers must be distinct")
    change = plan["changes"]
    planned = {x["id"] for x in change}
    if not planned or planned - inventory.keys():
        raise ValueError("Locate each original edit target")
    changed = set(planned)
    for edit in change:
        node = inventory[edit["id"]]
        changed.update(x.get("id") for x in node.iterancestors())
        if edit["operation"] == "label":
            changed.update(x.get("id") for x, _, _ in atomic_runs(node))
    original = {
        key: digest(val) for key, val in inventory.items() if key not in changed
    }
    records = []
    for edit in change:
        id_ = edit["id"]
        node = inventory[id_]
        operation = edit["operation"]
        expected = edit.get("old")
        value = edit["new"]
        for r in src.refs(id_, edit["source"]):
            if isinstance(r, dict) and any(
                r[k] != edit.get(k)
                for k in ("id", "old", "new", "operation", "attribute")
                if k in r
            ):
                raise ValueError(
                    "The proposed update differs from the original request"
                )
        if operation == "label":
            if e.QName(node).localname not in ("text", "tspan"):
                raise ValueError("Target a scientific label instead of a generic group")
            protected = [(x, dict(x.attrib)) for x in node.iter()]
            actual = replace(node, expected, value)
            if any(a != dict(x.attrib) for x, a in protected):
                raise ValueError("Text styles changed during replacement")
        elif operation == "attribute":
            prop = edit["attribute"]
            if prop not in FIELDS or node.get(prop) != expected:
                raise ValueError(
                    "Original attribute is absent or differs from the expected value"
                )
            node.set(prop, str(value))
            actual = value
        elif operation == "move":
            before = node.get("transform", "")
            if before != expected:
                raise ValueError("Original transform differs")
            dx, dy = map(numeric, value)
            node.set("transform", f"translate({dx:g} {dy:g}) " + before)
            actual = node.get("transform")
        else:
            raise ValueError("Unsupported edit operation")
        records.append(
            {"id": id_, "operation": operation, "old": expected, "new": actual}
        )
    preserved = set(plan.get("preserve", []))
    if preserved - original.keys() or any(
        digest(inventory[k]) != v for k, v in original.items()
    ):
        raise ValueError("A protected original object changed or was missing")
    tree.write(str(out), encoding="UTF-8", xml_declaration=True)
    return {
        "modifications": records,
        "original_unchanged_ids": sorted(original),
        "canvas": {k: root.get(k) for k in ("width", "height", "viewBox")},
    }
