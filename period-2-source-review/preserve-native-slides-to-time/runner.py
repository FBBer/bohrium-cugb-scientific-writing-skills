"""Produce the case's own result contract and real editable export."""

from __future__ import annotations
from pathlib import Path
from shutil import copyfile, which
from tempfile import TemporaryDirectory
from collections import Counter
import argparse
import json
import os
import subprocess
from originals import Original, file_hash, read, write, resolve


def numbered(selection, root):
    out = []
    for f in sorted(root.rglob("*")):
        if f.is_file():
            out.append(
                {
                    "file": f.relative_to(root).as_posix(),
                    "bytes": f.stat().st_size,
                    "sha256": file_hash(f),
                }
            )
    return out


def contract(case, p):
    if "schema" in p:
        return p["schema"]
    cc = case.get("output_contract") or {}
    if isinstance(cc, dict):
        for key in ("schema", "json_schema"):
            if isinstance(cc.get(key), dict):
                return cc[key]
        if any(
            x in cc
            for x in (
                "$ref",
                "properties",
                "required",
                "oneOf",
                "type",
                "anyOf",
                "allOf",
            )
        ):
            return cc
        cc = cc.get("required_fields", cc.get("fields", cc))
        if isinstance(cc, dict):
            cc = list(cc)
    if isinstance(cc, list):
        return {
            "type": "object",
            "required": [v["name"] if isinstance(v, dict) else v for v in cc],
        }
    raise ValueError("Supply an equivalent JSON Schema for this prose output contract")


def fields(value, choices):
    if isinstance(value, str):
        return choices.get(value, value)
    if isinstance(value, list):
        return [fields(x, choices) for x in value]
    if isinstance(value, dict):
        return {k: fields(v, choices) for k, v in value.items()}
    return value


def office_pdf(source, dest):
    tool = which("soffice") or which("libreoffice")
    if not tool:
        raise RuntimeError("LibreOffice is required for export from native slides")
    with TemporaryDirectory() as d:
        folder = Path(d)
        user = folder / "renderer"
        fc = which("fc-match")
        if fc:
            try:
                path = Path(
                    subprocess.check_output(
                        [fc, "-f", "%{file}", "sans-serif:lang=zh-cn"],
                        text=True,
                        timeout=4,
                    ).strip()
                )
                if path.is_file():
                    new = user / "user" / "fonts" / path.name
                    new.parent.mkdir(exist_ok=True, parents=True)
                    copyfile(path, new)
            except (OSError, subprocess.SubprocessError):
                pass
        r = subprocess.run(
            [
                tool,
                f"-env:UserInstallation={user.as_uri()}",
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(folder),
                str(source),
            ],
            capture_output=True,
            timeout=130,
        )
        native = folder / (source.stem + ".pdf")
        if r.returncode or not native.is_file():
            raise RuntimeError("Rendering did not produce a PDF")
        copyfile(native, dest)


def figures(source, folder, doc):
    import pymupdf

    pdf = folder / "artifact.pdf"
    dpi = int(doc.get("dpi", 180))
    if not 36 <= dpi <= 1200:
        raise ValueError("Use the publication's target raster resolution")
    if source.suffix.lower() == ".svg":
        import cairosvg

        cairosvg.svg2pdf(url=str(source), write_to=str(pdf))
        if doc.get("eps"):
            cairosvg.svg2eps(url=str(source), write_to=str(folder / "artifact.eps"))
    else:
        office_pdf(source, pdf)
    pages = []
    with pymupdf.open(pdf) as r:
        if source.suffix.lower() == ".pptx":
            from pptx import Presentation

            if len(r) != len(Presentation(source).slides):
                raise ValueError("The renderer omitted slides")
        for i, page in enumerate(r, 1):
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            path = folder / f"preview-{i:02}.png"
            pix.save(path)
            if doc.get("tiff"):
                from PIL import Image

                with Image.open(path) as raster:
                    raster.save(
                        path.with_suffix(".tif"), dpi=(dpi, dpi), compression="tiff_lzw"
                    )
            pages.append(
                {
                    "page": i,
                    "dpi": dpi,
                    "preview": path.name,
                    "pixels": [pix.width, pix.height],
                    "size_pt": [page.rect.width, page.rect.height],
                    "text": page.get_text(),
                }
            )
    if not pages:
        raise RuntimeError("Rendering produced no readable pages")
    return pages


def audit(input_dir, folder, case, options):
    from jsonschema import Draft202012Validator

    manifest = read(folder / "checks.json")
    result = read(folder / "result.json")
    if result.get("case_id") != case.get("case_id"):
        raise ValueError("Output case_id must match the input")
    Draft202012Validator(contract(case, options)).validate(result)
    for root, hashes in (
        (input_dir, manifest["sources"]),
        (folder, manifest["outputs"]),
    ):
        for name, h in hashes.items():
            if file_hash(resolve(root, name)) != h:
                raise ValueError(f"Artifact changed: {name}")
    return {
        "case_id": case["case_id"],
        "status": result.get("status"),
        "pages": len(manifest["pages"]),
        "outputs": len(manifest["outputs"]),
    }


