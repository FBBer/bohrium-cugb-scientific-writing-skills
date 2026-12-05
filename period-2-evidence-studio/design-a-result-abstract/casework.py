"""Locate original evidence, inspect inputs and deliver verified, editable scientific artifacts."""

from pathlib import Path
from zipfile import ZipFile
from lxml import etree
from hashlib import sha256
from functools import lru_cache
import argparse, csv, json, os, re, shutil, subprocess, tempfile
import pymupdf


def js(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf8",
    )


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def original(root, name):
    root = Path(root).resolve()
    p = (root / name).resolve()
    if not p.is_relative_to(root) or not p.is_file():
        raise ValueError(f"Missing original {name}")
    return p


def norm(x):
    return " ".join(str(x).replace("\u00ad", "").split())


def unique(xs, description):
    xs = list(xs)
    if len(xs) != 1:
        raise ValueError(f"{description} matched {len(xs)} entries")
    return xs[0]


def replace_runs(nodes, old, new):
    from difflib import SequenceMatcher

    if not old:
        raise ValueError("The original text must be nonempty")
    pieces = [node.text or "" for node in nodes]
    whole = "".join(pieces)
    if whole.count(old) != 1:
        raise ValueError("Original text must occur once in the selected object")
    start = whole.index(old)
    end = start + len(old)
    owners = [j for j, txt in enumerate(pieces) for _ in txt]
    assigned = owners[:start]
    for kind, a, b, c, d in SequenceMatcher(
        None, old, new, autojunk=False
    ).get_opcodes():
        if c == d:
            continue
        if a == b:
            owner = owners[start + a - 1] if a > 0 else owners[start]
            assigned.extend([owner] * (d - c))
        else:
            assigned.extend(
                owners[start + a + (i * (b - a)) // (d - c)] for i in range(d - c)
            )
    assigned.extend(owners[end:])
    result = ["" for _ in nodes]
    for j, char in zip(assigned, whole[:start] + new + whole[end:]):
        result[j] += char
    for node, txt in zip(nodes, result):
        node.text = txt


def pdf_blocks(page):
    return [
        b for b in page.get_text("blocks", sort=True) if b[6] == 0 and str(b[4]).strip()
    ]


def xml(path):
    return etree.parse(
        str(path), etree.XMLParser(resolve_entities=False, no_network=True)
    )


def local(e):
    return etree.QName(e).localname


def table_rows(path, sheet=None):
    if path.suffix.lower() in (".csv", ".tsv"):
        with path.open(encoding="utf-8-sig", newline="") as f:
            return list(
                csv.reader(f, delimiter="\t" if path.suffix.lower() == ".tsv" else ",")
            )
    from openpyxl import load_workbook

    wb = load_workbook(path, data_only=True, read_only=True)
    try:
        key = sheet or unique(wb.sheetnames, "worksheet")
        return [list(row) for row in wb[key].values]
    finally:
        wb.close()


def pointer(obj, key):
    if not key:
        return obj
    if not key.startswith("/"):
        raise ValueError("JSON pointers begin with /")
    for token in key[1:].split("/"):
        token = token.replace("~1", "/").replace("~0", "~")
        obj = obj[int(token)] if isinstance(obj, list) else obj[token]
    return obj


def scan(root):
    from pptx import Presentation

    result = []
    for p in sorted(Path(root).rglob("*")):
        if not p.is_file():
            continue
        rec = {"file": p.relative_to(root).as_posix(), "sha256": digest(p)}
        ext = p.suffix.lower()
        if ext == ".pdf":
            with pymupdf.open(p) as doc:
                rec["pages"] = [
                    {
                        "page": i + 1,
                        "size": list(pg.rect),
                        "blocks": [
                            {"n": j + 1, "box": list(b[:4]), "text": norm(b[4])[:240]}
                            for j, b in enumerate(pdf_blocks(pg))
                        ],
                    }
                    for i, pg in enumerate(doc)
                ]
        elif ext == ".svg":
            doc = xml(p)
            rec["nodes"] = [
                {
                    "path": doc.getpath(e),
                    "id": e.get("id"),
                    "tag": local(e),
                    "label": norm("".join(e.itertext()))[:120]
                    if local(e) == "text"
                    else None,
                }
                for e in doc.iter()
                if isinstance(e.tag, str)
                and (
                    e.get("id")
                    or local(e)
                    in ("text", "path", "polyline", "line", "rect", "circle")
                )
            ]
        elif ext == ".pptx":
            pr = Presentation(p)
            rec["size_pt"] = [pr.slide_width / 12700, pr.slide_height / 12700]
            rec["layouts"] = [
                {
                    "master": mi,
                    "layout": li,
                    "name": layout.name,
                    "slots": [
                        [v.placeholder_format.idx, str(v.placeholder_format.type)]
                        for v in layout.placeholders
                    ],
                }
                for mi, m in enumerate(pr.slide_masters)
                for li, layout in enumerate(m.slide_layouts)
            ]
            rec["slides"] = [
                {
                    "page": i + 1,
                    "layout": s.slide_layout.name,
                    "shapes": [
                        {
                            "id": v.shape_id,
                            "name": v.name,
                            "text": (v.text[:150] if v.has_text_frame else ""),
                            "native_table": v.has_table,
                            "native_chart": v.has_chart,
                        }
                        for v in s.shapes
                    ],
                }
                for i, s in enumerate(pr.slides)
            ]
        elif ext in (".csv", ".tsv", ".xlsx"):
            names = [None]
            if ext == ".xlsx":
                from openpyxl import load_workbook

                wb = load_workbook(p, read_only=True)
                names = wb.sheetnames
                wb.close()
            rec["tables"] = []
            for name in names:
                records = table_rows(p, name)
                rec["tables"].append(
                    {
                        "sheet": name,
                        "rows": len(records),
                        "head": [list(v[:16]) for v in records[:4]],
                    }
                )
        elif ext in (".md", ".txt"):
            rec["lines"] = [
                (i + 1, x[:200])
                for i, x in enumerate(p.read_text(encoding="utf-8-sig").splitlines())
                if x.strip()
            ][:80]
        elif ext == ".json":
            v = js(p)
            rec["keys"] = (
                list(v)[:120]
                if isinstance(v, dict)
                else ["length", len(v)]
                if isinstance(v, list)
                else []
            )
        result.append(rec)
    return result


class Evidence:
    def __init__(self, root):
        self.root = Path(root)
        self.items = []
        self.tables = {}
        self.hashes = {}

    def bind(self, object_id, ref, role="source"):
        from pptx import Presentation

        p = original(self.root, ref["file"])
        record = {**ref, "object": str(object_id), "role": role}
        if p not in self.hashes:
            self.hashes[p] = digest(p)
        record["sha256"] = self.hashes[p]
        if ref.get("original_asset") is True:
            v = {"file_bytes": p.stat().st_size, "purpose": role}
        elif "page" in ref:
            with pymupdf.open(p) as d:
                n = int(ref["page"])
                if not 1 <= n <= len(d):
                    raise ValueError("Invalid physical PDF page")
                page = d[n - 1]
                if "box" in ref:
                    r = pymupdf.Rect(ref["box"])
                    if r.is_empty or not page.rect.contains(r):
                        raise ValueError("Crop is outside the original page")
                    v = page.get_text(clip=r)
                    if not norm(v):
                        v = f"Original page {n} crop {list(r)}"
                elif "block" in ref:
                    blocks = pdf_blocks(page)
                    k = int(ref["block"])
                    if not 1 <= k <= len(blocks):
                        raise ValueError("Physical PDF block absent")
                    b = blocks[k - 1]
                    v = b[4]
                    record["box"] = list(b[:4])
                else:
                    v = page.get_text()
        elif "row" in ref or "cell" in ref:
            key = (p, ref.get("sheet"))
            if key not in self.tables:
                self.tables[key] = table_rows(*key)
            rr = self.tables[key]
            if "cell" in ref:
                from openpyxl.utils.cell import coordinate_to_tuple

                ri, ci = coordinate_to_tuple(ref["cell"])
            else:
                ri = int(ref["row"])
                h = int(ref.get("header", 1))
                name = ref["column"]
                if not 1 <= h < ri or h > len(rr):
                    raise ValueError("Header or data row outside original")
                ci = unique(
                    (i + 1 for i, t in enumerate(rr[h - 1]) if str(t) == name),
                    "named column",
                )
            if not 1 <= ri <= len(rr) or not 1 <= ci <= len(rr[ri - 1]):
                raise ValueError("Original source cell absent")
            v = rr[ri - 1][ci - 1]
        elif "image_box" in ref or "image_size" in ref:
            from PIL import Image

            with Image.open(p) as im:
                if "image_size" in ref and list(im.size) != list(ref["image_size"]):
                    raise ValueError("Original image dimensions disagree")
                x, y, u, w = ref.get("image_box", (0, 0, *im.size))
                if not 0 <= x < u <= im.width or not 0 <= y < w <= im.height:
                    raise ValueError("Crop lies outside the source image")
                v = f"{im.width}x{im.height} px, crop {(x, y, u, w)}"
        elif "paragraph" in ref:
            with ZipFile(p) as z:
                doc = etree.fromstring(z.read("word/document.xml"))
            ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            paras = doc.xpath("//w:body//w:p", namespaces=ns)
            ix = int(ref["paragraph"])
            if not 1 <= ix <= len(paras):
                raise ValueError("Original Word paragraph not found")
            v = "".join(paras[ix - 1].xpath(".//w:t/text()", namespaces=ns))
        elif "line" in ref:
            lines = p.read_text(encoding="utf-8-sig").splitlines()
            n = int(ref["line"])
            if not 1 <= n <= len(lines):
                raise ValueError("Original line absent")
            v = lines[n - 1]
        elif "pointer" in ref:
            v = pointer(js(p), ref["pointer"])
        elif "svg_id" in ref:
            item = unique(
                xml(p).xpath("//*[@id=$id]", id=ref["svg_id"]), "original SVG object"
            )
            v = (
                norm("".join(item.itertext()))
                or etree.tostring(item, encoding="unicode")[:320]
            )
        elif "slide" in ref:
            pr = Presentation(p)
            i = int(ref["slide"])
            if not 1 <= i <= len(pr.slides):
                raise ValueError("Original slide outside deck")
            sl = pr.slides[i - 1]
            v = sl.slide_layout.name
            if "shape" in ref:
                e = unique(
                    (x for x in sl.shapes if x.shape_id == int(ref["shape"])),
                    "source slide object",
                )
                v = e.text if e.has_text_frame else e.name
        else:
            raise ValueError("A source needs a physical locator")
        if ref.get("quote") and norm(ref["quote"]) not in norm(v):
            raise ValueError("Source quotation disagrees with the original")
        if "expect" in ref and norm(v) != norm(ref["expect"]):
            raise ValueError("Source value disagrees with the original")
        if v is None or not str(v).strip():
            if not ref.get("allow_empty"):
                raise ValueError(
                    "Empty source location requires explicit missing-data handling"
                )
        record["observed"] = (
            v
            if isinstance(v, (float, int, bool)) or v is None
            else (
                v
                if isinstance(v, (list, dict)) and len(str(v)) < 1600
                else norm(v)[:330]
            )
        )
        self.items.append(record)
        return v


def draw_render(native, dest, options=None):
    options = options or {}
    dpi = int(options.get("dpi", 144))
    if not 36 <= dpi <= 1200:
        raise ValueError("Preview dpi must be between 36 and 1200")
    target = dest / "preview.pdf"
    if native.suffix.lower() == ".svg":
        import cairosvg

        doc = xml(native)
        if local(doc.getroot()) != "svg":
            raise ValueError("Native drawing is not an SVG")
        cairosvg.svg2pdf(url=str(native), write_to=str(target))
    elif native.suffix.lower() == ".pptx":
        from pptx import Presentation

        pr = Presentation(native)
        if len(pr.slides) == 0:
            raise ValueError("Empty presentation")
        for s in pr.slides:
            for sh in s.shapes:
                if (sh.has_chart or sh.has_table) and min(sh.width, sh.height) <= 0:
                    raise ValueError("Empty editable chart/table")
        exe = shutil.which("soffice") or shutil.which("libreoffice")
        if not exe:
            raise ValueError("LibreOffice export is unavailable")
        with tempfile.TemporaryDirectory() as z:
            profile = Path(z) / "profile"
            font = shutil.which("fc-match")
            if font:
                f = Path(
                    subprocess.check_output(
                        [font, "-f", "%{file}", "sans-serif:lang=zh-cn"], text=True
                    ).strip()
                )
                if f.is_file():
                    box = profile / "user/fonts"
                    box.mkdir(parents=True)
                    shutil.copyfile(f, box / f.name)
            cmd = [
                exe,
                "-env:UserInstallation=" + profile.as_uri(),
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                z,
                str(native),
            ]
            child = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if child.returncode or not (Path(z) / (native.stem + ".pdf")).is_file():
                raise ValueError("PowerPoint export failed")
            shutil.copyfile(Path(z) / (native.stem + ".pdf"), target)
    else:
        raise ValueError("Use an editable SVG or PPTX")
    preview = []
    with pymupdf.open(target) as doc:
        if native.suffix == ".pptx" and len(doc) != len(pr.slides):
            raise ValueError("Slide export count differs")
        for i, p in enumerate(doc):
            pix = p.get_pixmap(dpi=dpi, alpha=False)
            name = f"preview-{i + 1:02}.png"
            pix.save(dest / name)
            for fmt in options.get("extra_formats", []):
                fmt = fmt.lower()
                if fmt in ("tiff", "jpeg"):
                    from PIL import Image

                    with Image.open(dest / name) as im:
                        im.save(
                            dest / (Path(name).stem + "." + fmt),
                            format=fmt.upper(),
                            dpi=(dpi, dpi),
                        )
                elif fmt == "eps" and native.suffix == ".svg":
                    import cairosvg

                    cairosvg.svg2eps(
                        url=str(native), write_to=str(dest / (native.stem + ".eps"))
                    )
                else:
                    raise ValueError("Unsupported requested format " + fmt)
            preview.append(
                {
                    "page": i + 1,
                    "file": name,
                    "pixels": [pix.width, pix.height],
                    "fonts": [x[3] for x in p.get_fonts()],
                    "visible_text": p.get_text(),
                }
            )
    return preview


def schema(case, over=None):
    if over:
        return js(over)
    obj = case.get("output_contract", {})
    if isinstance(obj, dict):
        for key in ("schema", "json_schema"):
            if isinstance(obj.get(key), dict):
                obj = obj[key]
                break
        if any(
            k in obj
            for k in (
                "properties",
                "type",
                "required",
                "allOf",
                "anyOf",
                "oneOf",
                "$ref",
            )
        ):
            return obj
        obj = obj.get("required_fields", obj.get("fields", obj))
        if isinstance(obj, dict) and obj and all(k.isidentifier() for k in obj):
            return {"type": "object", "required": list(obj)}
    if isinstance(obj, list) and obj:
        names = [v if isinstance(v, str) else v.get("name") for v in obj]
        if all(isinstance(v, str) and v.isidentifier() for v in names):
            return {"type": "object", "required": names}
    return None


def expand(obj, values):
    if isinstance(obj, str) and obj in values:
        return values[obj]
    if isinstance(obj, dict):
        return {k: expand(v, values) for k, v in obj.items()}
    if isinstance(obj, list):
        return [expand(v, values) for v in obj]
    return obj


def deliver(root, out, native, ev, changes, settings=None):
    from jsonschema import validators

    settings = settings or {}
    root = Path(root)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    case = js(original(root, "case.json"))
    native = Path(native)
    if not ev.items:
        raise ValueError("Record at least one case-specific original source")
    limits = list(settings.get("uncertainty", []))
    native_name = settings.get("name", native.name)

    def simple(value):
        if (
            not isinstance(value, str)
            or Path(value).name != value
            or value in ("", ".", "..")
        ):
            raise ValueError("Invalid output filename")
        return value

    simple(native_name)
    if native.suffix.lower() != Path(native_name).suffix.lower():
        raise ValueError("Native file extension changed")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        d = Path(tmp)
        dest = d / native_name
        shutil.copyfile(native, dest)
        preview = []
        try:
            preview = draw_render(dest, d, settings.get("export"))
        except (ImportError, OSError, ValueError, subprocess.SubprocessError) as exc:
            limits.append(str(exc))
        write(d / "evidence.json", ev.items)
        write(d / "change-records.json", changes)
        write(d / "render-check.json", preview)
        for alias, ref in settings.get("aliases", {}).items():
            simple(alias)
            simple(ref)
            if (d / ref).is_file() and alias != ref:
                shutil.copyfile(d / ref, d / alias)
        files = sorted(f.name for f in d.iterdir())
        fields = {
            "@case": case.get("case_id"),
            "@native": native_name,
            "@pdf": "preview.pdf" if preview else None,
            "@png": [x["file"] for x in preview],
            "@files": files,
            "@sources": ev.items,
            "@changes": changes,
            "@limits": limits,
            "@status": "partial" if limits else "success",
            "@summary": settings.get("summary", ""),
            "@pages": len(preview),
        }
        default = {
            "case_id": "@case",
            "status": "@status",
            "main_result": {
                "editable": "@native",
                "pdf": "@pdf",
                "previews": "@png",
                "summary": "@summary",
            },
            "sources": "@sources",
            "artifacts": "@files",
            "uncertainty": "@limits",
            "change_records": "@changes",
        }
        result = expand(settings.get("result", default), fields)
        if case.get("case_id") is not None and result.get("case_id") != case["case_id"]:
            raise ValueError("Result must identify the actual input case")
        write(d / "result.json", result)
        rule = schema(case, settings.get("schema"))
        err = None
        if rule:
            try:
                validator = validators.validator_for(rule)
                validator.check_schema(rule)
                validator(rule).validate(result)
            except Exception as exc:
                err = str(exc).splitlines()[0]
        elif case.get("output_contract"):
            err = "Read the prose output contract and supply its equivalent JSON Schema in settings.schema"
        if err:
            if not (out / native_name).exists():
                for f in d.iterdir():
                    shutil.copy2(f, out / f.name)
            raise ValueError(err)
        write(d / "manifest.json", {f.name: digest(f) for f in d.iterdir()})
        prior = js(out / "manifest.json") if (out / "manifest.json").exists() else {}
        for file in d.iterdir():
            os.replace(file, out / file.name)
        updated = js(out / "manifest.json")
        for name, oldhash in prior.items():
            f = out / name
            if (
                Path(name).name == name
                and name not in updated
                and f.is_file()
                and digest(f) == oldhash
            ):
                f.unlink()
    return {
        "status": fields["@status"],
        "native": native_name,
        "pages": len(preview),
        "sources": len(ev.items),
        "limits": limits,
    }


def verify(root, out, over=None):
    from jsonschema import validate

    root = Path(root)
    out = Path(out)
    result = js(out / "result.json")
    case = js(original(root, "case.json"))
    known = {}
    for rec in js(out / "evidence.json"):
        f = original(root, rec["file"])
        if f not in known:
            known[f] = digest(f)
        if known[f] != rec["sha256"]:
            raise ValueError("Original evidence changed after building: " + rec["file"])
    for f, h in js(out / "manifest.json").items():
        if digest(original(out, f)) != h:
            raise ValueError("Changed after export: " + f)
    if result.get("case_id") != case.get("case_id"):
        raise ValueError("Case ID mismatch")
    rule = schema(case, over)
    if rule:
        validate(result, rule)
    elif case.get("output_contract"):
        raise ValueError("Provide schema for the prose output contract")
    return {
        "id": result.get("case_id"),
        "status": result.get("status"),
        "rendered_pages": len(js(out / "render-check.json")),
    }


def cli():
    pa = argparse.ArgumentParser(description=__doc__)
    pa.add_argument("action", choices=("inspect", "finish", "check"))
    pa.add_argument("--input", type=Path, default=Path("/input"))
    pa.add_argument("--out", type=Path, default=Path("/app/output"))
    pa.add_argument("--spec", type=Path, default=Path("/app/work/delivery.json"))
    pa.add_argument("--inventory", type=Path, default=Path("/app/work/inventory.json"))
    pa.add_argument("--schema", type=Path)
    a = pa.parse_args()
    if a.action == "inspect":
        write(a.inventory, scan(a.input))
        print(a.inventory)
        return
    if a.action == "check":
        print(json.dumps(verify(a.input, a.out, a.schema), ensure_ascii=False))
        return
    spec = js(a.spec)
    ev = Evidence(a.input)
    for item in spec["evidence"]:
        ev.bind(item["object"], item["source"], item.get("role", "source"))
    if a.schema:
        spec["schema"] = str(a.schema)
    print(
        json.dumps(
            deliver(
                a.input,
                a.out,
                original(a.spec.parent, spec["native"]),
                ev,
                spec.get("changes", []),
                spec,
            ),
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    try:
        cli()
    except Exception as e:
        raise SystemExit(str(e))
