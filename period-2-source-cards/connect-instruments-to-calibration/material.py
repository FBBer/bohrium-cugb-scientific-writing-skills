"""Physical source locations, including row keys that survive spreadsheet sorting."""

from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from zipfile import ZipFile
import csv, json, math, re
from lxml import etree as ET


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf8",
    )


def h(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def norm(value):
    return " ".join(str(value).replace("\u00ad", "").split())


def source_path(root, name):
    root = Path(root).resolve()
    p = (root / name).resolve()
    if not p.is_relative_to(root) or not p.is_file():
        raise ValueError("Original missing: " + str(name))
    return p


def one(rows, why):
    if len(rows) != 1:
        raise ValueError(f"{why} matched {len(rows)} objects")
    return rows[0]


def xdoc(p):
    return ET.parse(str(p), ET.XMLParser(no_network=True, resolve_entities=False))


def books(p):
    from openpyxl import load_workbook

    w = load_workbook(p, read_only=True, data_only=True)
    try:
        return w.sheetnames
    finally:
        w.close()


def sheet(p, tab=None, header=1):
    if p.suffix.lower() == ".xlsx":
        from openpyxl import load_workbook

        w = load_workbook(p, read_only=True, data_only=True)
        try:
            raw = [list(x) for x in w[tab or one(w.sheetnames, "worksheet")].values]
        finally:
            w.close()
    else:
        with p.open(encoding="utf-8-sig", newline="") as f:
            raw = list(
                csv.reader(f, delimiter="\t" if p.suffix.lower() == ".tsv" else ",")
            )
    header = int(header)
    if not 0 < header <= len(raw):
        raise ValueError("Invalid physical header row")
    names = [str(x).strip() if x is not None else "" for x in raw[header - 1]]
    if not all(names) or len(set(names)) != len(names):
        raise ValueError("Select an unambiguous table header first")
    return [
        (i, dict(zip(names, vals + [None] * max(0, len(names) - len(vals)))))
        for i, vals in enumerate(raw[header:], header + 1)
        if any(v not in (None, "") for v in vals)
    ]


def pdfblocks(page):
    return [
        b
        for b in page.get_text("blocks", sort=True)
        if len(b) > 6 and not b[6] and str(b[4]).strip()
    ]


def ptr(v, p):
    if not p:
        return v
    if not p.startswith("/"):
        raise ValueError("Use an RFC 6901 pointer")
    for s in p[1:].split("/"):
        k = s.replace("~1", "/").replace("~0", "~")
        if isinstance(v, list):
            if not re.fullmatch(r"0|[1-9][0-9]*", k):
                raise ValueError("Invalid source array index: " + k)
            v = v[int(k)]
        else:
            v = v[k]
    return v


def finite(x):
    f = float(x)
    if not math.isfinite(f):
        raise ValueError("Nonfinite numeric value")
    return f


def index(root):
    from pptx import Presentation
    import pymupdf

    data = []
    for f in sorted(Path(root).rglob("*")):
        if not f.is_file():
            continue
        item = {"file": f.relative_to(root).as_posix(), "sha256": h(f)}
        suffix = f.suffix.lower()
        if suffix in (".csv", ".tsv", ".xlsx"):
            tabs = books(f) if suffix == ".xlsx" else [None]
            item["tables"] = []
            for s in tabs:
                try:
                    r = sheet(f, s)
                    item["tables"].append(
                        {"sheet": s, "data_rows": len(r), "sample": r[:5]}
                    )
                except ValueError as e:
                    item["tables"].append({"sheet": s, "inspect_header": str(e)})
        elif suffix == ".pdf":
            with pymupdf.open(f) as d:
                item["pages"] = [
                    {
                        "page": i,
                        "size": list(p.rect),
                        "blocks": [
                            [j, list(z[:4]), norm(z[4])[:180]]
                            for j, z in enumerate(pdfblocks(p), 1)
                        ],
                    }
                    for i, p in enumerate(d, 1)
                ]
        elif suffix == ".pptx":
            d = Presentation(f)
            item["layout"] = [
                {
                    "master": mi,
                    "index": li,
                    "name": l.name,
                    "slots": [
                        (v.placeholder_format.idx, v.name) for v in l.placeholders
                    ],
                }
                for mi, m in enumerate(d.slide_masters)
                for li, l in enumerate(m.slide_layouts)
            ]
            item["slides"] = [
                {
                    "slide": i,
                    "title": s.shapes.title.text
                    if s.shapes.title is not None
                    else None,
                    "objects": [
                        (v.shape_id, v.name, v.text[:100] if v.has_text_frame else "")
                        for v in s.shapes
                    ],
                }
                for i, s in enumerate(d.slides, 1)
            ]
        elif suffix == ".svg":
            x = xdoc(f)
            item["objects"] = [
                (a.get("id"), ET.QName(a).localname, norm("".join(a.itertext()))[:60])
                for a in x.xpath("//*[@id]")
            ][:500]
        elif suffix in (".md", ".txt"):
            item["text"] = [
                [i, v[:150]]
                for i, v in enumerate(f.read_text().splitlines(), 1)
                if v.strip()
            ][:100]
        elif suffix == ".json":
            v = load(f)
            item["shape"] = list(v)[:70] if isinstance(v, dict) else type(v).__name__
        data.append(item)
    return data


class Ledger:
    def __init__(self, root):
        self.root = Path(root)
        self.log = []
        self.tables = {}
        self.hashes = {}

    def table(self, spec):
        f = source_path(self.root, spec["file"])
        key = (f, spec.get("sheet"), int(spec.get("header", 1)))
        if key not in self.tables:
            self.tables[key] = sheet(*key)
        return self.tables[key]

    def take(self, target, key, role="evidence"):
        f = source_path(self.root, key["file"])
        r = dict(key)
        v = None
        if f not in self.hashes:
            self.hashes[f] = h(f)
        if "pointer" in key:
            v = ptr(load(f), key["pointer"])
        elif "column" in key:
            rows = self.table(key)
            if "row" in key:
                ri, row = one(
                    [a for a in rows if a[0] == key["row"]], "physical table row"
                )
            else:
                wh = key["where"]
                if not wh:
                    raise ValueError("Provide a real row key")
                ri, row = one(
                    [
                        a
                        for a in rows
                        if all(
                            k in a[1] and norm(a[1][k]) == norm(val)
                            for k, val in wh.items()
                        )
                    ],
                    "original table key",
                )
            v = row[key["column"]]
            r["row"] = ri
        elif "line" in key:
            lines = f.read_text(encoding="utf-8-sig").splitlines()
            i = int(key["line"])
            if not 1 <= i <= len(lines):
                raise ValueError("Physical source line missing")
            v = lines[i - 1]
        elif "page" in key:
            import pymupdf

            with pymupdf.open(f) as d:
                i = int(key["page"])
                if not 1 <= i <= len(d):
                    raise ValueError("Physical PDF page missing")
                pg = d[i - 1]
                if "box" in key:
                    clip = pymupdf.Rect(key["box"])
                    if clip.is_empty or not pg.rect.contains(clip):
                        raise ValueError("PDF crop outside original page")
                    v = norm(pg.get_text(clip=clip)) or {"crop": list(clip)}
                elif "block" in key:
                    blocks = pdfblocks(pg)
                    j = int(key["block"])
                    if not 1 <= j <= len(blocks):
                        raise ValueError("Text block missing")
                    r["box"] = list(blocks[j - 1][:4])
                    v = norm(blocks[j - 1][4])
                else:
                    v = norm(pg.get_text())
        elif "pixels" in key:
            from PIL import Image

            with Image.open(f) as image:
                x, y, u, b = key["pixels"]
                if not 0 <= x < u <= image.width or not 0 <= y < b <= image.height:
                    raise ValueError("Image crop outside source")
                v = {"original_size": list(image.size), "box": [x, y, u, b]}
        elif "svg" in key:
            a = one(xdoc(f).xpath("//*[@id=$k]", k=str(key["svg"])), "original SVG ID")
            v = norm("".join(a.itertext())) or ET.QName(a).localname
        elif "slide" in key:
            from pptx import Presentation

            d = Presentation(f)
            i = int(key["slide"])
            if not 1 <= i <= len(d.slides):
                raise ValueError("Original slide missing")
            s = d.slides[i - 1]
            v = s.slide_layout.name
            if "shape" in key:
                sh = one(
                    [
                        a
                        for a in s.shapes
                        if str(a.shape_id) == str(key["shape"])
                        or a.name == key["shape"]
                    ],
                    "original presentation object",
                )
                v = sh.text if sh.has_text_frame else sh.name
        elif key.get("whole"):
            v = {"bytes": f.stat().st_size}
        else:
            raise ValueError("Provide an original material locator")
        if "expect" in key and norm(key["expect"]) != norm(v):
            raise ValueError("Original disagrees at " + str(target))
        if key.get("quote") and norm(key["quote"]) not in norm(v):
            raise ValueError("Original quotation missing for " + str(target))
        r.update(
            {
                "target": target,
                "role": role,
                "sha256": self.hashes[f],
                "observed": v if not isinstance(v, str) else v[:320],
            }
        )
        self.log.append(r)
        return v

    def refs(self, target, refs, role="evidence"):
        a = refs if isinstance(refs, list) else [refs]
        if not a:
            raise ValueError("Missing source for " + target)
        return [self.take(target, r, role) for r in a]

    def cell(self, key, spec, row, col):
        return self.take(
            key,
            {
                **{k: spec[k] for k in ("file", "sheet", "header") if k in spec},
                "row": row,
                "column": col,
            },
            "source measurement",
        )
