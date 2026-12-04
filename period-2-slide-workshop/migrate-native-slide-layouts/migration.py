"""Bind an original editable deck to the target's actual layouts and rescale its original slide objects."""

from copy import deepcopy
from collections import deque
import numbers
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER
from core import *


class ImportParts:
    def __init__(self, source, target):
        self.s = source
        self.w = target
        self.map = {}
        self.ct = target.xml("[Content_Types].xml")
        self.orig = source.xml("[Content_Types].xml")
        self.reserved = set(target.parts)

    def allocate(self, p):
        if p not in self.reserved:
            self.reserved.add(p)
            return p
        directory, name = posixpath.split(p)
        stem, ext = posixpath.splitext(name)
        base = re.sub(r"\d+$", "", stem)
        i = 1
        while posixpath.join(directory, base + str(i) + ext) in self.reserved:
            i += 1
        used = posixpath.join(directory, base + str(i) + ext)
        self.reserved.add(used)
        return used

    def copy(self, p):
        if p in self.map:
            return self.map[p]
        dst = self.allocate(p)
        self.map[p] = dst
        self.w.parts[dst] = self.s.parts[p]
        content_type = next(
            (
                x.get("ContentType")
                for x in self.orig.findall(tag("ct:Override"))
                if x.get("PartName") == "/" + p
            ),
            None,
        )
        if content_type is None:
            ext = posixpath.splitext(p)[1][1:]
            content_type = single(
                [
                    x.get("ContentType")
                    for x in self.orig.findall(tag("ct:Default"))
                    if x.get("Extension") == ext
                ],
                "source content type",
            )
        if not any(
            x.get("PartName") == "/" + dst and x.get("ContentType") == content_type
            for x in self.ct.findall(tag("ct:Override"))
        ):
            E.SubElement(self.ct, tag("ct:Override"), PartName="/" + dst, ContentType=content_type)
        rs = self.s.connections(p)
        for r in rs:
            if r.get("TargetMode") == "External":
                continue
            old = resolve(p, r.get("Target"))
            child = self.copy(old)
            r.set("Target", relative(dst, child))
        if len(rs):
            self.w.set(rels(dst), rs)
        return dst


def pht(s):
    return getxml(s, "./*/p:nvPr/p:ph")


def layout_index(pkg):
    out = {}
    p = pkg.primary()
    for i, m in enumerate(getxml(pkg.xml(p), "./p:sldMasterIdLst/p:sldMasterId")):
        mp = pkg.dest(p, m.get(tag("r:id")))
        mt = pkg.xml(mp)
        for j, l in enumerate(getxml(mt, "./p:sldLayoutIdLst/p:sldLayoutId")):
            lp = pkg.dest(mp, l.get(tag("r:id")))
            out[(i, j)] = (mp, lp, pkg.xml(lp).find(tag("p:cSld")).get("name"))
    return out


def unique_rel(rs):
    used = {r.get("Id") for r in rs}
    i = 1
    while "rId" + str(i) in used:
        i += 1
    return "rId" + str(i)


def xform(s):
    return getxml(s, "./p:spPr/a:xfrm|./p:xfrm|./p:grpSpPr/a:xfrm")


def active_frame(ph):
    vals = tuple(getattr(ph, z) for z in ("left", "top", "width", "height"))
    if any(v is None for v in vals) or min(vals[2:]) <= 0:
        raise ValueError("Target placeholder has no resolved geometry.")
    return vals


def ptbox(vals):
    if len(vals) != 4 or any(not math.isfinite(float(x)) for x in vals) or min(vals[2:]) <= 0:
        raise ValueError("Use [left,top,width,height] in points with positive dimensions.")
    return tuple(round(float(v) * 12700) for v in vals)


def remap(s, rect, factor, ox, oy):
    trans = single(xform(s), "direct editable content transform")
    off = trans.find(tag("a:off"))
    ext = trans.find(tag("a:ext"))
    if off is None or ext is None:
        raise ValueError("Shape lacks a resolved frame; map its placeholder explicitly.")
    box = [int(off.get(k)) for k in ("x", "y")] + [int(ext.get(k)) for k in ("cx", "cy")]
    a, b, w, h = rect
    dx = round(ox + (box[0] - a) * factor)
    dy = round(oy + (box[1] - b) * factor)
    for node, key, v in (
        (off, "x", dx),
        (off, "y", dy),
        (ext, "cx", round(box[2] * factor)),
        (ext, "cy", round(box[3] * factor)),
    ):
        node.set(key, str(v))
    # PowerPoint stores both the table shape bounds and its native row/column sizes.
    for col in getxml(s, ".//a:tbl/a:tblGrid/a:gridCol"):
        col.set("w", str(round(int(col.get("w")) * factor)))
    for row in getxml(s, ".//a:tbl/a:tr"):
        row.set("h", str(round(int(row.get("h")) * factor)))
    return box, [dx, dy, round(box[2] * factor), round(box[3] * factor)]


