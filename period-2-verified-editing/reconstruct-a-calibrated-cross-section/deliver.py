"""Use an exact result contract and deliver editable material with real previews."""

from argparse import ArgumentParser
from pathlib import Path
from shutil import copyfile, which
from tempfile import TemporaryDirectory
import json
import os
import subprocess

from materials import Materials, actual_file, digest, dump, load


def contract(case, setup):
    if "schema" in setup:
        return setup["schema"]
    x = case.get("output_contract")
    if isinstance(x, dict):
        for key in ("schema", "json_schema"):
            if key in x and isinstance(x[key], dict):
                return x[key]
        if any(
            k in x
            for k in (
                "$ref",
                "properties",
                "required",
                "oneOf",
                "anyOf",
                "allOf",
                "type",
            )
        ):
            return x
        x = x.get("required_fields", x.get("fields"))
    if isinstance(x, list):
        return {
            "type": "object",
            "required": [f if isinstance(f, str) else f["name"] for f in x],
        }
    raise ValueError("Describe the original prose output contract as output.schema")


def substitute(x, facts):
    if isinstance(x, str):
        return facts.get(x, x)
    if isinstance(x, dict):
        return {k: substitute(v, facts) for k, v in x.items()}
    if isinstance(x, list):
        return [substitute(v, facts) for v in x]
    return x


