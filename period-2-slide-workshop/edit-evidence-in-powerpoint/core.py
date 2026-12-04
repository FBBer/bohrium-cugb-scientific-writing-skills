"""Source locations and relationship-aware access to original PowerPoint packages."""

from pathlib import Path, PurePosixPath
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as E
import csv, hashlib, json, math, posixpath, re

NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
}


def tag(n):
    a, b = n.split(":")
    return "{" + NS[a] + "}" + b


def getxml(node, path):
    return node.xpath(path, namespaces=NS)


def single(items, what):
    if len(items) != 1:
        raise ValueError(f"{what} must identify one original object, found {len(items)}.")
    return items[0]


def enc(node):
    return E.tostring(node, xml_declaration=True, standalone=True, encoding="UTF-8")


def H(data):
    return hashlib.sha256(data).hexdigest()


def readj(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def writej(path, val):
    Path(path).write_text(
        json.dumps(val, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf8"
    )


def original(root, name):
    root = Path(root).resolve()
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError("Source file unavailable: " + str(name))
    return path


def rels(part):
    loc, name = posixpath.split(part)
    return posixpath.join(loc, "_rels", name + ".rels") if part else "_rels/.rels"


def resolve(part, target):
    return posixpath.normpath(
        target.lstrip("/")
        if target.startswith("/")
        else posixpath.join(posixpath.dirname(part), target)
    )


def relative(part, target):
    return posixpath.relpath(target, posixpath.dirname(part) or ".")


def relkind(r):
    return r.get("Type", "").rsplit("/", 1)[-1]


def linkmap(tree):
    return {r.get("Id"): r for r in tree}


class Package:
    def __init__(self, path):
        with ZipFile(path) as z:
            self.parts = {p: z.read(p) for p in z.namelist() if not p.endswith("/")}

    def xml(self, n):
        if n not in self.parts:
            raise ValueError("Original package part is missing: " + n)
        return E.fromstring(self.parts[n], E.XMLParser(resolve_entities=False, no_network=True))

    def set(self, n, x):
        self.parts[n] = enc(x)

    def connections(self, n):
        q = rels(n)
        return (
            self.xml(q)
            if q in self.parts
            else E.Element(tag("rel:Relationships"), nsmap={None: NS["rel"]})
        )

    def dest(self, part, relationship):
        r = linkmap(self.connections(part)).get(relationship)
        if r is None or r.get("TargetMode") == "External":
            raise ValueError("Expected a local document relationship.")
        return resolve(part, r.get("Target"))

    def primary(self, kind="officeDocument"):
        e = single([q for q in self.connections("") if relkind(q) == kind], kind)
        return resolve("", e.get("Target"))

    def slides(self):
        p = self.primary()
        return [
            self.dest(p, r.get(tag("r:id")))
            for r in getxml(self.xml(p), "/p:presentation/p:sldIdLst/p:sldId")
        ]

    def save(self, path):
        with ZipFile(path, "w", ZIP_DEFLATED) as z:
            for n, data in self.parts.items():
                z.writestr(n, data)

    def size(self):
        sz = self.xml(self.primary()).find(tag("p:sldSz"))
        return int(sz.get("cx")), int(sz.get("cy"))

    def shapes(self, pg):
        return [
            s
            for s in getxml(pg, "./p:cSld/p:spTree/*")
            if E.QName(s).localname in ("sp", "graphicFrame", "pic", "cxnSp", "grpSp")
        ]


def prop(s):
    return single(getxml(s, "./*/p:cNvPr"), "Shape identity")


def shape(pkg, slide, id):
    return single(
        [s for s in pkg.shapes(slide) if prop(s).get("id") == str(id)], "Shape " + str(id)
    )


def squash(s):
    return " ".join(str(s).replace("\u00ad", "").split())


def scientific_case(element):
    """Give case-sensitive symbols their original visual spelling inside an all-capitals heading."""
    from copy import deepcopy

    token = re.compile(
        r"(?<![A-Za-z])(?:mm|cm|km|nm|μm|µm|mL|kPa|MPa|Pa|mV|mA|mM|pH|kHz|Hz|mg|kg|ms)(?![A-Za-z])"
    )
    runs = element.xpath('.//*[local-name()="r" and namespace-uri()="' + NS["a"] + '"]')
    for r in runs:
        t = r.find(tag("a:t"))
        if t is None or not t.text:
            continue
        parts = []
        offset = 0
        for m in token.finditer(t.text):
            if m.start() > offset:
                parts.append((t.text[offset : m.start()], False))
            parts.append((m.group(), True))
            offset = m.end()
        if not parts:
            continue
        if offset < len(t.text):
            parts.append((t.text[offset:], False))
        parent = r.getparent()
        index = parent.index(r)
        for j, (txt, protect) in enumerate(parts):
            new = deepcopy(r)
            new.find(tag("a:t")).text = txt
            if protect:
                pr = new.find(tag("a:rPr"))
                if pr is None:
                    pr = E.Element(tag("a:rPr"))
                    new.insert(0, pr)
                pr.set("cap", "none")
            parent.insert(index + j, new)
        parent.remove(r)


def source(root, ref):
    import pymupdf

    p = original(root, ref["file"])
    record = {"file": ref["file"], "sha256": H(p.read_bytes())}
    if "page" in ref:
        with pymupdf.open(p) as doc:
            page = int(ref["page"])
            assert_page = 1 <= page <= len(doc)
            if not assert_page:
                raise ValueError("The source page is outside the paper.")
            pg = doc[page - 1]
            blocks = [b for b in pg.get_text("blocks") if b[6] == 0]
            if "block" in ref:
                ix = int(ref["block"])
                if not 1 <= ix <= len(blocks):
                    raise ValueError("Original PDF block absent.")
                value = blocks[ix - 1][4]
                record["block"] = ix
                record["bbox"] = list(blocks[ix - 1][:4])
            else:
                value = pg.get_text()
            record["page"] = page
    elif "cell" in ref:
        from openpyxl import load_workbook

        wb = load_workbook(p, data_only=True, read_only=True)
        try:
            sh = ref.get("sheet")
            if not sh and len(wb.sheetnames) != 1:
                raise ValueError("Name the original worksheet.")
            sh = sh or wb.sheetnames[0]
            value = wb[sh][ref["cell"]].value
            record.update(sheet=sh, cell=ref["cell"])
        finally:
            wb.close()
    elif "row" in ref:
        with p.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f, delimiter="\t" if p.suffix.lower() == ".tsv" else ","))
        n = int(ref["row"])
        h = int(ref.get("header", 1))
        key = ref["field"]
        if not 1 <= h < n <= len(rows) or rows[h - 1].count(key) != 1:
            raise ValueError("CSV row or field cannot be located.")
        value = rows[n - 1][rows[h - 1].index(key)]
        record.update(row=n, field=key, header=h)
    elif "line" in ref:
        lines = p.read_text(encoding="utf-8-sig").splitlines()
        n = int(ref["line"])
        if not 1 <= n <= len(lines):
            raise ValueError("Source line outside original.")
        value = lines[n - 1]
        record["line"] = n
    elif "slide" in ref:
        pack = Package(p)
        idx = int(ref["slide"])
        parts = pack.slides()
        if not 1 <= idx <= len(parts):
            raise ValueError("Source slide outside original.")
        part = parts[idx - 1]
        pg = pack.xml(part)
        elem = shape(pack, pg, ref["shape_id"]) if "shape_id" in ref else pg
        value = " ".join(getxml(elem, ".//a:t/text()"))
        record["slide"] = idx
        if "shape_id" in ref:
            record["shape_id"] = ref["shape_id"]
    else:
        raise ValueError("Choose a physical source page, text line, table field or slide.")
    if value is None or not squash(value):
        raise ValueError("The selected source is empty.")
    if "quote" in ref:
        if squash(ref["quote"]) not in squash(value):
            raise ValueError("Quotation absent from selected source location.")
        record["quote"] = ref["quote"]
    return value, record


