"""Inspect the original materials, build a native deck and verify case-specific evidence and rendered pages."""

import argparse, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
from core import *


def render(deck, stage, dpi):
    import pymupdf

    if not 72 <= dpi <= 360:
        raise ValueError("Choose a legible preview resolution between 72 and 360 dpi.")
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        raise ValueError(
            "LibreOffice or soffice is unavailable for exporting the editable presentation."
        )
    with tempfile.TemporaryDirectory() as tmp:
        profile = Path(tmp) / "profile"
        if shutil.which("fc-match"):
            fp = Path(
                subprocess.check_output(
                    ["fc-match", "-f", "%{file}", "sans-serif:lang=zh-cn"], text=True
                ).strip()
            )
            if fp.is_file():
                fontdir = profile / "user/fonts"
                fontdir.mkdir(parents=True)
                shutil.copyfile(fp, fontdir / fp.name)
        p = subprocess.run(
            [
                exe,
                "-env:UserInstallation=" + profile.as_uri(),
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(stage),
                str(deck),
            ],
            text=True,
            capture_output=True,
            timeout=110,
        )
        if p.returncode:
            raise ValueError("PDF export failed: " + p.stderr[-180:])
    info = []
    with pymupdf.open(stage / "presentation.pdf") as pdf:
        for n, pg in enumerate(pdf, 1):
            text = pg.get_text()
            han = lambda v: 0x3400 <= v <= 0x9FFF
            expected = {ord(c) for c in text if han(ord(c))}
            drawn = {c[0] for s in pg.get_texttrace() for c in s["chars"] if c[1] > 0 and han(c[0])}
            if expected - drawn:
                raise ValueError("Visible Chinese glyphs are missing on page " + str(n))
            img = pg.get_pixmap(dpi=dpi, alpha=False)
            name = f"page-{n:02d}.png"
            img.save(stage / name)
            info.append(
                {
                    "page": n,
                    "png": name,
                    "pixels": [img.width, img.height],
                    "page_points": [pg.rect.width, pg.rect.height],
                    "fonts": sorted({f[3] for f in pg.get_fonts()}),
                    "text": text,
                }
            )
    return info


def schema(case, override):
    if override:
        return readj(override)
    c = case.get("output_contract")
    if isinstance(c, dict):
        s = c.get("schema", c.get("json_schema", c))
        if isinstance(s, dict) and any(
            k in s for k in ("type", "properties", "required", "oneOf", "anyOf", "allOf", "$ref")
        ):
            return s
        c = c.get("required_fields", c.get("fields", c))
        if isinstance(c, dict) and c and all(k.isidentifier() for k in c):
            c = list(c)
    if isinstance(c, list) and c:
        names = [x if isinstance(x, str) else x.get("name") for x in c]
        if all(isinstance(x, str) and x.isidentifier() for x in names):
            return {"type": "object", "required": names}
    raise ValueError(
        "Read the original output contract. For prose or a referenced schema, supply its JSON Schema through --schema."
    )


def expanded(spec, m):
    if isinstance(spec, str) and spec in m:
        return m[spec]
    if isinstance(spec, list):
        return [expanded(x, m) for x in spec]
    if isinstance(spec, dict):
        return {k: expanded(v, m) for k, v in spec.items()}
    return spec


def validate(root, out, over=None):
    from pptx import Presentation
    import jsonschema

    c = readj(original(root, "case.json"))
    r = readj(out / "result.json")
    s = schema(c, over)
    validator = jsonschema.validators.validator_for(s)
    validator.check_schema(s)
    validator(s).validate(r)
    if "case_id" in r and "case_id" in c and r["case_id"] != c["case_id"]:
        raise ValueError("Wrong original case identifier.")
    manifest = readj(out / "artifacts.json")
    for name, h in manifest["files"].items():
        if H(original(out, name).read_bytes()) != h:
            raise ValueError("Artifact changed after verification: " + name)
    pr = Presentation(out / "presentation.pptx")
    for page in pr.slides:
        for sh in page.shapes:
            if sh.has_chart or sh.has_table:
                dims = (sh.left, sh.top, sh.width, sh.height)
                if any(v is None for v in dims) or min(dims[2:]) <= 0:
                    raise ValueError("Native table or chart has no editable bounds.")
    pages = readj(out / "rendered.json")["pages"]
    if not manifest["limits"] and (len(pr.slides) != len(pages) or not pages):
        raise ValueError("Native and rendered page counts disagree.")
    return {
        "schema": "valid",
        "status": "partial" if manifest["limits"] else "success",
        "slides": len(pr.slides),
        "rendered_pages": len(pages),
    }


