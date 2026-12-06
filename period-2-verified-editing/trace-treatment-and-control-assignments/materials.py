"""Read a research case's physical inputs and retain exact evidence locations."""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from pathlib import Path
import csv
import json


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def dump(path, value):
    Path(path).write_text(
        json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
        encoding="utf8",
    )


def digest(file):
    with Path(file).open("rb") as stream:
        h = sha256()
        for block in iter(lambda: stream.read(2**20), b""):
            h.update(block)
    return h.hexdigest()


def actual_file(folder, name):
    base = Path(folder).resolve()
    path = (base / name).resolve()
    if not path.is_relative_to(base) or not path.is_file():
        raise ValueError(f"Original file missing inside {base.name}: {name}")
    return path


def decimal(value):
    if isinstance(value, bool):
        raise ValueError("A Boolean is not a reported numeric value")
    try:
        x = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Invalid reported numeric value {value!r}") from exc
    if not x.is_finite():
        raise ValueError(f"Nonfinite reported numeric value {value!r}")
    return x


def number(value):
    import math

    v = float(decimal(value))
    if not math.isfinite(v):
        raise ValueError("The selected numeric range cannot be represented")
    return v


def box(coords):
    x0, y0, x1, y1 = map(number, coords)
    if x0 >= x1 or y0 >= y1:
        raise ValueError("Select a nonempty physical rectangle")
    return x0, y0, x1, y1


def plain(value):
    return " ".join(str(value).split())


class Materials:
    def __init__(self, folder):
        self.folder = Path(folder).resolve()
        self.hashes = {}
        self.evidence = []
        self.tables = {}
        self.records = {}

    def path(self, name):
        p = actual_file(self.folder, name)
        key = p.relative_to(self.folder).as_posix()
        if key not in self.hashes:
            self.hashes[key] = digest(p)
        return p

    def table(self, location):
        file = self.path(location["file"])
        sheet = location.get("sheet")
        header = int(location.get("header", 1))
        key = (file, sheet, header)
        if header < 1:
            raise ValueError("Original row numbers start at 1")
        if key in self.tables:
            return self.tables[key]

        def as_mapping(lines: Iterable):
            names = [plain(x) if x is not None else "" for x in next(lines, [])]
            if not names or "" in names or len(set(names)) != len(names):
                raise ValueError(
                    "Resolve distinct original column names and header row"
                )
            result = {}
            for row, values in enumerate(lines, header + 1):
                vals = list(values)
                if any(x not in ("", None) for x in vals):
                    if len(vals) > len(names):
                        if any(x not in ("", None) for x in vals[len(names) :]):
                            raise ValueError(
                                f"Unidentified values on original row {row}"
                            )
                        vals = vals[: len(names)]
                    result[row] = dict(
                        zip(names, vals + [None] * (len(names) - len(vals)))
                    )
            return result

        if file.suffix.lower() == ".xlsx":
            from openpyxl import load_workbook

            workbook = load_workbook(file, read_only=True, data_only=True)
            try:
                page = workbook[sheet] if sheet else workbook.active
                result = as_mapping(page.iter_rows(min_row=header, values_only=True))
            finally:
                workbook.close()
        elif file.suffix.lower() in (".csv", ".tsv"):
            with file.open(encoding="utf-8-sig", newline="") as stream:
                lines = csv.reader(
                    stream, delimiter="\t" if file.suffix.lower() == ".tsv" else ","
                )
                for _ in range(header - 1):
                    next(lines, [])
                result = as_mapping(lines)
        else:
            raise ValueError("Read an original CSV, TSV, or XLSX table")
        self.tables[key] = result
        return result

    def fact(self, name, spec):
        p = self.path(spec["file"])
        loc = dict(spec)
        if "pointer" in spec:
            if p not in self.records:
                self.records[p] = load(p)
            value = self.records[p]
            pointer = spec["pointer"]
            if pointer and not pointer.startswith("/"):
                raise ValueError("A JSON pointer starts with a slash")
            for part in pointer.split("/")[1:]:
                token = part.replace("~1", "/").replace("~0", "~")
                value = value[
                    int(token) if isinstance(value, list) and token.isdigit() else token
                ]
        elif "column" in spec:
            rows = self.table(spec)
            if "where" in spec:
                cond = spec["where"]
                hits = [
                    i
                    for i, row in rows.items()
                    if cond
                    and all(
                        c in row and plain(row[c]) == plain(x) for c, x in cond.items()
                    )
                ]
                if len(hits) != 1:
                    raise ValueError("A record key must locate one physical source row")
                loc["row"] = hits[0]
            value = rows[int(loc["row"])][spec["column"]]
            if isinstance(value, (Decimal,)) or hasattr(value, "isoformat"):
                value = str(value)
        elif "page" in spec:
            import pymupdf

            with pymupdf.open(p) as document:
                i = int(spec["page"])
                if not 1 <= i <= len(document):
                    raise ValueError(
                        "The original PDF does not have this physical page"
                    )
                page = document[i - 1]
                if "box" in spec:
                    clip = pymupdf.Rect(box(spec["box"]))
                    if not page.rect.contains(clip):
                        raise ValueError(
                            "The source region extends off the physical PDF page"
                        )
                    value = page.get_text(clip=clip)
                else:
                    value = page.get_text()
        elif "line" in spec:
            i = int(spec["line"])
            rows = p.read_text(encoding="utf-8-sig").splitlines()
            if not 1 <= i <= len(rows):
                raise ValueError("The exact passage is missing")
            value = rows[i - 1]
        elif "object" in spec:
            from lxml import etree as xml

            r = xml.parse(
                str(p), xml.XMLParser(resolve_entities=False, no_network=True)
            )
            hits = r.xpath("//*[@id=$identifier]", identifier=spec["object"])
            if len(hits) != 1:
                raise ValueError("The source SVG object ID is absent or duplicated")
            value = (
                hits[0].get(spec["attribute"])
                if "attribute" in spec
                else "".join(hits[0].itertext())
            )
        elif spec.get("file_only"):
            value = {"bytes": p.stat().st_size}
        else:
            raise ValueError("Give an exact source locator")
        if (
            "expect" in spec
            and value != spec["expect"]
            and plain(value) != plain(spec["expect"])
        ):
            raise ValueError(f"Original value disagrees for {name}")
        if "contains" in spec and plain(spec["contains"]) not in plain(value):
            raise ValueError(
                f"The original passage does not contain the quotation for {name}"
            )
        self.evidence.append(
            {
                "object": name,
                "location": loc,
                "value": value if not isinstance(value, str) else value[:600],
            }
        )
        return value

    def sources(self, name, locators):
        if not locators:
            raise ValueError(f"Missing physical source for {name}")
        return [
            self.fact(name, spec)
            for spec in (locators if isinstance(locators, list) else [locators])
        ]

    def selected_rows(self, name, location, fields):
        records = []
        table = self.table(location)
        for i, values in table.items():
            if all(
                k in values and plain(values[k]) == plain(v)
                for k, v in location.get("match", {}).items()
            ):
                spec = {
                    k: location[k] for k in ("file", "sheet", "header") if k in location
                }
                row = {
                    out: self.fact(name, {**spec, "row": i, "column": field})
                    for out, field in fields.items()
                }
                records.append((i, row))
        if not records:
            raise ValueError("All original table rows were empty or filtered out")
        return records