def inventory(root):
    import pymupdf
    from pptx import Presentation

    root = Path(root)
    output = []
    for f in sorted(p for p in root.rglob("*") if p.is_file()):
        item = {"file": f.relative_to(root).as_posix(), "sha256": H(f.read_bytes())}
        if f.suffix.lower() == ".pdf":
            with pymupdf.open(f) as doc:
                item["pages"] = [
                    {
                        "page": j,
                        "size": list(pg.rect),
                        "blocks": [
                            {"block": i, "xy": list(b[:4]), "sample": squash(b[4])[:168]}
                            for i, b in enumerate(
                                [b for b in pg.get_text("blocks") if b[6] == 0], 1
                            )
                        ],
                    }
                    for j, pg in enumerate(doc, 1)
                ]
        elif f.suffix.lower() in (".pptx", ".potx"):
            pkg = Package(f)
            item["size_emu"] = pkg.size()
            item["slides"] = []
            for j, part in enumerate(pkg.slides(), 1):
                pg = pkg.xml(part)
                rows = []
                for q in pkg.shapes(pg):
                    c = prop(q)
                    rows.append(
                        {
                            "id": int(c.get("id")),
                            "name": c.get("name"),
                            "type": E.QName(q).localname,
                            "text": squash(" ".join(getxml(q, ".//a:t/text()")))[:130],
                        }
                    )
                item["slides"].append({"slide": j, "objects": rows})
            master = pkg.primary()
            lst = []
            for mi, m in enumerate(getxml(pkg.xml(master), "./p:sldMasterIdLst/p:sldMasterId")):
                mp = pkg.dest(master, m.get(tag("r:id")))
                mt = pkg.xml(mp)
                for li, lr in enumerate(getxml(mt, "./p:sldLayoutIdLst/p:sldLayoutId")):
                    lp = pkg.dest(mp, lr.get(tag("r:id")))
                    lt = pkg.xml(lp)
                    ph = [
                        {"type": q.get("type", "obj"), "idx": int(q.get("idx", 0))}
                        for q in getxml(lt, ".//p:ph")
                    ]
                    lst.append(
                        {
                            "master": mi,
                            "index": li,
                            "name": lt.find(tag("p:cSld")).get("name"),
                            "placeholders": ph,
                        }
                    )
            item["layouts"] = lst
        elif f.suffix.lower() == ".xlsx":
            from openpyxl import load_workbook

            w = load_workbook(f, read_only=True)
            item["sheets"] = w.sheetnames
            w.close()
        output.append(item)
    return output