def title_style(s):
    body = s.find(tag("p:txBody"))
    if body is None:
        return
    # Paragraph runs keep their emphasis, superscripts, fields and hyperlinks.
    for st in getxml(body, "./a:bodyPr|./a:lstStyle"):
        st.clear()
    for sty in getxml(s, "./p:style"):
        s.remove(sty)
    for pr in getxml(s, "./p:nvSpPr/p:cNvSpPr"):
        pr.attrib.pop("txBox", None)
    for par in getxml(body, "./a:p/a:pPr"):
        for k in ("algn", "marL", "marR", "indent", "fontAlgn", "defTabSz"):
            par.attrib.pop(k, None)
    for r in getxml(
        body, "./a:p/a:r/a:rPr|./a:p/a:fld/a:rPr|./a:p/a:pPr/a:defRPr|./a:p/a:endParaRPr"
    ):
        for key in ("sz", "cap", "spc", "kern"):
            r.attrib.pop(key, None)
        for child in list(r):
            if E.QName(child).localname in (
                "solidFill",
                "gradFill",
                "noFill",
                "pattFill",
                "latin",
                "ea",
                "cs",
            ):
                r.remove(child)


def place_filled(s, frame, original_shape):
    transforms = xform(s)
    if not transforms and s.tag == tag("p:pic"):
        # A filled picture may inherit all of its bounds from its source layout.
        sx, sy, sw, sh = active_frame(original_shape)
        transform = E.Element(tag("a:xfrm"))
        E.SubElement(transform, tag("a:off"), x=str(sx), y=str(sy))
        E.SubElement(transform, tag("a:ext"), cx=str(sw), cy=str(sh))
        s.find(tag("p:spPr")).insert(0, transform)
    else:
        transform = single(transforms, "filled placeholder transform")
    off = transform.find(tag("a:off"))
    ext = transform.find(tag("a:ext"))
    if off is None or ext is None:
        raise ValueError("Filled placeholder has no original dimensions.")
    x, y, w, h = frame
    ow, oh = int(ext.get("cx")), int(ext.get("cy"))
    if min(ow, oh) <= 0:
        raise ValueError("Invalid original filled placeholder extent.")
    if s.tag == tag("p:pic"):
        k = min(w / ow, h / oh)
        nw, nh = round(ow * k), round(oh * k)
        x += round((w - nw) / 2)
        y += round((h - nh) / 2)
        w, h = nw, nh
    for v, k, z in ((off, "x", x), (off, "y", y), (ext, "cx", w), (ext, "cy", h)):
        v.set(k, str(z))
    for v in getxml(s, ".//a:tbl/a:tblGrid/a:gridCol"):
        v.set("w", str(round(int(v.get("w")) * w / ow)))
    for v in getxml(s, ".//a:tbl/a:tr"):
        v.set("h", str(round(int(v.get("h")) * h / oh)))
    return [x, y, w, h]


