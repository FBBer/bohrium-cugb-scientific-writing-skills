"""Execute an authored plan against its original material and publish checked native outputs."""

from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
from shutil import copyfile, which
import subprocess
from tempfile import TemporaryDirectory
from sourceio import Sources, write_json, read_json, inspect, local, sha


def svg_pdf(asset, pdf):
    import cairosvg

    cairosvg.svg2pdf(url=str(asset), write_to=str(pdf))


def deck_pdf(asset, pdf):
    tool = which("soffice") or which("libreoffice")
    if not tool:
        raise RuntimeError(
            "Locate an office renderer to render the original editable slides"
        )
    with TemporaryDirectory(prefix="presentation-export-") as temp:
        folder = Path(temp)
        profile = folder / "user-config"
        fc = which("fc-match")
        if fc:
            try:
                name = Path(
                    subprocess.check_output(
                        [fc, "-f", "%{file}", "sans-serif:lang=zh-cn"],
                        text=True,
                        timeout=4,
                    ).strip()
                )
                if name.is_file():
                    font = profile / "user" / "fonts" / name.name
                    font.parent.mkdir(parents=True, exist_ok=True)
                    copyfile(name, font)
            except (OSError, subprocess.SubprocessError):
                pass
        result = subprocess.run(
            [
                tool,
                f"-env:UserInstallation={profile.as_uri()}",
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                temp,
                str(asset),
            ],
            capture_output=True,
            timeout=115,
        )
        generated = folder / f"{asset.stem}.pdf"
        if result.returncode or not generated.is_file():
            raise RuntimeError("The office renderer returned no PDF")
        copyfile(generated, pdf)


def preview(asset, stage, settings):
    import pymupdf

    fmt = asset.suffix.lower()
    pdf = stage / "publication.pdf"
    dpi = int(settings.get("dpi", 180))
    if not 36 <= dpi <= 1200:
        raise ValueError("Preview resolution outside supported range")
    if fmt == ".svg":
        svg_pdf(asset, pdf)
    elif fmt == ".pptx":
        deck_pdf(asset, pdf)
    elif fmt == ".pdf":
        if asset != pdf:
            copyfile(asset, pdf)
    else:
        raise ValueError("Native export unavailable for " + fmt)
    pages = []
    with pymupdf.open(pdf) as doc:
        if fmt == ".pptx":
            from pptx import Presentation

            if len(doc) != len(Presentation(asset).slides):
                raise ValueError("PDF page count differs from the native deck")
        for i, page in enumerate(doc, 1):
            raster = page.get_pixmap(dpi=dpi, alpha=False)
            image = stage / f"page-{i:02}.png"
            raster.save(image)
            if settings.get("tiff"):
                from PIL import Image

                with Image.open(image) as source:
                    source.save(
                        image.with_suffix(".tif"),
                        dpi=(dpi, dpi),
                        compression="tiff_lzw",
                    )
            pages.append(
                {
                    "page": i,
                    "file": image.name,
                    "dpi": dpi,
                    "size_pt": [page.rect.width, page.rect.height],
                    "size_px": [raster.width, raster.height],
                    "text": page.get_text(),
                }
            )
    if not pages:
        raise ValueError("No rendered pages")
    if settings.get("eps") and fmt == ".svg":
        import cairosvg

        cairosvg.svg2eps(url=str(asset), write_to=str(stage / "publication.eps"))
    return pages


def map_value(tree, values):
    if isinstance(tree, dict):
        return {k: map_value(v, values) for k, v in tree.items()}
    if isinstance(tree, list):
        return [map_value(v, values) for v in tree]
    return values.get(tree, tree) if isinstance(tree, str) else tree


def schema(case, plan):
    supplied = plan.get("schema")
    if supplied is not None:
        return supplied
    v = case.get("output_contract")
    if isinstance(v, dict):
        for key in ("json_schema", "schema"):
            if isinstance(v.get(key), dict):
                return v[key]
        if any(k in v for k in ("properties", "type", "required", "oneOf", "$ref")):
            return v
        v = v.get("required_fields", v.get("fields", v))
        if isinstance(v, dict):
            v = list(v)
    if isinstance(v, list):
        return {
            "type": "object",
            "required": [k if isinstance(k, str) else k["name"] for k in v],
        }
    if v:
        raise ValueError(
            "Translate the original prose output contract to an explicit JSON schema"
        )
    return {"type": "object", "required": ["case_id", "status"]}


def validate(case, settings, folder, inputs):
    from jsonschema import validate as validation

    result = read_json(folder / "result.json")
    if result.get("case_id") != case.get("case_id"):
        raise ValueError("Artifact has a different original case ID")
    validation(result, schema(case, settings))
    manifest = read_json(folder / "audit.json")
    for root, entries in ((inputs, manifest["originals"]), (folder, manifest["files"])):
        for name, digest in entries.items():
            if sha(local(root, name)) != digest:
                raise ValueError(f"Source or output has changed: {name}")
    return {
        "case_id": result["case_id"],
        "status": result.get("status"),
        "pages": len(manifest["pages"]),
        "artifacts": len(manifest["files"]),
    }


