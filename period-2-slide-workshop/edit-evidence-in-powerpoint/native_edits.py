"""Apply source-driven corrections to original PowerPoint objects, including live chart workbooks."""

from io import BytesIO
from copy import deepcopy
from decimal import Decimal, InvalidOperation
from zipfile import ZipFile, ZIP_DEFLATED
import re
from lxml import etree as E
from openpyxl.utils.cell import range_boundaries, coordinate_to_tuple
from core import *


def patch_text(paragraph, old, new):
    """Use the original character offsets across runs. Characters outside the range keep their runs."""
    runs = getxml(paragraph, "./a:r/a:t|./a:fld/a:t")
    texts = [r.text or "" for r in runs]
    text = "".join(texts)
    if not old or text.count(old) != 1:
        raise ValueError("The indicated text is missing or ambiguous in the original paragraph.")
    first = text.index(old)
    last = first + len(old)
    pos = 0
    for node, part in zip(runs, texts):
        end = pos + len(part)
        if pos < last and end > first:
            prefix = part[: max(0, first - pos)]
            suffix = part[max(0, last - pos) :] if last < end else ""
            node.text = prefix + (new if pos <= first < end else "") + suffix
        pos = end


def formula_range(s):
    m = re.fullmatch(
        r"(?:'((?:[^']|'')+)'|([^!]+))!(\$?[A-Z]+\$?\d+(?::\$?[A-Z]+\$?\d+)?)", s or ""
    )
    if not m:
        return None
    sheet = (m[1] or m[2]).replace("''", "'")
    return sheet, range_boundaries(m[3].replace("$", ""))


def member_index(cell, bounds):
    row, col = coordinate_to_tuple(cell.replace("$", ""))
    left, top, right, bottom = bounds
    if not (left <= col <= right and top <= row <= bottom):
        return None
    if left != right and top != bottom:
        raise ValueError("A chart cache must reference one source vector.")
    return (row - top) if left == right else (col - left)


def equal(x, y, numeric):
    if not numeric:
        return str(x) == str(y)
    try:
        return Decimal(str(x)) == Decimal(str(y))
    except InvalidOperation:
        return False


def write_cell(binary, sheet, coordinate, old, value, numeric):
    """Edit exactly one native spreadsheet cell, retaining every unmodified workbook part."""
    X = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    qn = lambda v: "{" + X + "}" + v
    pack = Package(BytesIO(binary))
    wp = pack.primary()
    w = pack.xml(wp)
    sh = single([v for v in w.iter(qn("sheet")) if v.get("name") == sheet], "embedded sheet")
    part = pack.dest(wp, sh.get(tag("r:id")))
    ws = pack.xml(part)
    el = single(
        [c for c in ws.iter(qn("c")) if c.get("r") == coordinate], "embedded worksheet cell"
    )
    if el.find(qn("f")) is not None:
        raise ValueError(
            "A formula controls this cell. Edit its contributing source cells explicitly."
        )
    v = el.find(qn("v"))
    oldval = v.text if v is not None else ""
    if el.get("t") == "s":
        ss = single(
            [r for r in pack.connections(wp) if relkind(r) == "sharedStrings"],
            "shared string table",
        )
        strs = pack.xml(resolve(wp, ss.get("Target")))
        oldval = "".join(st.text or "" for st in strs[int(oldval)].iter(qn("t")))
    elif el.get("t") == "inlineStr":
        oldval = "".join(st.text or "" for st in el.iter(qn("t")))
    if not equal(oldval, old, numeric):
        raise ValueError("Embedded workbook cell does not equal the claimed original value.")
    for child in list(el):
        if child.tag in (qn("v"), qn("is")):
            el.remove(child)
    if numeric:
        el.attrib.pop("t", None)
        E.SubElement(el, qn("v")).text = str(value)
    else:
        el.set("t", "inlineStr")
        E.SubElement(E.SubElement(el, qn("is")), qn("t")).text = str(value)
    pack.set(part, ws)
    out = BytesIO()
    pack.save(out)
    return out.getvalue()


def cache_hits(pkg, part, sheet, cell):
    xml = pkg.xml(part)
    hits = []
    for ref in getxml(xml, ".//c:numRef|.//c:strRef"):
        f = ref.find(tag("c:f"))
        v = formula_range(f.text) if f is not None else None
        if not v or v[0] != sheet:
            continue
        idx = member_index(cell, v[1])
        if idx is None:
            continue
        num = ref.tag == tag("c:numRef")
        vals = getxml(ref, "./c:numCache/c:pt/c:v" if num else "./c:strCache/c:pt/c:v")
        node = single(
            [pt for pt in vals if pt.getparent().get("idx") == str(idx)],
            "editable chart cache item",
        )
        hits.append((node, num))
    return xml, hits