def emit(args, stage):
    plan = readj(args.plan)
    c = readj(original(args.input, "case.json"))
    mode = plan["operation"]
    allowed = readj(Path(__file__).with_name("modes.json"))
    if mode not in allowed:
        raise ValueError("This operation is not covered by the selected skill.")
    if mode == "compose":
        from seminar import build as op
    elif mode == "edit":
        from native_edits import edit as op
    else:
        from migration import bindings as op
    evidence = op(args.input, plan, stage)
    limits = list(plan.get("limits", []))
    native = stage / "presentation.pptx"
    from pptx import Presentation

    slides = len(Presentation(native).slides)
    if slides < 1:
        raise ValueError("No native slides.")
    if "slide_count" in plan and plan["slide_count"] != slides:
        raise ValueError("Actual page count differs from original task.")
    try:
        pages = render(native, stage, int(plan.get("dpi", 135)))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
        pages = []
        limits.append(str(e))
    if mode == "edit" and pages and plan.get("column_checks"):
        from native_edits import audit_columns

        writej(
            stage / "rendered-column-checks.json",
            audit_columns(native, stage / "presentation.pdf", plan["column_checks"]),
        )
    for i, expected in enumerate(plan.get("visible", []) if pages else []):
        if i >= len(pages):
            raise ValueError("No such page in final PDF.")
        txt = "".join(pages[i]["text"].split())
        for phrase in expected:
            if "".join(phrase.split()) not in txt:
                raise ValueError(f"Expected visible text missing on page {i + 1}: " + phrase)
    writej(stage / "rendered.json", {"pages": pages, "dpi": plan.get("dpi", 135)})
    writej(stage / "evidence.json", evidence)
    writej(stage / "edit-plan.json", plan)
    mapfile = {
        "compose": "page-map.json",
        "edit": "object-changes.json",
        "adapt": "layout-map.json",
    }[mode]
    hashes = {p.name: H(p.read_bytes()) for p in sorted(stage.iterdir()) if p.is_file()}
    writej(
        stage / "artifacts.json",
        {"native": "presentation.pptx", "operation": mode, "files": hashes, "limits": limits},
    )
    vals = {
        "@case_id": c.get("case_id"),
        "@native": native.name,
        "@status": "partial" if limits else "success",
        "@files": sorted(hashes),
        "@evidence": evidence,
        "@limits": limits,
        "@map": readj(stage / mapfile),
        "@pages": slides,
    }
    template = plan.get(
        "result",
        {
            "case_id": "@case_id",
            "status": "@status",
            "main_result": {"file": "@native", "pages": "@pages"},
            "artifacts": "@files",
            "sources": "@evidence",
            "uncertainty": "@limits",
            "change_records": "@map",
        },
    )
    writej(stage / "result.json", expanded(template, vals))


def main():
    pa = argparse.ArgumentParser(description=__doc__)
    pa.add_argument("action", choices=["inspect", "build", "check"])
    pa.add_argument("--input", type=Path, default=Path("/input"))
    pa.add_argument("--out", type=Path, default=Path("/app/output"))
    pa.add_argument("--plan", type=Path, default=Path("/app/work/plan.json"))
    pa.add_argument("--schema", type=Path)
    pa.add_argument("--inventory", type=Path)
    a = pa.parse_args()
    if a.action == "inspect":
        files = inventory(a.input)
        result = {"files": files, "case": readj(original(a.input, "case.json"))}
        if a.inventory:
            a.inventory.parent.mkdir(parents=True, exist_ok=True)
            writej(a.inventory, result)
            result = {"inventory": str(a.inventory), "files": len(files)}
    elif a.action == "check":
        result = validate(a.input, a.out, a.schema)
    else:
        a.out.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=a.out.parent) as t:
            stage = Path(t)
            emit(a, stage)
            previous = (
                readj(a.out / "artifacts.json")["files"]
                if (a.out / "artifacts.json").exists()
                else {}
            )
            # Retain the native deliverable if a prose contract needs further mapping on the first build.
            try:
                result = validate(a.input, stage, a.schema)
            except Exception:
                if not (a.out / "presentation.pptx").exists():
                    for p in stage.iterdir():
                        shutil.copy2(p, a.out / p.name)
                raise
            for p in stage.iterdir():
                os.replace(p, a.out / p.name)
            for n, h in previous.items():
                p = a.out / n
                if (
                    n not in readj(a.out / "artifacts.json")["files"]
                    and p.parent == a.out
                    and p.is_file()
                    and H(p.read_bytes()) == h
                ):
                    p.unlink()
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(str(e), file=sys.stderr)
        raise SystemExit(2)
