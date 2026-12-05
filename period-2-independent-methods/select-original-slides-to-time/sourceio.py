"""Read and record a fact at its physical position in an original input."""

from __future__ import annotations
import csv
import hashlib
import json
import math
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, value):
    Path(path).write_text(
        json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False, default=str)
        + "\n",
        encoding="utf-8",
    )


def sha(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def local(root, name):
    base = Path(root).resolve()
    path = (base / name).resolve()
    if not path.is_relative_to(base) or not path.is_file():
        raise ValueError(f"Missing original within input: {name}")
    return path


def norm(value):
    return " ".join(str(value).split())


def number(value):
    out = float(value)
    if not math.isfinite(out):
        raise ValueError(f"Expected a finite measurement, received {value!r}")
    return out


def pointer(data, key):
    if not key:
        return data
    if not key.startswith("/"):
        raise ValueError("Expected JSON pointer")
    for elem in key[1:].split("/"):
        token = elem.replace("~1", "/").replace("~0", "~")
        if isinstance(data, list):
            if not token.isdecimal() or str(int(token)) != token:
                raise ValueError("Invalid original JSON index")
            token = int(token)
        data = data[token]
    return data


def spreadsheet(path, sheet=None):
    if Path(path).suffix.lower() == ".xlsx":
        from openpyxl import load_workbook

        wb = load_workbook(path, read_only=True, data_only=True)
        try:
            if sheet is None and len(wb.sheetnames) != 1:
                raise ValueError("Name the original worksheet")
            return list(wb[sheet or wb.sheetnames[0]].values)
        finally:
            wb.close()
    delim = "\t" if Path(path).suffix.lower() == ".tsv" else ","
    with open(path, encoding="utf-8-sig", newline="") as stream:
        return list(csv.reader(stream, delimiter=delim))


class Sources:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.files = {}
        self.records = []
        self._json = {}
        self._tables = {}

    def path(self, file):
        path = local(self.root, file)
        rel = path.relative_to(self.root).as_posix()
        if rel not in self.files:
            self.files[rel] = sha(path)
        return path

    def table(self, spec):
        path = self.path(spec["file"])
        key = (path, spec.get("sheet"), spec.get("header", 1))
        if key not in self._tables:
            raw = spreadsheet(*key[:2])
            idx = int(key[2]) - 1
            if not 0 <= idx < len(raw):
                raise ValueError("Original table header unavailable")
            columns = [norm(x) if x is not None else "" for x in raw[idx]]
            if len(set(columns)) != len(columns) or not all(columns):
                raise ValueError("Select a header with unique column names")
            rows = {}
            for i, r in enumerate(raw[idx + 1 :], idx + 2):
                if any(c not in ("", None) for c in r):
                    rows[i] = dict(
                        zip(columns, list(r) + [None] * max(0, len(columns) - len(r)))
                    )
            self._tables[key] = rows
        return self._tables[key]

    def cell(self, target, spec, row, field):
        loc = {k: spec[k] for k in ("file", "sheet", "header") if k in spec}
        return self.take(target, {**loc, "row": row, "field": field})

    def take(self, target, addr):
        if not isinstance(addr, dict):
            raise TypeError("Provide a locator dictionary")
        path = self.path(addr["file"])
        if "pointer" in addr:
            if path not in self._json:
                self._json[path] = read_json(path)
            result = pointer(self._json[path], addr["pointer"])
        elif "field" in addr:
            rows = self.table(addr)
            if "row" not in addr:
                where = addr.get("where", {})
                if not where:
                    raise ValueError(
                        "A source row needs a physical index or unique key"
                    )
                found = [
                    i
                    for i, r in rows.items()
                    if all(k in r and norm(r[k]) == norm(v) for k, v in where.items())
                ]
                if len(found) != 1:
                    raise ValueError(f"Source row key matched {len(found)} rows")
                addr = {**addr, "row": found[0]}
            result = rows[int(addr["row"])][addr["field"]]
        elif "line" in addr:
            lines = path.read_text(encoding="utf-8-sig").splitlines()
            i = int(addr["line"])
            if not 1 <= i <= len(lines):
                raise ValueError("Original line outside the source")
            result = lines[i - 1]
        elif "svg_id" in addr:
            nodes = [
                el
                for el in ET.parse(path).getroot().iter()
                if el.get("id") == addr["svg_id"]
            ]
            if len(nodes) != 1:
                raise ValueError("Expected one original SVG object")
            node = nodes[0]
            result = (
                node.get(addr["attribute"])
                if "attribute" in addr
                else "".join(node.itertext())
            )
        elif "slide" in addr:
            from pptx import Presentation

            deck = Presentation(path)
            k = int(addr["slide"])
            if not 1 <= k <= len(deck.slides):
                raise ValueError("Source slide missing")
            slide = deck.slides[k - 1]
            shape = slide.shapes.title
            if "shape" in addr:
                selected = [
                    obj
                    for obj in slide.shapes
                    if addr["shape"] in (obj.shape_id, obj.name)
                ]
                if len(selected) != 1:
                    raise ValueError("Expected one original presentation object")
                shape = selected[0]
            result = shape.text if shape is not None and shape.has_text_frame else None
        elif "page" in addr:
            import pymupdf as fitz

            with fitz.open(path) as doc:
                k = int(addr["page"])
                if not 1 <= k <= len(doc):
                    raise ValueError("Use the original physical PDF page number")
                pg = doc[k - 1]
                if "box" in addr:
                    box = fitz.Rect(addr["box"])
                    if box.is_empty or not pg.rect.contains(box):
                        raise ValueError("Invalid original PDF crop")
                    result = pg.get_text(clip=box) or list(box)
                else:
                    result = pg.get_text()
        elif addr.get("whole") is True:
            result = {"size_bytes": path.stat().st_size}
        else:
            raise ValueError("Provide a source position")
        if "expect" in addr and norm(result) != norm(addr["expect"]):
            raise ValueError(f"Original value disagrees with {target}")
        if "quote" in addr and norm(addr["quote"]) not in norm(result):
            raise ValueError(f"Original quotation absent for {target}")
        recorded = result[:240] if isinstance(result, str) else result
        self.records.append({"target": target, "locator": addr, "value": recorded})
        return result

    def refs(self, target, locator):
        if not locator:
            raise ValueError(f"Provide original evidence for {target}")
        return [
            self.take(target, x)
            for x in (locator if isinstance(locator, list) else [locator])
        ]


def inspect(folder):
    root = Path(folder).resolve()
    entries = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        desc = {"file": p.relative_to(root).as_posix(), "bytes": p.stat().st_size}
        if p.suffix.lower() in (".csv", ".tsv"):
            with p.open(encoding="utf-8-sig", newline="") as f:
                delim = "\t" if p.suffix.lower() == ".tsv" else ","
                from itertools import islice

                desc["first_rows"] = list(islice(csv.reader(f, delimiter=delim), 4))
        elif p.suffix.lower() in (".md", ".txt"):
            desc["excerpt"] = p.read_text(encoding="utf-8-sig")[:1600]
        elif p.suffix.lower() in (".pptx", ".xlsx"):
            with ZipFile(p) as z:
                paths = z.namelist()
            desc["xml_parts"] = [
                a for a in paths if a.endswith(".xml") and "/_rels/" not in a
            ][:35]
        elif p.suffix.lower() == ".svg":
            desc["object_ids"] = [
                a.get("id") for a in ET.parse(p).getroot().iter() if a.get("id")
            ][:100]
        entries.append(desc)
    return entries
