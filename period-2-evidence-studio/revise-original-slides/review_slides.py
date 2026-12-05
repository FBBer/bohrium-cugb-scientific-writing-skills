"""Edit named objects in an existing PowerPoint package and audit which original parts changed."""

import io, posixpath, re
from zipfile import ZipFile
from lxml import etree as E
from openpyxl import load_workbook
from openpyxl.utils.cell import range_boundaries
from pptx import Presentation
from casework import unique, original, norm, digest, replace_runs
from slidecraft import source

N = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}


def xp(node, s):
    return node.xpath(s, namespaces=N)


def xmlbytes(node):
    return E.tostring(node, encoding="UTF-8", xml_declaration=True, standalone=True)


def rels(name):
    folder, file = posixpath.split(name)
    return posixpath.join(folder, "_rels", file + ".rels")


def link(raw, name, id):
    root = E.fromstring(raw[rels(name)])
    r = unique((k for k in root if k.get("Id") == id), "relationship")
    if r.get("TargetMode") == "External":
        raise ValueError("External object requires its original source file")
    tar = r.get("Target")
    return (
        tar.strip("/")
        if tar.startswith("/")
        else posixpath.normpath(posixpath.join(posixpath.dirname(name), tar))
    )


def swap(node, old, new):
    paras = xp(node, ".//a:p") if E.QName(node).localname != "p" else [node]
    matches = [
        (a, ts, full)
        for a in paras
        if (ts := xp(a, ".//a:t"))
        and (full := "".join(t.text or "" for t in ts)).count(old)
    ]
    _, ts, s = unique(matches, "original text paragraph")
    if not old or s.count(old) != 1:
        raise ValueError("Requested text edit is ambiguous")
    replace_runs(ts, old, new)


def patch_chart(raw, name, series, category, old, new, edits):
    chart = E.fromstring(raw[name])
    ss = unique(
        (
            v
            for v in xp(chart, ".//c:ser")
            if str(series) in xp(v, "./c:tx//c:v/text()")
        ),
        "native series",
    )
    cats = xp(ss, "./c:cat//c:pt")
    pt = unique(
        (r for r in cats if "".join(xp(r, "./c:v/text()")) == str(category)),
        "chart category",
    )
    idx = int(pt.get("idx"))
    val = unique(
        (r for r in xp(ss, "./c:val//c:pt") if int(r.get("idx")) == idx),
        "numeric chart point",
    )
    v = unique(xp(val, "./c:v"), "cached numeric value")
    if float(v.text) != float(old):
        raise ValueError("Original chart cache differs")
    formula = unique(xp(ss, "./c:val/c:numRef/c:f/text()"), "workbook range")
    sh, rg = formula.rsplit("!", 1)
    sh = sh.strip("'").replace("''", "'")
    c1, r1, c2, r2 = range_boundaries(rg.replace("$", ""))
    if (c2 > c1 and r2 > r1) or idx > max(r2 - r1, c2 - c1):
        raise ValueError("Unrecognized chart data range")
    ext = unique(xp(chart, ".//c:externalData"), "embedded chart workbook")
    book = link(raw, name, ext.get("{" + N["r"] + "}id"))
    wb = load_workbook(io.BytesIO(raw[book]))
    c = wb[sh].cell(r1 + (idx if r2 > r1 else 0), c1 + (idx if c2 > c1 else 0))
    if float(c.value) != float(old):
        raise ValueError("Original embedded workbook differs from chart cache")
    c.value = float(new)
    buff = io.BytesIO()
    wb.save(buff)
    wb.close()
    raw[book] = buff.getvalue()
    v.text = str(new)
    raw[name] = xmlbytes(chart)
    edits.update((name, book))


def build(root, out, p, ev):
    f = original(root, p["original"])
    deck = Presentation(f)
    ev.bind(
        "original-deck",
        {"file": p["original"], "original_asset": True},
        "original editable deck",
    )
    with ZipFile(f) as z:
        raw = {n: z.read(n) for n in z.namelist()}
        infos = z.infolist()
    start = raw.copy()
    touched = set()
    log = []
    for ix, op in enumerate(p["edits"], 1):
        number = int(op["slide"])
        if not 1 <= number <= len(deck.slides):
            raise ValueError("Original slide missing")
        page = deck.slides[number - 1]
        part = str(page.part.partname).lstrip("/")
        doc = E.fromstring(raw[part])
        shape = op.get("shape")
        key = "edit-" + str(ix)
        facts = source(ev, key, op["source"], "correction source")
        if op["kind"] in ("cell", "chart") and re.fullmatch(
            r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)", str(op["new"]).strip()
        ):
            desired = float(op["new"])
            numbers = []
            for fval in facts:
                if isinstance(fval, (int, float)):
                    numbers.append(float(fval))
                elif isinstance(fval, str):
                    numbers.extend(
                        float(x)
                        for x in re.findall(
                            r"(?<![\d.])[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?![\d.])", fval
                        )
                    )
            if not any(v == desired for v in numbers):
                raise ValueError(
                    "Proposed native value disagrees with the correction source; for a derived value provide its checked calculation"
                )
        if op["kind"] == "notes":
            rel = unique(
                (
                    r
                    for r in E.fromstring(raw[rels(part)])
                    if r.get("Type", "").endswith("/notesSlide")
                ),
                "original speaker notes",
            )
            name = link(raw, part, rel.get("Id"))
            nr = E.fromstring(raw[name])
            body = unique(
                (
                    x
                    for x in xp(nr, ".//p:sp")
                    if xp(x, "./p:nvSpPr/p:nvPr/p:ph[@type='body']")
                ),
                "native notes body",
            )
            swap(body, op["old"], op["new"])
            raw[name] = xmlbytes(nr)
            touched.add(name)
        else:
            nodes = [
                sh
                for sh in page.shapes
                if (
                    sh.shape_id == shape if isinstance(shape, int) else sh.name == shape
                )
            ]
            target = unique(nodes, "original slide shape")
            obj = unique(
                (
                    c.getparent().getparent()
                    for c in xp(doc, ".//p:cNvPr")
                    if c.get("id") == str(target.shape_id)
                ),
                "native target",
            )
            if op["kind"] == "chart":
                rel = unique(xp(obj, ".//c:chart"), "original chart").get(
                    "{" + N["r"] + "}id"
                )
                patch_chart(
                    raw,
                    link(raw, part, rel),
                    op["series"],
                    op["category"],
                    op["old"],
                    op["new"],
                    touched,
                )
            else:
                if op["kind"] == "cell":
                    rows = xp(obj, ".//a:tbl/a:tr")
                    ri, ci = op["cell"]
                    if min(ri, ci) < 1:
                        raise ValueError("Table cells are one based")
                    obj = xp(rows[ri - 1], "./a:tc")[ci - 1]
                elif op["kind"] != "text":
                    raise ValueError("Unknown edit operation")
                swap(obj, str(op["old"]), str(op["new"]))
                raw[part] = xmlbytes(doc)
                touched.add(part)
        log.append(
            {
                "slide": number,
                "shape": shape,
                "operation": op["kind"],
                "before": op["old"],
                "after": op["new"],
            }
        )
    if not log:
        raise ValueError("No original slide changes")
    with ZipFile(out, "w") as z:
        for info in infos:
            z.writestr(info, raw[info.filename])
    actual = {k for k in raw if raw[k] != start[k]}
    if not actual <= touched:
        raise ValueError("An unrelated package part changed")
    Presentation(out)
    return {
        "original_sha256": digest(f),
        "edits": log,
        "changed_parts": sorted(actual),
        "byte_identical_parts": len(raw) - len(actual),
    }
