"""Deliver the actual brief, original evidence, editable file and real rendered previews."""

from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import which, copy2, copyfile
import argparse, json, subprocess, sys, os
from material import load, save, h, source_path, index, Ledger


def render(native, out, dpi):
    import pymupdf

    if not 36 <= dpi <= 1200:
        raise ValueError("Use the requested valid export resolution")
    pdf = out / "figure.pdf"
    if native.suffix == ".svg":
        import cairosvg

        cairosvg.svg2pdf(url=str(native), write_to=str(pdf))
    else:
        from pptx import Presentation

        if not len(Presentation(native).slides):
            raise ValueError("No presentation slides")
        prog = which("soffice") or which("libreoffice")
        if not prog:
            raise RuntimeError("LibreOffice export unavailable")
        with TemporaryDirectory() as d:
            tmp = Path(d)
            profile = tmp / "profile"
            font = which("fc-match")
            if font:
                ff = Path(
                    subprocess.check_output(
                        [font, "-f", "%{file}", "sans-serif:lang=zh-cn"], text=True
                    ).strip()
                )
                if ff.is_file():
                    box = profile / "user/fonts"
                    box.mkdir(parents=True)
                    try:
                        copyfile(ff, box / ff.name)
                    except OSError:
                        pass
            v = subprocess.run(
                [
                    prog,
                    "-env:UserInstallation=" + profile.as_uri(),
                    "--headless",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    str(tmp),
                    str(native),
                ],
                capture_output=True,
                timeout=110,
            )
            if v.returncode or not (tmp / (native.stem + ".pdf")).exists():
                raise RuntimeError("Native slide export failed")
            copy2(tmp / (native.stem + ".pdf"), pdf)
    pages = []
    with pymupdf.open(pdf) as doc:
        if native.suffix == ".pptx" and len(doc) != len(Presentation(native).slides):
            raise ValueError("Export omitted a page")
        for n, page in enumerate(doc, 1):
            v = page.get_pixmap(dpi=dpi, alpha=False)
            p = out / f"page-{n:02}.png"
            v.save(p)
            pages.append(
                {
                    "n": n,
                    "png": p.name,
                    "pixels": [v.width, v.height],
                    "text": page.get_text(),
                    "size_pt": list(page.rect),
                }
            )
    return pages


def fields(case, spec):
    if spec.get("schema"):
        return (
            load(spec["schema"]) if isinstance(spec["schema"], str) else spec["schema"]
        )
    cc = case.get("output_contract")
    if isinstance(cc, dict):
        for key in ["json_schema", "schema"]:
            if isinstance(cc.get(key), dict):
                cc = cc[key]
                break
        if any(
            k in cc
            for k in ("type", "required", "properties", "$ref", "oneOf", "anyOf")
        ):
            return cc
        cc = cc.get("required_fields", cc.get("fields", cc))
        if isinstance(cc, dict) and cc and all(k.isidentifier() for k in cc):
            return {"type": "object", "required": list(cc)}
    if isinstance(cc, list):
        names = [q if isinstance(q, str) else q.get("name") for q in cc]
        return (
            {"type": "object", "required": names}
            if all(isinstance(i, str) and i.isidentifier() for i in names)
            else None
        )
    return None


def substitute(v, items):
    if isinstance(v, dict):
        return {k: substitute(s, items) for k, s in v.items()}
    if isinstance(v, list):
        return [substitute(x, items) for x in v]
    return items[v] if isinstance(v, str) and v in items else v


def check(root, out, spec):
    from jsonschema import validate

    case = load(source_path(root, "case.json"))
    result = load(out / "result.json")
    if result.get("case_id") != case.get("case_id"):
        raise ValueError("Input and output refer to different cases")
    schema = fields(case, spec)
    if schema:
        validate(result, schema)
    elif case.get("output_contract"):
        raise ValueError("Supply a schema for the original prose contract")
    for name, digest in load(out / "files.json").items():
        if h(source_path(out, name)) != digest:
            raise ValueError("Output changed: " + name)
    for name, digest in load(out / "originals.json").items():
        if h(source_path(root, name)) != digest:
            raise ValueError("Original material changed: " + name)
    return {
        "case": case.get("case_id"),
        "status": result.get("status"),
        "rendered_pages": len(load(out / "render.json")),
    }


