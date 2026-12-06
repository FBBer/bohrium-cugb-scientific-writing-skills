"""Correct recorded transport direction on a native pathway while retaining its original objects."""

from hashlib import sha256
from lxml import etree as X
from source import n
from graphic import S


def shape_signature(node):
    return sha256(X.tostring(node, method="c14n", exclusive=True)).hexdigest()


def endpoints(el):
    kind = X.QName(el).localname
    if kind == "line":
        return [(n(el.get("x1")), n(el.get("y1"))), (n(el.get("x2")), n(el.get("y2")))]
    if kind == "polyline":
        coords = el.get("points").replace(",", " ").split()
        if len(coords) % 2 or len(coords) < 4:
            raise ValueError("Malformed original native route")
        v = list(map(n, coords))
        return list(zip(v[::2], v[1::2]))
    raise ValueError(
        "Use a native line or polyline for a geometry-preserving direction correction"
    )


def reverse(el, coords):
    if X.QName(el).localname == "line":
        x1, y1, x2, y2 = [el.get(key) for key in ("x1", "y1", "x2", "y2")]
        el.attrib.update({"x1": x2, "y1": y2, "x2": x1, "y2": y1})
    else:
        tokens = el.get("points").replace(",", " ").split()
        el.set(
            "points",
            " ".join(f"{x},{y}" for x, y in list(zip(tokens[::2], tokens[1::2]))[::-1]),
        )


def build(p, src, out):
    artwork = src.file(p["original"])
    root = X.parse(
        str(artwork), X.XMLParser(no_network=True, resolve_entities=False)
    ).getroot()
    if root.tag != f"{{{S}}}svg" or root.xpath("//*[local-name()='script']"):
        raise ValueError("Use an actual native pathway with no animated execution")
    all_objects = root.xpath("//*[@id]")
    by_id = {el.get("id"): el for el in all_objects}
    if len(all_objects) != len(by_id):
        raise ValueError("Original pathway identifiers are duplicated")
    edits = [src.get("confirmed-transport", loc) for loc in p["changes"]]
    touched = {s["edge"] for s in edits}
    if not 1 <= len(edits) <= 3 or len(edits) != len(touched) or touched - by_id.keys():
        raise ValueError("Specify one to three distinct and existing native routes")
    excluded = set(touched)
    for edge in touched:
        excluded.update(i.get("id") for i in by_id[edge].iterancestors())
    remaining = {
        k: shape_signature(obj) for k, obj in by_id.items() if k not in excluded
    }
    verified = []
    for entry in edits:
        el = by_id[entry["edge"]]
        old = tuple(el.get(k) for k in ("data-from", "data-to"))
        desired = tuple(entry["correct"])
        prior = tuple(entry["previous"])
        if (
            len(desired) != 2
            or old != prior
            or desired != old[::-1]
            or old[0] == old[1]
        ):
            raise ValueError(
                "The scientific amendment must match the original followed by reversed endpoints"
            )
        if any(key not in by_id for key in old):
            raise ValueError("Original biological source and destination must exist")
        if any(
            not by_id[key].get("data-identity")
            or by_id[key].get("data-identity") != entry["identities"].get(key)
            for key in old
        ):
            raise ValueError(
                "Evidence has another scientific identity at the source or receiver"
            )
        coordinates = endpoints(el)
        if (
            el.get("marker-start") not in (None, "none")
            or not el.get("marker-end")
            or el.get("marker-end") == "none"
        ):
            raise ValueError("Confirm a single directed arrival marker in the original")
        if (
            len(set(coordinates)) != len(coordinates)
            or coordinates[0] == coordinates[-1]
        ):
            raise ValueError("Confirm a nondegenerate directional path in the source")
        ends = entry.get("old_points")
        if ends and [list(x) for x in [coordinates[0], coordinates[-1]]] != ends:
            raise ValueError(
                "The observed original path and specified spatial endpoints disagree"
            )
        keep = {
            a: b
            for a, b in el.attrib.items()
            if a not in ("x1", "x2", "y1", "y2", "points", "data-from", "data-to")
        }
        reverse(el, coordinates)
        el.set("data-from", desired[0])
        el.set("data-to", desired[1])
        if endpoints(el) != coordinates[::-1] or any(
            el.get(a) != b for a, b in keep.items()
        ):
            raise ValueError(
                "Original path geometry or source styling changed during reversal"
            )
        verified.append(
            {
                "edge": entry["edge"],
                "before": old,
                "after": desired,
                "vertex_order": endpoints(el),
                "unchanged_attributes": keep,
                "context": entry["context"],
            }
        )
    if any(shape_signature(by_id[k]) != v for k, v in remaining.items()):
        raise ValueError("A protected native SVG object was unexpectedly altered")
    scope = src.get("scientific-context", p["scope"])
    X.ElementTree(root).write(str(out), encoding="utf-8", xml_declaration=True)
    return {
        "changes": verified,
        "retained_native_objects": remaining,
        "scientific_scope": scope,
    }