def bindings(root, plan, out):
    src = original(root, plan["deck"])
    tpl = original(root, plan["template"])
    a = Package(src)
    b = Package(tpl)
    target = Presentation(tpl)
    original_slides = Presentation(src).slides
    ap = a.primary()
    bp = b.primary()
    px = a.xml(ap)
    tx = b.xml(bp)
    presrels = a.connections(ap)
    parts = a.slides()
    layouts = layout_index(b)
    if len(parts) != len(plan["pages"]):
        raise ValueError("Supply a target layout for every original slide.")
    pa = px.find(tag("p:sldMasterIdLst"))
    for v in list(pa):
        pa.remove(v)
    for v in list(presrels):
        if relkind(v) == "slideMaster":
            presrels.remove(v)
    importer = ImportParts(b, a)
    maps = {}
    for m in getxml(tx, "./p:sldMasterIdLst/p:sldMasterId"):
        sm = b.dest(bp, m.get(tag("r:id")))
        dm = importer.copy(sm)
        rid = unique_rel(presrels)
        E.SubElement(
            presrels,
            tag("rel:Relationship"),
            Id=rid,
            Type=NS["r"] + "/slideMaster",
            Target=relative(ap, dm),
        )
        copy = deepcopy(m)
        copy.set(tag("r:id"), rid)
        pa.append(copy)
        maps[sm] = dm
    srcsize = a.size()
    dstsize = b.size()
    sz = px.find(tag("p:sldSz"))
    targetsz = tx.find(tag("p:sldSz"))
    sz.attrib.clear()
    sz.attrib.update(targetsz.attrib)
    a.set(ap, px)
    a.set(rels(ap), presrels)
    a.set("[Content_Types].xml", importer.ct)
    record = []
    proof = []
    for i, (pp, p) in enumerate(zip(parts, plan["pages"]), 1):
        spec = p["layout"]
        index = (
            tuple(spec)
            if isinstance(spec, list)
            else single(
                [k for k, x in layouts.items() if x[2] == spec], "target layout " + str(spec)
            )
        )
        mp, lp, layout_name = layouts[index]
        template_layout = target.slide_masters[index[0]].slide_layouts[index[1]]
        layout_tree = b.xml(lp)
        all_ph = {int(z.get("idx", "0")): z for z in getxml(layout_tree, ".//p:ph")}
        ss = a.xml(pp)
        slots = p.get("placeholder_map", {})
        objects = []
        old_refs = []
        rs = a.connections(pp)
        r = single([r for r in rs if relkind(r) == "slideLayout"], "original slide layout")
        old_layout = resolve(pp, r.get("Target"))
        r.set("Target", relative(pp, importer.map[lp]))
        a.set(rels(pp), rs)
        if p.get("use_template_background", True):
            bgn = ss.find(tag("p:cSld")).find(tag("p:bg"))
            if bgn is not None:
                bgn.getparent().remove(bgn)
            ss.attrib.pop("showMasterSp", None)
        before = ptbox(p["source_frame_pt"]) if "source_frame_pt" in p else (0, 0, *srcsize)
        if "target_slot" in p:
            f = single(
                [
                    x
                    for x in template_layout.placeholders
                    if x.placeholder_format.idx == p["target_slot"]
                ],
                "target content placeholder",
            )
            after = active_frame(f)
        else:
            after = ptbox(p["target_frame_pt"]) if "target_frame_pt" in p else (0, 0, *dstsize)
        sx, sy, sw, sh = before
        dx, dy, dw, dh = after
        k = min(dw / sw, dh / sh)
        if "max_content_scale" in p:
            cap = float(p["max_content_scale"])
            if not math.isfinite(cap) or cap <= 0:
                raise ValueError("Positive finite maximum scale required.")
            k = min(cap, k)
        ox = dx + (dw - sw * k) / 2
        oy = dy + (dh - sh * k) / 2
        for sob in a.shapes(ss):
            id = prop(sob).get("id")
            ph = pht(sob)
            if id in slots:
                dest = int(slots[id])
                if dest not in all_ph:
                    raise ValueError("Target placeholder index absent from the specified layout.")
                if not ph:
                    if E.QName(sob).localname != "sp":
                        raise ValueError("Only a native text shape can gain a text placeholder.")
                    nv = single(getxml(sob, "./p:nvSpPr/p:nvPr"), "native text holder")
                    ph = [E.SubElement(nv, tag("p:ph"))]
                ph[0].attrib.clear()
                ph[0].attrib.update(all_ph[dest].attrib)
                mapped = {"shape_id": int(id), "target_placeholder": dest}
                if sob.tag in (tag("p:graphicFrame"), tag("p:pic")):
                    target_ph = single(
                        [
                            v
                            for v in template_layout.placeholders
                            if v.placeholder_format.idx == dest
                        ],
                        "mapped layout slot",
                    )
                    original_shape = single(
                        [v for v in original_slides[i - 1].shapes if v.shape_id == int(id)],
                        "original filled placeholder",
                    )
                    mapped["after"] = place_filled(sob, active_frame(target_ph), original_shape)
                else:
                    for old in xform(sob):
                        old.getparent().remove(old)
                    if p.get("inherit_mapped_type", True):
                        title_style(sob)
                    scientific_case(sob)
                objects.append(mapped)
            elif ph:
                raise ValueError(
                    "Map each inherited original placeholder explicitly, including footer or page number: "
                    + id
                )
            else:
                old, new = remap(sob, before, k, ox, oy)
                if (
                    new[0] < -12700
                    or new[1] < -12700
                    or new[0] + new[2] > dstsize[0] + 12700
                    or new[1] + new[3] > dstsize[1] + 12700
                ):
                    raise ValueError("Content overflows the target canvas: " + id)
                if p.get("fit_content_to_frame", True) and (
                    new[0] < dx - 12700
                    or new[1] < dy - 12700
                    or new[0] + new[2] > dx + dw + 12700
                    or new[1] + new[3] > dy + dh + 12700
                ):
                    raise ValueError(
                        "The original content extends beyond the declared frame: " + id
                    )
                if p.get("scale_explicit_text", False) and k != 1:
                    for el in getxml(sob, ".//a:rPr[@sz]|.//a:defRPr[@sz]|.//a:endParaRPr[@sz]"):
                        el.set("sz", str(max(100, round(int(el.get("sz")) * k))))
                objects.append({"shape_id": int(id), "before": old, "after": new})
            if id in p.get("evidence", {}):
                _, q = source(root, p["evidence"][id])
                q.update(slide=i, target_shape=int(id))
                proof.append(q)
        if set(slots) - {str(q["shape_id"]) for q in objects}:
            raise ValueError("A required original shape is absent.")
        if "source" in p:
            _, q = source(root, p["source"])
            q.update(slide=i, role="content")
            proof.append(q)
        record.append(
            {
                "slide": i,
                "old_layout": old_layout,
                "target_layout": layout_name,
                "target_part": importer.map[lp],
                "target_master": maps[mp],
                "uniform_scale": k,
                "target_frame": after,
                "objects": objects,
            }
        )
        a.set(pp, ss)
    a.save(out / "presentation.pptx")
    writej(
        out / "layout-map.json",
        {
            "sources": {"deck": H(src.read_bytes()), "template": H(tpl.read_bytes())},
            "original_size": srcsize,
            "target_size": dstsize,
            "pages": record,
        },
    )
    return proof
