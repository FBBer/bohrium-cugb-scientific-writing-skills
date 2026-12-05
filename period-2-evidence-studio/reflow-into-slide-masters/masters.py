"""Reflow native source content onto genuine layouts of a supplied target template."""

import io, posixpath
from copy import deepcopy
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as E
from slidecraft import *
from review_slides import N, xp, rels, xmlbytes, link

RURI = N["r"]
ACT = "http://schemas.openxmlformats.org/package/2006/content-types"
WITH_ID = "http://schemas.openxmlformats.org/package/2006/relationships"


def bind_theme_text(a, b):
    tf = b.text_frame
    tf.clear()
    tf.word_wrap = True
    for i, par in enumerate(a.text_frame.paragraphs):
        dest = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        dest.level = par.level
        if par.alignment is not None:
            dest.alignment = par.alignment
        runs = iter(par.runs)
        for node in par._p:
            tag = E.QName(node).localname
            if tag == "br":
                dest.add_line_break()
            elif tag == "r":
                r = next(runs)
                new = dest.add_run()
                new.text = r.text
                if r.font.bold is not None:
                    new.font.bold = r.font.bold
                if r.font.italic is not None:
                    new.font.italic = r.font.italic
                if r.font.underline is not None:
                    new.font.underline = r.font.underline
                if r.hyperlink.address:
                    new.hyperlink.address = r.hyperlink.address
                new._r.get_or_add_rPr().set("cap", "none")
            elif tag == "fld":
                raise ValueError(
                    "Migrate the original dynamic text field directly into the target template"
                )