def main(build, extension):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=("inventory", "build", "finish", "check"))
    ap.add_argument("--input", type=Path, default=Path("/input"))
    ap.add_argument("--work", type=Path, default=Path("/app/work"))
    ap.add_argument("--plan", type=Path)
    ap.add_argument("--out", type=Path, default=Path("/app/output"))
    args = ap.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    if args.action == "inventory":
        write(args.work / "originals.json", numbered([], args.input))
        print(args.work / "originals.json")
        return
    args.out.mkdir(exist_ok=True, parents=True)
    orig = Original(args.input)
    case = read(orig.file("case.json"))
    if (args.input / "task.md").is_file():
        orig.file("task.md")
    plan = read(args.plan or args.work / "plan.json")
    p = plan.get("output", {})
    if args.action == "check":
        print(json.dumps(audit(args.input, args.out, case, p), ensure_ascii=False))
        return
    name = p.get("editable", "editable" + extension)
    if Path(name).name != name or Path(name).suffix.lower() != extension:
        raise ValueError(
            "Set a native output basename with target extension " + extension
        )
    with TemporaryDirectory(prefix="publication-", dir=args.work) as f:
        staged = Path(f)
        editable = staged / name
        if args.action == "finish":
            copyfile(resolve(args.work, plan["editable"]), editable)
            for row in plan["evidence"]:
                orig.refs(row["object"], row["source"])
            info = plan["verified"]
        else:
            info = build(plan, orig, editable)
        if not editable.is_file() or not orig.facts:
            raise ValueError(
                "Need a real native file plus precise original-case evidence"
            )
        recovery = args.work / "checked-draft"
        recovery.mkdir(exist_ok=True)
        copyfile(editable, recovery / editable.name)
        limitations = list(p.get("limitations", []))
        failures = []
        try:
            pages = figures(editable, staged, p)
        except (
            ImportError,
            OSError,
            RuntimeError,
            ValueError,
            subprocess.SubprocessError,
        ) as err:
            pages = []
            failures.append(str(err))
        for k, v in p.get("aliases", {}).items():
            if Path(k).name != k or Path(v).name != v:
                raise ValueError("Export aliases are simple filenames")
            if k != v:
                if (staged / v).is_file():
                    copyfile(staged / v, staged / k)
                else:
                    failures.append(f"Missing export to name {k}")
        write(staged / "evidence.json", orig.facts)
        write(staged / "verified.json", info)
        candidates = [x.name for x in sorted(staged.iterdir())] + [
            "result.json",
            "checks.json",
        ]
        values = {
            "$id": case.get("case_id"),
            "$status": "partial" if failures else "success",
            "$editable": name,
            "$pdf": "artifact.pdf" if pages else None,
            "$png": [p["preview"] for p in pages],
            "$values": info,
            "$evidence": orig.facts,
            "$originals": list(orig.hashes),
            "$artifacts": candidates,
            "$limitations": limitations + failures,
            "$summary": p.get("summary", plan.get("title", "")),
            "$page_count": len(pages),
        }
        out = p.get(
            "result",
            {
                "case_id": "$id",
                "status": "$status",
                "main_result": {
                    "editable": "$editable",
                    "pdf": "$pdf",
                    "previews": "$png",
                    "summary": "$summary",
                },
                "evidence": "$evidence",
                "verified": "$values",
                "artifacts": "$artifacts",
                "limitations": "$limitations",
            },
        )
        write(staged / "result.json", fields(out, values))
        write(
            staged / "checks.json",
            {
                "sources": orig.hashes,
                "outputs": {x.name: file_hash(x) for x in staged.iterdir()},
                "pages": pages,
            },
        )
        for x in staged.iterdir():
            copyfile(x, recovery / x.name)
        verification = audit(args.input, staged, case, p)
        prev = (
            read(args.out / "checks.json")["outputs"]
            if (args.out / "checks.json").is_file()
            else {}
        )
        for x in sorted(
            staged.iterdir(), key=lambda s: (s.name == "checks.json", s.name)
        ):
            staging = args.out / f".{x.name}.ready"
            copyfile(x, staging)
            os.replace(staging, args.out / x.name)
        for x, digest in prev.items():
            f = args.out / x
            if (
                x not in candidates
                and Path(x).name == x
                and f.is_file()
                and file_hash(f) == digest
            ):
                f.unlink()
        print(json.dumps(verification, ensure_ascii=False))