def main(build=None, ext=".svg"):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("step", choices=("inspect", "build", "finish", "check"))
    ap.add_argument("--input", type=Path, default=Path("/input"))
    ap.add_argument("--work", type=Path, default=Path("/app/work"))
    ap.add_argument("--out", type=Path, default=Path("/app/output"))
    ap.add_argument("--plan", type=Path)
    args = ap.parse_args()
    root = args.input
    out = args.out
    work = args.work
    work.mkdir(exist_ok=True, parents=True)
    out.mkdir(exist_ok=True, parents=True)
    if args.step == "inspect":
        save(work / "materials.json", index(root))
        print(work / "materials.json")
        return
    planpath = args.plan or work / "plan.json"
    plan = load(planpath) if planpath.is_file() else {}
    d = plan.get("delivery", {})
    case = load(source_path(root, "case.json"))
    if args.step == "check":
        print(json.dumps(check(root, out, d), ensure_ascii=False))
        return
    led = Ledger(root)
    led.take(
        "brief",
        {"file": "case.json", "whole": True},
        "case identifier and required output",
    )
    if (root / "task.md").is_file():
        led.take(
            "brief-text", {"file": "task.md", "whole": True}, "original instructions"
        )
    with TemporaryDirectory(dir=out.parent) as tmp:
        st = Path(tmp)
        name = d.get("native_name", "artwork" + ext)
        if Path(name).name != name or Path(name).suffix.lower() != ext:
            raise ValueError("Invalid editable filename")
        native = st / name
        if args.step == "finish":
            copy2(source_path(work, plan["native"]), native)
            changes = plan["verified_changes"]
            for r in plan["evidence"]:
                led.refs(r["target"], r["source"], r.get("role", "evidence"))
        elif plan.get("mode") == "edit-svg":
            from vector import patch

            changes = patch(root, native, plan, led)
        else:
            changes = build(root, native, plan, led)
        if not native.is_file() or not any(
            r["target"] not in ("brief", "brief-text") for r in led.log
        ):
            raise ValueError(
                "An editable output and case-specific evidence are required"
            )
        limits = list(d.get("uncertainty", []))
        pg = []
        try:
            pg = render(native, st, int(d.get("dpi", 144)))
        except (
            ImportError,
            OSError,
            ValueError,
            RuntimeError,
            subprocess.SubprocessError,
        ) as e:
            limits.append(str(e))
        save(st / "render.json", pg)
        save(st / "evidence.json", led.log)
        save(st / "objects.json", changes)
        save(
            st / "originals.json",
            {
                k.relative_to(root.resolve()).as_posix(): v
                for k, v in led.hashes.items()
            },
        )
        for fmt in d.get("additional_formats", []):
            if fmt == "tiff" and pg:
                from PIL import Image

                for page in pg:
                    with Image.open(st / page["png"]) as src:
                        dpi = int(d.get("dpi", 144))
                        im = src.convert("RGB")
                        im.save(
                            st / f"page-{page['n']:02}.tif",
                            compression="tiff_lzw",
                            dpi=(dpi, dpi),
                        )
            elif fmt == "eps" and native.suffix == ".svg":
                import cairosvg

                cairosvg.svg2eps(url=str(native), write_to=str(st / "figure.eps"))
            else:
                limits.append("Unavailable requested additional format: " + str(fmt))
        for alias, name0 in d.get("aliases", {}).items():
            if Path(alias).name != alias or Path(name0).name != name0:
                raise ValueError("Use root-level export names")
            if (st / name0).is_file() and alias != name0:
                copy2(st / name0, st / alias)
        names = sorted(f.name for f in st.iterdir())
        tokens = {
            "$id": case.get("case_id"),
            "$native": name,
            "$pdf": "figure.pdf" if pg else None,
            "$png": [v["png"] for v in pg],
            "$sources": led.log,
            "$changes": changes,
            "$status": "partial" if limits else "success",
            "$limits": limits,
            "$files": names,
            "$pages": len(pg),
            "$summary": d.get("summary", plan.get("title", "")),
        }
        base = {
            "case_id": "$id",
            "status": "$status",
            "main_result": {
                "editable": "$native",
                "pdf": "$pdf",
                "previews": "$png",
                "summary": "$summary",
            },
            "sources": "$sources",
            "artifacts": "$files",
            "change_records": "$changes",
            "uncertainty": "$limits",
        }
        save(st / "result.json", substitute(d.get("result", base), tokens))
        save(st / "files.json", {f.name: h(f) for f in st.iterdir()})
        prior = load(out / "files.json") if (out / "files.json").is_file() else {}
        try:
            res = check(root, st, d)
        except Exception:
            partial = work / "draft-delivery"
            partial.mkdir(exist_ok=True)
            for f in st.iterdir():
                copy2(f, partial / f.name)
            if not (out / "files.json").exists():
                copy2(native, out / name)
            raise
        for f in st.iterdir():
            os.replace(f, out / f.name)
        for old, digest in prior.items():
            loc = out / old
            if (
                Path(old).name == old
                and old not in load(out / "files.json")
                and loc.is_file()
                and h(loc) == digest
            ):
                loc.unlink()
        print(json.dumps(res, ensure_ascii=False))