def build(root, out, p, ev):
    ev.bind(
        "target-template",
        {"file": p["template"], "original_asset": True},
        "original presentation template",
    )
    ev.bind(
        "source-deck",
        {"file": p["original"], "original_asset": True},
        "original editable deck",
    )
    pr = Presentation(original(root, p["template"]))
    doc = Presentation(original(root, p["original"]))
    clear_slides(pr)
    tasks = []
    log = []
    for i, page in enumerate(p["pages"], 1):
        no = int(page["source_slide"])
        if not 1 <= no <= len(doc.slides):
            raise ValueError("Source slide outside presentation")
        src = doc.slides[no - 1]
        s = pr.slides.add_slide(layout(pr, page["layout"]))
        reserve = set()
        claimed = set()
        skip = set(page.get("omit", []))
        slots = {x.placeholder_format.idx: x for x in s.placeholders}
        maps = page.get("map", {})
        for explicit in [*maps, *skip]:
            if (
                sum(explicit in (str(obj.shape_id), obj.name) for obj in src.shapes)
                != 1
            ):
                raise ValueError(
                    "Missing or ambiguous explicit source object: " + str(explicit)
                )
        for sh in src.shapes:
            ref = {"file": p["original"], "slide": no, "shape": sh.shape_id}
            ev.bind(f"slide-{i}-{sh.shape_id}", ref, "source object")
            if sh.name in skip or str(sh.shape_id) in skip:
                continue
            rule = maps.get(str(sh.shape_id), maps.get(sh.name, {}))
            istitle = (
                src.shapes.title is not None
                and src.shapes.title.shape_id == sh.shape_id
            )
            slot_marker = None
            if "slot" in rule or (
                istitle and s.shapes.title is not None and "rect" not in rule
            ):
                dest = slots[int(rule["slot"])] if "slot" in rule else s.shapes.title
                if dest.shape_id in claimed:
                    raise ValueError("Two objects request the same target placeholder")
                claimed.add(dest.shape_id)
                slot_marker = E.fromstring(E.tostring(dest._element.ph))
                if sh.has_text_frame and not sh.has_chart and not sh.has_table:
                    bind_theme_text(sh, dest)
                    reserve.add(dest.shape_id)
                    log.append(
                        {
                            "slide": i,
                            "source_shape": sh.shape_id,
                            "kind": "theme text",
                            "slot": dest.placeholder_format.idx,
                        }
                    )
                    continue
                box = (dest.left, dest.top, dest.width, dest.height)
            elif "rect" in rule:
                box = geometry(pr, rule["rect"])
            else:
                box = tuple(
                    round(v * b / a)
                    for v, b, a in [
                        (sh.left, pr.slide_width, doc.slide_width),
                        (sh.top, pr.slide_height, doc.slide_height),
                        (sh.width, pr.slide_width, doc.slide_width),
                        (sh.height, pr.slide_height, doc.slide_height),
                    ]
                )
            x, y, w, h = box
            if (
                min(x, y) < 0
                or min(w, h) <= 0
                or x + w > pr.slide_width + 127
                or y + h > pr.slide_height + 127
            ):
                raise ValueError(
                    "Resolve the original object's position in the target layout: "
                    + sh.name
                )
            if sh.shape_type == 13 and rule.get("fit", "contain") == "contain":
                factor = min(w / sh.width, h / sh.height)
                ww = int(sh.width * factor)
                hh = int(sh.height * factor)
                x += (w - ww) // 2
                y += (h - hh) // 2
                w, h = ww, hh
            tasks.append((s, src, sh, [int(x), int(y), int(w), int(h)], slot_marker))
            log.append(
                {
                    "slide": i,
                    "source_shape": sh.shape_id,
                    "kind": str(sh.shape_type),
                    "native_chart": sh.has_chart,
                    "native_table": sh.has_table,
                    "target_layout": s.slide_layout.name,
                    "target_box": [int(v) for v in (x, y, w, h)],
                }
            )
        for ph in list(s.placeholders):
            if ph.shape_id not in reserve and (
                not ph.has_text_frame or not ph.text.strip()
            ):
                ph._element.getparent().remove(ph._element)
        if src.has_notes_slide and src.notes_slide.notes_text_frame is not None:
            notes(s, src.notes_slide.notes_text_frame.text)
        if page.get("notes"):
            notes(s, page["notes"])
    buf = io.BytesIO()
    pr.save(buf)
    with ZipFile(buf) as zz:
        target = {n: zz.read(n) for n in zz.namelist()}
    with ZipFile(original(root, p["original"])) as zz:
        old = {n: zz.read(n) for n in zz.namelist()}
    ct = E.fromstring(target["[Content_Types].xml"])
    oct = E.fromstring(old["[Content_Types].xml"])
    copied = {}
    drawings = {}
    relationships = {}

    def copy_part(name):
        if name in copied:
            return copied[name]
        if name not in old or name.startswith(
            (
                "ppt/slides/",
                "ppt/slideMasters/",
                "ppt/slideLayouts/",
                "ppt/notesSlides/",
            )
        ):
            raise ValueError(
                "Internal slide jump or source master requires explicit destination mapping"
            )
        f, base = posixpath.split(name)
        dest = posixpath.join(f, "migrated-" + str(len(copied) + 1) + "-" + base)
        while dest in target:
            dest = posixpath.join(f, "m-" + posixpath.basename(dest))
        copied[name] = dest
        rec = next((e for e in oct if e.get("PartName") == "/" + name), None)
        ext = base.rsplit(".", 1)[-1]
        rec = (
            next((e for e in oct if e.get("Extension") == ext), None)
            if rec is None
            else rec
        )
        if rec is None:
            raise ValueError("Missing original content type " + name)
        E.SubElement(
            ct,
            "{" + ACT + "}Override",
            PartName="/" + dest,
            ContentType=rec.get("ContentType"),
        )
        target[dest] = old[name]
        if rels(name) in old:
            rr = E.fromstring(old[rels(name)])
            for rel in rr:
                if rel.get("TargetMode") != "External":
                    nn = copy_part(link(old, name, rel.get("Id")))
                    rel.set("Target", posixpath.relpath(nn, posixpath.dirname(dest)))
            target[rels(dest)] = xmlbytes(rr)
        return dest

    for s, src, sh, box, slot_marker in tasks:
        part = str(s.part.partname).lstrip("/")
        sourcepart = str(src.part.partname).lstrip("/")
        if part not in drawings:
            drawings[part] = E.fromstring(target[part])
            relationships[part] = E.fromstring(target[rels(part)])
        dst = drawings[part]
        rr = relationships[part]
        g = unique(xp(dst, "./p:cSld/p:spTree"), "target shape tree")
        obj = E.fromstring(E.tostring(sh._element))
        nv = unique(
            [v for v in obj if "nv" in E.QName(v).localname.lower()], "shape metadata"
        )
        cn = unique(xp(nv, "./p:cNvPr"), "native object metadata")
        cn.set("id", str(max([int(v) for v in xp(dst, ".//p:cNvPr/@id")] + [0]) + 1))
        for ph in xp(nv, ".//p:ph"):
            ph.getparent().remove(ph)
        if slot_marker is not None:
            unique(xp(nv, "./p:nvPr"), "target placeholder metadata").insert(
                0, slot_marker
            )
        tbl = xp(obj, ".//a:tbl")
        if tbl:
            for elems, key, total in [
                (xp(tbl[0], "./a:tblGrid/a:gridCol"), "w", box[2]),
                (xp(tbl[0], "./a:tr"), "h", box[3]),
            ]:
                original_sum = sum(int(v.get(key)) for v in elems)
                if not original_sum:
                    raise ValueError("Empty original table geometry")
                used = 0
                for i, v in enumerate(elems):
                    val = (
                        total - used
                        if i == len(elems) - 1
                        else round(int(v.get(key)) * total / original_sum)
                    )
                    v.set(key, str(val))
                    used += val
        seen = {}
        for v in obj.iter():
            for key, rid in list(v.attrib.items()):
                if not key.startswith("{" + RURI + "}"):
                    continue
                if rid not in seen:
                    sr = unique(
                        (
                            x
                            for x in E.fromstring(old[rels(sourcepart)])
                            if x.get("Id") == rid
                        ),
                        "original object relationship",
                    )
                    if sr.get("TargetMode") == "External":
                        tar = sr.get("Target")
                    else:
                        tar = posixpath.relpath(
                            copy_part(link(old, sourcepart, rid)),
                            posixpath.dirname(part),
                        )
                    j = 1
                    while any(x.get("Id") == "rId" + str(j) for x in rr):
                        j += 1
                    dr = deepcopy(sr)
                    dr.set("Id", "rId" + str(j))
                    dr.set("Target", tar)
                    rr.append(dr)
                    seen[rid] = dr.get("Id")
                v.set(key, seen[rid])
        xf = xp(obj, "./p:xfrm|./p:spPr/a:xfrm|./p:grpSpPr/a:xfrm")
        if not xf:
            parent = unique(xp(obj, "./p:spPr|./p:grpSpPr"), "shape geometry")
            elem = E.Element("{" + N["a"] + "}xfrm")
            parent.insert(0, elem)
        else:
            elem = unique(xf, "shape transform")
        for tag, attrs in (
            ("off", {"x": box[0], "y": box[1]}),
            ("ext", {"cx": box[2], "cy": box[3]}),
        ):
            q = elem.find("{" + N["a"] + "}" + tag)
            if q is None:
                q = E.SubElement(elem, "{" + N["a"] + "}" + tag)
            for key, value in attrs.items():
                q.set(key, str(value))
        extlist = g.find("{" + N["p"] + "}extLst")
        if extlist is None:
            g.append(obj)
        else:
            g.insert(g.index(extlist), obj)
    for k, v in drawings.items():
        target[k] = xmlbytes(v)
        target[rels(k)] = xmlbytes(relationships[k])
    target["[Content_Types].xml"] = xmlbytes(ct)
    with ZipFile(out, "w", ZIP_DEFLATED) as z:
        for k, v in target.items():
            z.writestr(k, v)
    pr2 = Presentation(out)
    if len(pr2.slides) != len(p["pages"]):
        raise ValueError("Missing migrated page")
    for sl in pr2.slides:
        for shape in sl.shapes:
            if shape.has_chart:
                list(shape.chart.series)
            if shape.shape_type == 13:
                shape.image.blob
    return {
        "objects": log,
        "layouts": [s.slide_layout.name for s in pr2.slides],
        "copied_relationship_parts": len(copied),
    }