def update_chart(pkg, slidepart, el, op, value):
    chart = single(getxml(el, ".//c:chart"), "editable chart")
    cp = pkg.dest(slidepart, chart.get(tag("r:id")))
    ext = single(getxml(pkg.xml(cp), ".//c:externalData"), "embedded chart data")
    book = pkg.dest(cp, ext.get(tag("r:id")))
    sheet = op["sheet"]
    cell = op["cell"].replace("$", "").upper()
    hits = []
    charts = []
    # A single embedded workbook can feed more than one chart. Keep all referencing caches consistent.
    for p in list(pkg.parts):
        if not p.startswith("ppt/charts/") or not p.endswith(".xml") or "/_rels/" in p:
            continue
        if not any(
            relkind(r) == "package" and resolve(p, r.get("Target")) == book
            for r in pkg.connections(p)
        ):
            continue
        tree, current = cache_hits(pkg, p, sheet, cell)
        if current:
            charts.append((p, tree))
            hits.extend(current)
    if not hits:
        raise ValueError("Specified worksheet cell is outside the chart data ranges.")
    numeric = hits[0][1]
    if any(typ != numeric or not equal(item.text, op["old"], numeric) for item, typ in hits):
        raise ValueError("Original cache disagrees with the source or cell type.")
    if numeric and not Decimal(str(value)).is_finite():
        raise ValueError("Supply a finite scientific measurement.")
    pkg.parts[book] = write_cell(pkg.parts[book], sheet, cell, op["old"], value, numeric)
    for item, _ in hits:
        item.text = str(value)
        if op.get("negative_fill") == "same_series" and numeric and Decimal(str(value)) < 0:
            for ser in getxml(item, "ancestor::c:ser[parent::c:barChart or parent::c:bar3DChart]"):
                invert = ser.find(tag("c:invertIfNegative"))
                if invert is None:
                    invert = E.Element(tag("c:invertIfNegative"))
                    ix = next(
                        (
                            i
                            for i, x in enumerate(ser)
                            if E.QName(x).localname not in ("idx", "order", "tx", "spPr")
                        ),
                        len(ser),
                    )
                    ser.insert(ix, invert)
                invert.set("val", "0")
    for path, tree in charts:
        if op.get("category_labels") == "below_plot":
            for axis in getxml(tree, ".//c:catAx"):
                labels = axis.find(tag("c:tickLblPos"))
                if labels is None:
                    labels = E.Element(tag("c:tickLblPos"))
                    ix = next(
                        (
                            j
                            for j, x in enumerate(axis)
                            if E.QName(x).localname in ("spPr", "txPr", "crossAx")
                        ),
                        len(axis),
                    )
                    axis.insert(ix, labels)
                labels.set("val", "low")
        pkg.set(path, tree)
    return {
        "embedded_file": book,
        "embedded_sheet": sheet,
        "embedded_cell": cell,
        "caches_updated": len(hits),
    }


def audit_columns(deck, pdf, specs):
    """Compare simple solid-fill vertical columns to the actual vector shapes in a rendered PDF."""
    import pymupdf
    from pptx import Presentation
    from statistics import median

    pr = Presentation(deck)
    checked = []
    with pymupdf.open(pdf) as doc:
        for spec in specs:
            ind = spec["slide"] - 1
            pg = doc[ind]
            shape_id = spec["shape_id"]
            sh = single(
                [s for s in pr.slides[ind].shapes if s.shape_id == shape_id], "column chart"
            )
            if not sh.has_chart or len(sh.chart.series) != 1:
                raise ValueError("Column verification requires one native series.")
            vals = [
                float(v)
                for v in sh.chart.series[spec.get("series", 0)].values
                if v is not None and v != 0
            ]
            if not vals:
                raise ValueError("The column chart has no nonzero measurements.")
            sx = pg.rect.width / pr.slide_width
            sy = pg.rect.height / pr.slide_height
            frame = pymupdf.Rect(
                sh.left * sx - 1,
                sh.top * sy - 1,
                (sh.left + sh.width) * sx + 1,
                (sh.top + sh.height) * sy + 1,
            )
            col = spec["fill"].lstrip("#")
            expected = tuple(int(col[j : j + 2], 16) / 255 for j in (0, 2, 4))
            bars = []
            for path in pg.get_drawings():
                fill = path.get("fill")
                r = path["rect"]
                if (
                    not fill
                    or len(fill) != 3
                    or max(abs(a - b) for a, b in zip(fill, expected)) > 0.015
                ):
                    continue
                if r in frame and r.width > 2 and r.height > 1:
                    bars.append(r)
            bars.sort(key=lambda v: v.x0)
            if len(bars) != len(vals):
                raise ValueError(
                    "Rendered columns do not match the original series. Inspect PDF geometry."
                )
            scales = [r.height / abs(v) for r, v in zip(bars, vals)]
            zero = [r.y1 if v > 0 else r.y0 for r, v in zip(bars, vals)]
            scale = median(scales)
            if max(zero) - min(zero) > 2.0 or any(
                abs(r.height - abs(v) * scale) > max(2, r.height * 0.04) for r, v in zip(bars, vals)
            ):
                raise ValueError(
                    "The projected signed columns disagree with the native data, baseline, or height."
                )
            checked.append(
                {
                    "slide": ind + 1,
                    "shape_id": shape_id,
                    "native_values": vals,
                    "baseline_pt": zero,
                    "rectangles_pt": [list(r) for r in bars],
                }
            )
    return checked


