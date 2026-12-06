"""Access exact locations in the source supplied to the researcher."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from xml.etree import ElementTree
import csv
import hashlib
import json
import math


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path, data):
    Path(path).write_text(
        json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
        encoding="utf8",
    )


def file_hash(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def resolve(folder, name):
    folder = Path(folder).resolve()
    f = (folder / name).resolve()
    if not f.is_relative_to(folder) or not f.is_file():
        raise ValueError(f"Missing original inside {folder.name}: {name!r}")
    return f


def numeric(value):
    if type(value) is bool:
        raise ValueError("Boolean is not a scientific measurement")
    v = float(value)
    if not math.isfinite(v):
        raise ValueError("Expected a finite original measurement")
    return v


def text(value):
    return " ".join(str(value).split())


def exact_one(values, description):
    if len(values) != 1:
        raise ValueError(f"{description} resolved to {len(values)} items")
    return values[0]


def select(data, selector):
    if isinstance(selector, str):
        if not selector:
            return data
        if not selector.startswith("/"):
            raise ValueError("A JSON selector needs an opening slash")
        selector = [
            v.replace("~1", "/").replace("~0", "~") for v in selector.split("/")[1:]
        ]
    for key in selector:
        if isinstance(data, list):
            i = int(key)
            if not 0 <= i < len(data):
                raise ValueError("Source index exceeds the array")
            data = data[i]
        else:
            data = data[str(key)]
    return data


class Original:
    def __init__(self, input_dir):
        self.folder = Path(input_dir).resolve()
        self.facts = []
        self.hashes = {}
        self.cache = {}
        self.tables = {}

    def file(self, name):
        path = resolve(self.folder, name)
        k = path.relative_to(self.folder).as_posix()
        if k not in self.hashes:
            self.hashes[k] = file_hash(path)
        return path

    def table(self, spec):
        p = self.file(spec["file"])
        header = int(spec.get("header", 1))
        sheet = spec.get("sheet")
        key = (p, header, sheet)
        if key in self.tables:
            return self.tables[key]
        if p.suffix.lower() == ".xlsx":
            from openpyxl import load_workbook

            work = load_workbook(p, data_only=True, read_only=True)
            try:
                name = sheet or exact_one(work.sheetnames, "workbook sheet")
                raw = list(work[name].values)
            finally:
                work.close()
        else:
            with p.open(encoding="utf-8-sig", newline="") as stream:
                raw = list(
                    csv.reader(
                        stream, delimiter="\t" if p.suffix.lower() == ".tsv" else ","
                    )
                )
        if not 1 <= header <= len(raw):
            raise ValueError("Cannot locate the physical header row")
        names = [text(x) if x is not None else "" for x in raw[header - 1]]
        if not all(names) or len(set(names)) != len(names):
            raise ValueError("Column labels need to be unique")
        values = {
            i: dict(zip(names, [*r, *[None] * max(0, len(names) - len(r))]))
            for i, r in enumerate(raw[header:], header + 1)
            if any(v not in ("", None) for v in r)
        }
        self.tables[key] = values
        return values

    def at(self, target, pos):
        p = self.file(pos["file"])
        pos = dict(pos)
        if "select" in pos:
            if p not in self.cache:
                self.cache[p] = read(p)
            value = select(self.cache[p], pos["select"])
        elif "column" in pos:
            rows = self.table(pos)
            if "row" not in pos:
                spec = pos["where"]
                if not spec:
                    raise ValueError("Use a complete source row key")
                pos["row"] = exact_one(
                    [
                        i
                        for i, r in rows.items()
                        if all(
                            k in r and text(r[k]) == text(v) for k, v in spec.items()
                        )
                    ],
                    "source row key",
                )
            value = rows[int(pos["row"])][pos["column"]]
        elif "line" in pos:
            lines = p.read_text(encoding="utf-8-sig").splitlines()
            i = int(pos["line"])
            if not 1 <= i <= len(lines):
                raise ValueError("Original line unavailable")
            value = lines[i - 1]
        elif "page" in pos:
            import pymupdf

            with pymupdf.open(p) as doc:
                i = int(pos["page"])
                if not 1 <= i <= len(doc):
                    raise ValueError("Physical page unavailable")
                page = doc[i - 1]
                if "box" in pos:
                    cut = pymupdf.Rect(pos["box"])
                    if cut.is_empty or not page.rect.contains(cut):
                        raise ValueError(
                            "Select a valid physical region inside the page"
                        )
                    value = page.get_text(clip=cut)
                else:
                    value = page.get_text()
        elif "pixels" in pos:
            from PIL import Image

            with Image.open(p) as image:
                box = pos["pixels"]
                if any(type(x) is not int for x in box):
                    raise ValueError("Original pixel corners must be integers")
                x0, y0, x1, y1 = box
                if not (0 <= x0 < x1 <= image.width and 0 <= y0 < y1 <= image.height):
                    raise ValueError("Requested original pixels lie outside the image")
                value = {"size": list(image.size), "crop": box}
        elif "svg" in pos:
            item = exact_one(
                [
                    x
                    for x in ElementTree.parse(p).getroot().iter()
                    if x.get("id") == pos["svg"]
                ],
                "source SVG ID",
            )
            value = (
                item.get(pos["attribute"])
                if "attribute" in pos
                else "".join(item.itertext())
            )
        elif "slide" in pos:
            from pptx import Presentation

            deck = Presentation(p)
            i = int(pos["slide"])
            if not 1 <= i <= len(deck.slides):
                raise ValueError("Original slide unavailable")
            s = deck.slides[i - 1]
            item = s.shapes.title
            if "shape" in pos:
                item = exact_one(
                    [x for x in s.shapes if pos["shape"] in (x.name, x.shape_id)],
                    "source shape",
                )
            value = item.text if item is not None and item.has_text_frame else None
        elif pos.get("whole"):
            value = {"bytes": p.stat().st_size}
        else:
            raise ValueError(f"Provide the position of evidence for {target}")
        if "expected" in pos and text(value) != text(pos["expected"]):
            raise ValueError(f"Original content disagrees for {target}")
        if "contains" in pos and text(pos["contains"]) not in text(value):
            raise ValueError(f"Quotation was not found in the original for {target}")
        self.facts.append(
            {
                "object": target,
                "source": pos,
                "value": value if not isinstance(value, str) else value[:480],
            }
        )
        return value

    def refs(self, target, entries):
        if not entries:
            raise ValueError(f"Missing source for {target}")
        return [
            self.at(target, i)
            for i in (entries if isinstance(entries, list) else [entries])
        ]

    def cell(self, target, spec, i, column):
        source = {key: spec[key] for key in ("file", "sheet", "header") if key in spec}
        return self.at(target, {**source, "row": i, "column": column})