def publish(args, plan, builder, ext):
    sources = Sources(args.input)
    case = read_json(sources.path("case.json"))
    if (args.input / "task.md").is_file():
        sources.path("task.md")
    settings = plan.get("delivery", {})
    name = settings.get("native_name", "editable" + ext)
    if Path(name).name != name or Path(name).suffix.lower() != ext:
        raise ValueError("Choose a local native filename with suffix " + ext)
    with TemporaryDirectory(dir=args.work) as temp:
        stage = Path(temp)
        native = stage / name
        if args.step == "finish":
            copyfile(local(args.work, plan["native"]), native)
            for item in plan["evidence"]:
                sources.refs(item["target"], item["source"])
            facts = plan.get("findings", {})
        else:
            facts = builder(plan, sources, native)
        if not native.is_file() or not sources.records:
            raise ValueError(
                "Deliver an editable original and at least one precise original evidence position"
            )
        early = args.work / "working-copy"
        early.mkdir(exist_ok=True)
        copyfile(native, early / native.name)
        write_json(early / "evidence.json", sources.records)
        limits = settings.get("limits", [])
        notes = []
        try:
            pages = preview(native, stage, settings)
        except (
            ValueError,
            RuntimeError,
            ImportError,
            OSError,
            subprocess.SubprocessError,
        ) as exc:
            pages = []
            notes.append(str(exc))
        for k, v in settings.get("aliases", {}).items():
            if (
                Path(k).name != k
                or Path(v).name != v
                or k
                in ("result.json", "audit.json", "verified-facts.json", "evidence.json")
            ):
                raise ValueError("Use a distinct output basename")
            if k != v:
                if (stage / v).is_file():
                    copyfile(stage / v, stage / k)
                else:
                    notes.append(f"Missing output for alias {k}")
        write_json(stage / "verified-facts.json", facts)
        write_json(stage / "evidence.json", sources.records)
        outputs = sorted(
            [p.name for p in stage.iterdir()] + ["audit.json", "result.json"]
        )
        tokens = {
            "$id": case.get("case_id"),
            "$success": "partial" if notes else "success",
            "$native": name,
            "$previews": [p["file"] for p in pages],
            "$pdf": "publication.pdf" if pages else None,
            "$evidence": sources.records,
            "$sources": sorted(sources.files),
            "$findings": facts,
            "$files": outputs,
            "$limits": [*limits, *notes],
            "$page_count": len(pages),
            "$summary": settings.get("summary", plan.get("title", "")),
        }
        default = {
            "case_id": "$id",
            "status": "$success",
            "main_result": {
                "editable": "$native",
                "pdf": "$pdf",
                "previews": "$previews",
                "summary": "$summary",
            },
            "findings": "$findings",
            "sources": "$evidence",
            "artifacts": "$files",
            "uncertainty": "$limits",
        }
        write_json(
            stage / "result.json", map_value(settings.get("result", default), tokens)
        )
        write_json(
            stage / "audit.json",
            {
                "originals": sources.files,
                "files": {p.name: sha(p) for p in stage.iterdir()},
                "pages": pages,
            },
        )
        for f in stage.iterdir():
            copyfile(f, early / f.name)
        result = validate(case, settings, stage, args.input)
        aside = args.out / ".publication"
        aside.mkdir(exist_ok=True)
        existing = (
            read_json(args.out / "audit.json")["files"]
            if (args.out / "audit.json").exists()
            else {}
        )
        for f in stage.iterdir():
            copyfile(f, aside / f.name)
        for f in sorted(
            aside.iterdir(), key=lambda x: (x.name == "audit.json", x.name)
        ):
            os.replace(f, args.out / f.name)
        aside.rmdir()
        new = set(outputs)
        for k, digest in existing.items():
            if (
                k not in new
                and Path(k).name == k
                and (args.out / k).is_file()
                and sha(args.out / k) == digest
            ):
                (args.out / k).unlink()
        print(json.dumps(result, ensure_ascii=False))


def main(builder, ext):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step", choices=("inspect", "build", "finish", "check"))
    cli.add_argument("--input", type=Path, default=Path("/input"))
    cli.add_argument("--work", type=Path, default=Path("/app/work"))
    cli.add_argument("--out", type=Path, default=Path("/app/output"))
    cli.add_argument("--plan", type=Path)
    args = cli.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    if args.step == "inspect":
        write_json(args.work / "source-inventory.json", inspect(args.input))
        print(args.work / "source-inventory.json")
        return
    args.out.mkdir(parents=True, exist_ok=True)
    planpath = args.plan or args.work / "plan.json"
    plan = read_json(planpath) if planpath.is_file() else {}
    if args.step == "check":
        print(
            json.dumps(
                validate(
                    read_json(local(args.input, "case.json")),
                    plan.get("delivery", {}),
                    args.out,
                    args.input,
                ),
                ensure_ascii=False,
            )
        )
    else:
        publish(args, plan, builder, ext)