def edit(root, plan, out):
    path = original(root, plan["deck"])
    pkg = Package(path)
    before = dict(pkg.parts)
    parts = pkg.slides()
    log = []
    links = []
    if not plan.get("changes"):
        raise ValueError("Supply actual requested changes to the original deck.")
    for idx, op in enumerate(plan["changes"]):
        n = int(op["slide"])
        if not 1 <= n <= len(parts):
            raise ValueError("Original slide out of range.")
        part = parts[n - 1]
        slide = pkg.xml(part)
        target = shape(pkg, slide, op["shape_id"])
        val, ev = source(root, op["source"])
        ev.update(target=f"slide {n} / object {op['shape_id']}")
        links.append(ev)
        value = op.get("new", val)
        if "value_from_source" in op and op["value_from_source"] and str(value) != str(val):
            raise ValueError("Supplied replacement differs from the original cell.")
        row = {"slide": n, "shape_id": op["shape_id"], "kind": op["kind"], "source": ev}
        if op["kind"] == "chart_cell":
            row.update(update_chart(pkg, part, target, op, value))
        elif op["kind"] in ("text", "table_cell", "notes"):
            if op["kind"] == "notes":
                nr = single(
                    [r for r in pkg.connections(part) if relkind(r) == "notesSlide"],
                    "speaker notes",
                )
                part = resolve(part, nr.get("Target"))
                slide = pkg.xml(part)
                target = single(
                    [
                        s
                        for s in pkg.shapes(slide)
                        if getxml(s, './p:nvSpPr/p:nvPr/p:ph[@type="body"]')
                    ],
                    "notes body",
                )
            if op["kind"] == "table_cell":
                tr = getxml(target, ".//a:tbl/a:tr")
                rr, cc = op["table_cell"]
                if not 1 <= rr <= len(tr) or not 1 <= cc <= len(tr[rr - 1].findall(tag("a:tc"))):
                    raise ValueError("Table cell outside original.")
                target = tr[rr - 1].findall(tag("a:tc"))[cc - 1]
            paragraphs = [
                p
                for p in getxml(target, ".//a:p")
                if op["old"] in "".join(getxml(p, "./a:r/a:t/text()|./a:fld/a:t/text()"))
            ]
            if "paragraph" in op:
                p_all = getxml(target, ".//a:p")
                ix = int(op["paragraph"])
                if not 1 <= ix <= len(p_all):
                    raise ValueError("Paragraph outside original.")
                paragraphs = [p_all[ix - 1]]
            patch_text(single(paragraphs, "target paragraph"), op["old"], str(value))
            pkg.set(part, slide)
        elif op["kind"] == "box":
            t = single(
                getxml(target, "./p:spPr/a:xfrm|./p:xfrm|./p:grpSpPr/a:xfrm"), "original transform"
            )
            off = t.find(tag("a:off"))
            ext = t.find(tag("a:ext"))
            old = [int(off.get(k)) for k in ("x", "y")] + [int(ext.get(k)) for k in ("cx", "cy")]
            a, b, w, h = map(int, op["new_emu"])
            W, Ht = pkg.size()
            if old != op["old_emu"] or min(a, b) < 0 or min(w, h) <= 0 or a + w > W or b + h > Ht:
                raise ValueError("Original/new box is inconsistent with the source canvas.")
            for el, keys, vals in [(off, ("x", "y"), (a, b)), (ext, ("cx", "cy"), (w, h))]:
                for key, v in zip(keys, vals):
                    el.set(key, str(v))
            pkg.set(part, slide)
        else:
            raise ValueError("Unknown editable operation.")
        log.append(row)
    changed = sorted(p for p in pkg.parts if pkg.parts[p] != before[p])
    output = out / "presentation.pptx"
    pkg.save(output)
    writej(
        out / "object-changes.json",
        {
            "original": plan["deck"],
            "original_sha256": H(path.read_bytes()),
            "changes": log,
            "changed_parts": changed,
            "identical_parts": len(before) - len(changed),
        },
    )
    return links
