"""Inspect real research inputs and keep the locations used for each visible fact."""

from decimal import Decimal, InvalidOperation
from pathlib import Path
from hashlib import sha256
import csv
import json
import math


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path, value):
    Path(path).write_text(
        json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
        encoding="utf8",
    )


def file_at(root, key):
    full = (root / key).resolve()
    if not full.is_relative_to(root.resolve()) or not full.is_file():
        raise ValueError(f"Missing original file {key}")
    return full


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def exact(value):
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError) as e:
        raise ValueError(f"An original measurement is invalid: {value}") from e
    if not d.is_finite():
        raise ValueError("An original measurement must be finite")
    return d


def n(value):
    x = float(exact(value))
    if not math.isfinite(x):
        raise ValueError("The measurement cannot be represented at the plotting scale")
    return x


def t(value):
    return " ".join(str(value).split())


class Source:
    def __init__(self, root):
        self.root = root
        self.data = {}
        self.evidence = []
        self.hashes = {}
        self.tables = {}

    def file(self, key):
        f = file_at(self.root, key)
        if key not in self.hashes:
            self.hashes[key] = digest(f)
        return f

    def table(self, where):
        p = self.file(where["file"])
        header = int(where.get("header", 1))
        sheet = where.get("sheet")
        k = (p, sheet, header)
        if header < 1:
            raise ValueError("Original table headers use 1-based row indices")
        if k in self.tables:
            return self.tables[k]
        if p.suffix.lower() == ".xlsx":
            from openpyxl import load_workbook

            b = load_workbook(p, read_only=True, data_only=True)
            try:
                s = b[sheet] if sheet else b.active
                rows = list(s.iter_rows(min_row=header, values_only=True))
            finally:
                b.close()
        else:
            with p.open(encoding="utf-8-sig", newline="") as f:
                rows = list(
                    csv.reader(f, delimiter="\t" if p.suffix.lower() == ".tsv" else ",")
                )[header - 1 :]
        if not rows:
            raise ValueError("Original table has no identified header")
        columns = [(i, t(x)) for i, x in enumerate(rows[0]) if x is not None and t(x)]
        names = [key for _, key in columns]
        if len(set(names)) != len(names) or names == [] or "" in names:
            raise ValueError("Original table headers must be distinct")
        records = {}
        for r, v in enumerate(rows[1:], header + 1):
            if any(x not in ("", None) for x in v):
                if any(x not in ("", None) for x in v[len(rows[0]) :]):
                    raise ValueError(
                        "An original data cell has no corresponding column"
                    )
                records[r] = {key: v[i] if i < len(v) else None for i, key in columns}
        self.tables[k] = records
        return records

    def get(self, label, loc):
        p = self.file(loc["file"])
        point = dict(loc)
        if "path" in loc:
            if p not in self.data:
                self.data[p] = read(p)
            v = self.data[p]
            for c in loc["path"]:
                v = v[c]
        elif "column" in loc:
            rows = self.table(loc)
            if "match" in loc:
                qs = [
                    i
                    for i, row in rows.items()
                    if loc["match"]
                    and all(
                        k in row and t(row[k]) == t(w) for k, w in loc["match"].items()
                    )
                ]
                if len(qs) != 1:
                    raise ValueError("An original row key must select one record")
                point["row"] = qs[0]
            v = rows[int(point["row"])][point["column"]]
        elif "page" in loc:
            import pymupdf

            with pymupdf.open(p) as pdf:
                i = int(loc["page"])
                if not 1 <= i <= len(pdf):
                    raise ValueError("Original PDF has no selected page")
                page = pdf[i - 1]
                if "clip" in loc:
                    b = pymupdf.Rect(list(map(n, loc["clip"])))
                    if b.is_empty or not page.rect.contains(b):
                        raise ValueError(
                            "The original PDF crop extends past its physical page"
                        )
                    v = page.get_text(clip=b)
                else:
                    v = page.get_text()
        elif "line" in loc:
            i = int(loc["line"])
            lines = p.read_text(encoding="utf-8-sig").splitlines()
            if not 1 <= i <= len(lines):
                raise ValueError("The original text occurrence is absent")
            v = lines[i - 1]
        elif loc.get("whole"):
            v = {"bytes": p.stat().st_size}
        else:
            raise ValueError(
                "Specify a physical evidence location in the supplied original"
            )
        if hasattr(v, "isoformat"):
            v = v.isoformat()
        if "is" in loc and t(v) != t(loc["is"]):
            raise ValueError("The value at this original location has changed")
        if "has" in loc and t(loc["has"]) not in t(v):
            raise ValueError("The quoted phrase is absent at its original location")
        self.evidence.append(
            {
                "element": label,
                "location": point,
                "original": v if not isinstance(v, str) else v[:600],
            }
        )
        return v

    def multiple(self, label, locators):
        if not locators:
            raise ValueError(f"No evidence for the visible claim {label}")
        return [
            self.get(label, loc)
            for loc in (locators if isinstance(locators, list) else [locators])
        ]

    def rows(self, label, spec, cols):
        selected = []
        for idx, row in self.table(spec).items():
            if all(
                k in row and t(row[k]) == t(v)
                for k, v in spec.get("subset", {}).items()
            ):
                loc = {k: spec[k] for k in ("file", "header", "sheet") if k in spec}
                selected.append(
                    (
                        idx,
                        {
                            k: self.get(label, {**loc, "row": idx, "column": col})
                            for k, col in cols.items()
                        },
                    )
                )
        if not selected:
            raise ValueError("No sourced rows matched the study selection")
        return selected

    def crop(self, name, loc):
        import pymupdf
        from PIL import Image

        self.get(name, loc)
        with pymupdf.open(self.file(loc["file"])) as pdf:
            page = pdf[int(loc["page"]) - 1]
            pix = page.get_pixmap(
                clip=pymupdf.Rect(loc["clip"]),
                matrix=pymupdf.Matrix(2.3, 2.3),
                alpha=False,
            )
            return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
