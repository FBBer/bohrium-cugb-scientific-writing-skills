"""Render and check the actual case-specific submission artifacts."""

from argparse import ArgumentParser
from pathlib import Path
from shutil import copyfile, which
from tempfile import TemporaryDirectory
import json
import os
import subprocess

from source import Source, digest, read, write, file_at


def schema(input_case, override):
    if "schema" in override:
        return override["schema"]
    block = input_case.get("output_contract")
    if isinstance(block, dict):
        if isinstance(block.get("schema"), dict):
            return block["schema"]
        if isinstance(block.get("json_schema"), dict):
            return block["json_schema"]
        if any(
            x in block
            for x in (
                "type",
                "required",
                "properties",
                "oneOf",
                "anyOf",
                "allOf",
                "$ref",
            )
        ):
            return block
        block = block.get("fields", block.get("required_fields"))
    if isinstance(block, list):
        return {
            "type": "object",
            "required": [x if isinstance(x, str) else x["name"] for x in block],
        }
    raise ValueError("Map the exact original required output fields into output.schema")


def render_pdf(native, dest, opts):
    if native.suffix == ".svg":
        from lxml import etree

        tree = etree.parse(
            str(native), etree.XMLParser(no_network=True, resolve_entities=False)
        )
        for el in tree.getroot().iter():
            if isinstance(el.tag, str):
                if etree.QName(el).localname == "script":
                    raise ValueError(
                        "An editable scientific plate must contain static artwork"
                    )
                for k, v in el.attrib.items():
                    if etree.QName(k).localname == "href" and not v.startswith(
                        ("#", "data:image/")
                    ):
                        raise ValueError(
                            "Keep local graphic resources embedded in the editable plate"
                        )
        tool = which("inkscape")
        if tool:
            subprocess.run(
                [tool, str(native), "--export-type=pdf", f"--export-filename={dest}"],
                capture_output=True,
                timeout=70,
            )
        if not dest.is_file():
            import cairosvg

            cairosvg.svg2pdf(url=str(native), write_to=str(dest))
        if opts.get("eps"):
            import cairosvg

            cairosvg.svg2eps(url=str(native), write_to=str(dest.with_suffix(".eps")))
        return
    tool = which("soffice") or which("libreoffice")
    if not tool:
        raise RuntimeError("Office export needs a supported slide application")
    with TemporaryDirectory() as p:
        tmp = Path(p)
        account = tmp / "profile"
        from graphic import face

        font = Path(face()[1])
        if font.is_file():
            fonts = account / "user" / "fonts"
            fonts.mkdir(parents=True, exist_ok=True)
            copyfile(font, fonts / font.name)
        subprocess.run(
            [
                tool,
                f"-env:UserInstallation={account.as_uri()}",
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(tmp),
                str(native),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )
        original = tmp / (native.stem + ".pdf")
        if not original.is_file():
            raise RuntimeError("No PDF was emitted by the rendered presentation")
        copyfile(original, dest)


def preview_files(native, root, options):
    import pymupdf

    dpi = int(options.get("dpi", 180))
    if not 72 <= dpi <= 900:
        raise ValueError("Select a verifiable journal or review image resolution")
    pdf = root / "rendered.pdf"
    render_pdf(native, pdf, options)
    previews = []
    with pymupdf.open(pdf) as deck:
        if native.suffix == ".pptx":
            from pptx import Presentation

            if len(deck) != len(Presentation(native).slides):
                raise ValueError("Presentation rendering lost an authored page")
        if not len(deck):
            raise RuntimeError("Native renderer produced an empty artifact")
        for i, page in enumerate(deck, start=1):
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            f = f"view-{i:02}.png"
            pix.save(root / f)
            if options.get("tiff"):
                from PIL import Image

                with Image.open(root / f) as im:
                    im.save(
                        root / f"view-{i:02}.tif",
                        dpi=(dpi, dpi),
                        compression="tiff_lzw",
                    )
            previews.append(
                {
                    "page": i,
                    "name": f,
                    "dpi": dpi,
                    "pixels": [pix.width, pix.height],
                    "page_pt": [page.rect.width, page.rect.height],
                    "searchable_text": page.get_text(),
                }
            )
    return previews


def mapped(form, values):
    if isinstance(form, str):
        return values.get(form, form)
    if isinstance(form, dict):
        return {k: mapped(v, values) for k, v in form.items()}
    if isinstance(form, list):
        return [mapped(v, values) for v in form]
    return form


def check(input_, case, location, opts):
    from jsonschema import Draft202012Validator

    p = read(location / "result.json")
    if not case.get("case_id") or p.get("case_id") != case["case_id"]:
        raise ValueError("The result must carry this source case's own ID")
    Draft202012Validator(schema(case, opts)).validate(p)
    m = read(location / "inspection.json")
    for path, hashes in ((input_, m["sources"]), (location, m["outputs"])):
        for name, h in hashes.items():
            if digest(file_at(path, name)) != h:
                raise ValueError(f"The actual source or printed result changed: {name}")
    return {
        "case_id": case["case_id"],
        "status": p.get("status"),
        "pages": len(m["views"]),
    }


def main(author, ext):
    cli = ArgumentParser()
    cli.add_argument("action", choices=("scan", "build", "finish", "check"))
    cli.add_argument("--input", type=Path, default=Path("/input"))
    cli.add_argument("--work", type=Path, default=Path("/app/work"))
    cli.add_argument("--out", type=Path, default=Path("/app/output"))
    cli.add_argument("--plan", type=Path)
    p = cli.parse_args()
    p.work.mkdir(exist_ok=True, parents=True)
    if p.action == "scan":
        items = [
            f.relative_to(p.input).as_posix()
            for f in sorted(p.input.rglob("*"))
            if f.is_file()
        ]
        write(
            p.work / "source-inventory.json",
            [{"file": v, "sha256": digest(file_at(p.input, v))} for v in items],
        )
        print(len(items), "physical inputs")
        return
    src = Source(p.input)
    spec = read(src.file("case.json"))
    if (p.input / "task.md").is_file():
        src.file("task.md")
    plan = read(p.plan or p.work / "plan.json")
    opts = plan.get("output", {})
    if p.action == "check":
        print(json.dumps(check(p.input, spec, p.out, opts), ensure_ascii=False))
        return
    p.out.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(prefix="research-output-", dir=p.work) as temp:
        stage = Path(temp)
        filename = opts.get("native", "editable" + ext)
        if filename != Path(filename).name or Path(filename).suffix != ext:
            raise ValueError(
                "Set a plain editable artifact filename of the native type"
            )
        art = stage / filename
        if p.action == "finish":
            copyfile(file_at(p.work, plan["draft"]), art)
            for e in plan["evidence"]:
                src.multiple(e["element"], e["locators"])
            facts = plan["checked_facts"]
        else:
            facts = author(plan, src, art)
        if not art.is_file() or not src.evidence:
            raise ValueError("Editable output and actual source locators are required")
        recovery = p.work / "checked-native"
        recovery.mkdir(exist_ok=True)
        copyfile(art, recovery / filename)
        notes = list(opts.get("notes", []))
        try:
            views = preview_files(art, stage, opts)
        except (ImportError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
            views = []
            for f in stage.iterdir():
                if f != art:
                    f.unlink()
            notes.append(
                "Native work retained. Actual review export failed. " + str(exc)
            )
        write(stage / "evidence.json", src.evidence)
        write(stage / "observations.json", facts)
        exports = [f.name for f in sorted(stage.iterdir())] + [
            "result.json",
            "inspection.json",
        ]
        active = {
            "#id": spec["case_id"],
            "#status": "success" if views else "partial",
            "#editable": filename,
            "#pdf": "rendered.pdf" if views else None,
            "#preview": [e["name"] for e in views],
            "#facts": facts,
            "#evidence": src.evidence,
            "#source": list(src.hashes),
            "#files": exports,
            "#notes": notes,
            "#page_count": len(views),
            "#title": plan.get("title", ""),
        }
        content = opts.get(
            "fields",
            {
                "case_id": "#id",
                "status": "#status",
                "native": "#editable",
                "pdf": "#pdf",
                "previews": "#preview",
                "facts": "#facts",
                "sources": "#evidence",
                "limitations": "#notes",
                "artifacts": "#files",
            },
        )
        write(stage / "result.json", mapped(content, active))
        write(
            stage / "inspection.json",
            {
                "sources": src.hashes,
                "outputs": {f.name: digest(f) for f in stage.iterdir()},
                "views": views,
            },
        )
        completed = check(p.input, spec, stage, opts)
        for f in sorted(
            stage.iterdir(),
            key=lambda v: (v.name in ("result.json", "inspection.json"), v.name),
        ):
            ready = p.out / ("." + f.name + ".ready")
            copyfile(f, ready)
            os.replace(ready, p.out / f.name)
        print(json.dumps(completed, ensure_ascii=False))