def native_pdf(editable, dest, options):
    if editable.suffix == ".svg":
        from lxml import etree as xml

        tree = xml.parse(
            str(editable), xml.XMLParser(resolve_entities=False, no_network=True)
        )
        for el in tree.iter():
            if not isinstance(el.tag, str):
                continue
            if xml.QName(el).localname == "script":
                raise ValueError("The research diagram must be plain editable artwork")
            for k, v in el.attrib.items():
                if xml.QName(k).localname == "href" and not v.startswith(
                    ("#", "data:image/")
                ):
                    raise ValueError("Embed referenced artwork before export")
        inkscape = which("inkscape")
        if inkscape:
            try:
                subprocess.run(
                    [
                        inkscape,
                        str(editable),
                        "--export-type=pdf",
                        f"--export-filename={dest}",
                    ],
                    check=True,
                    capture_output=True,
                    timeout=65,
                )
            except (OSError, subprocess.SubprocessError):
                pass
        if not dest.is_file():
            import cairosvg

            cairosvg.svg2pdf(url=str(editable), write_to=str(dest))
        if options.get("eps"):
            import cairosvg

            cairosvg.svg2eps(url=str(editable), write_to=str(dest.with_suffix(".eps")))
        return
    tool = which("soffice") or which("libreoffice")
    if not tool:
        raise RuntimeError("LibreOffice is required to render the actual slides")
    with TemporaryDirectory(prefix="scientific-slide-export-") as temp:
        directory = Path(temp)
        profile = directory / "render"
        if which("fc-match"):
            try:
                p = Path(
                    subprocess.check_output(
                        ["fc-match", "-f", "%{file}", "sans-serif:lang=zh-cn"],
                        text=True,
                        timeout=4,
                    ).strip()
                )
                if p.is_file():
                    fonts = profile / "user" / "fonts"
                    fonts.mkdir(parents=True, exist_ok=True)
                    copyfile(p, fonts / p.name)
            except (OSError, subprocess.SubprocessError):
                pass
        subprocess.run(
            [
                tool,
                f"-env:UserInstallation={profile.as_uri()}",
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(directory),
                str(editable),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )
        produced = directory / (editable.stem + ".pdf")
        if not produced.is_file():
            raise RuntimeError("Office export produced no verifiable PDF")
        copyfile(produced, dest)


def render(native, folder, options):
    import pymupdf

    resolution = int(options.get("dpi", 180))
    if not 72 <= resolution <= 900:
        raise ValueError("Select an output resolution between 72 and 900 dpi")
    pdf = folder / "rendered.pdf"
    native_pdf(native, pdf, options)
    views = []
    with pymupdf.open(pdf) as doc:
        if native.suffix == ".pptx":
            from pptx import Presentation

            if len(Presentation(native).slides) != len(doc):
                raise ValueError("The PDF does not contain all original slide pages")
        if len(doc) == 0:
            raise ValueError("The actual render was empty")
        for i, page in enumerate(doc, start=1):
            pix = page.get_pixmap(dpi=resolution, alpha=False)
            name = f"view-{i:02}.png"
            pix.save(folder / name)
            if options.get("tiff"):
                from PIL import Image

                with Image.open(folder / name) as im:
                    im.save(
                        folder / f"view-{i:02}.tif",
                        dpi=(resolution, resolution),
                        compression="tiff_lzw",
                    )
            views.append(
                {
                    "page": i,
                    "name": name,
                    "dpi": resolution,
                    "pixels": [pix.width, pix.height],
                    "page_pt": [page.rect.width, page.rect.height],
                    "searchable_text": page.get_text(),
                }
            )
    return views


def check(folder, source, case, profile):
    from jsonschema import Draft202012Validator

    result = load(folder / "result.json")
    if case.get("case_id") != result.get("case_id"):
        raise ValueError("Use the real case_id delivered with the input")
    Draft202012Validator(contract(case, profile)).validate(result)
    proof = load(folder / "inspection.json")
    for owner, files in ((source, proof["sources"]), (folder, proof["outputs"])):
        for name, expected in files.items():
            if digest(actual_file(owner, name)) != expected:
                raise ValueError(f"Artifact changed after export: {name}")
    return {
        "case_id": result["case_id"],
        "status": result.get("status"),
        "pages": len(proof["views"]),
    }


def main(engine, ext):
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("scan", "build", "finish", "check"))
    cli.add_argument("--input", type=Path, default=Path("/input"))
    cli.add_argument("--work", type=Path, default=Path("/app/work"))
    cli.add_argument("--out", type=Path, default=Path("/app/output"))
    cli.add_argument("--plan", type=Path)
    p = cli.parse_args()
    p.work.mkdir(exist_ok=True, parents=True)
    if p.operation == "scan":
        files = sorted(i for i in p.input.rglob("*") if i.is_file())
        inventory = []
        for f in files:
            relative = f.relative_to(p.input).as_posix()
            path = actual_file(p.input, relative)
            inventory.append(
                {
                    "original": relative,
                    "bytes": path.stat().st_size,
                    "sha256": digest(path),
                }
            )
        dump(p.work / "original-files.json", inventory)
        print(len(inventory), "original files")
        return
    source = Materials(p.input)
    case = load(source.path("case.json"))
    if not case.get("case_id"):
        raise ValueError("Original case_id missing")
    if (p.input / "task.md").is_file():
        source.path("task.md")
    plan = load(p.plan or p.work / "plan.json")
    opts = plan.get("output", {})
    if p.operation == "check":
        print(json.dumps(check(p.out, p.input, case, opts), ensure_ascii=False))
        return
    p.out.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(prefix="checked-export-", dir=p.work) as scratch:
        folder = Path(scratch)
        native = opts.get("native", f"editable{ext}")
        if Path(native).name != native or Path(native).suffix != ext:
            raise ValueError("Choose the native extension and a plain filename")
        art = folder / native
        if p.operation == "finish":
            copyfile(actual_file(p.work, plan["artwork"]), art)
            for i in plan["evidence"]:
                source.sources(i["object"], i["source"])
            known = plan["verified_facts"]
        else:
            known = engine(plan, source, art)
        if not art.is_file() or not source.evidence:
            raise ValueError("Save real editable artwork and original evidence")
        draft = p.work / "review"
        draft.mkdir(exist_ok=True)
        copyfile(art, draft / native)
        limitations = list(opts.get("limits", []))
        try:
            previews = render(art, folder, opts)
        except (ImportError, OSError, RuntimeError, subprocess.SubprocessError) as e:
            previews = []
            limitations.append(f"Native artwork retained. Render did not complete. {e}")
            for f in folder.iterdir():
                if f != art:
                    f.unlink()
        dump(folder / "evidence.json", source.evidence)
        dump(folder / "observations.json", known)
        checks = ["result.json", "inspection.json"]
        exports = [f.name for f in sorted(folder.iterdir())] + checks
        data = {
            "@case": case["case_id"],
            "@status": "success" if previews else "partial",
            "@editable": native,
            "@pdf": "rendered.pdf" if previews else None,
            "@previews": [v["name"] for v in previews],
            "@pages": len(previews),
            "@evidence": source.evidence,
            "@facts": known,
            "@originals": list(source.hashes),
            "@artifacts": exports,
            "@limits": limitations,
            "@title": plan.get("title", ""),
        }
        format_ = opts.get(
            "result",
            {
                "case_id": "@case",
                "status": "@status",
                "result": {
                    "editable": "@editable",
                    "pdf": "@pdf",
                    "previews": "@previews",
                },
                "observations": "@facts",
                "evidence": "@evidence",
                "limitations": "@limits",
                "artifacts": "@artifacts",
            },
        )
        dump(folder / "result.json", substitute(format_, data))
        dump(
            folder / "inspection.json",
            {
                "sources": source.hashes,
                "outputs": {f.name: digest(f) for f in folder.iterdir()},
                "views": previews,
            },
        )
        verified = check(folder, p.input, case, opts)
        for z in sorted(folder.iterdir(), key=lambda x: (x.name in checks, x.name)):
            final = p.out / z.name
            temporary = p.out / ("." + final.name + ".ready")
            copyfile(z, temporary)
            os.replace(temporary, final)
        print(json.dumps(verified, ensure_ascii=False))
