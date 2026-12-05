"""Make a case-specific native artifact using a plan developed from the actual inputs."""

import argparse, json, tempfile
from pathlib import Path
from casework import js, write, scan, verify, Evidence, deliver


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("inspect", "build", "check"))
    p.add_argument("--input", type=Path, default=Path("/input"))
    p.add_argument("--out", type=Path, default=Path("/app/output"))
    p.add_argument("--plan", type=Path, default=Path("/app/work/plan.json"))
    p.add_argument("--inventory", type=Path, default=Path("/app/work/inventory.json"))
    p.add_argument("--schema", type=Path)
    a = p.parse_args()
    if a.action == "inspect":
        write(a.inventory, scan(a.input))
        print(a.inventory)
        return
    if a.action == "check":
        print(json.dumps(verify(a.input, a.out, a.schema), ensure_ascii=False))
        return
    plan = js(a.plan)
    ev = Evidence(a.input)
    delivery = dict(plan.get("delivery", {}))
    delivery.setdefault(
        "summary",
        plan.get("title", plan.get("audience", "Case-specific editable artifact")),
    )
    if a.schema:
        delivery["schema"] = str(a.schema)
    from abstract import build as build
    from drawing import edit_svg

    if plan.get("original") and "edits" in plan:
        build = edit_svg
    if plan.get("figure") and "edits" not in plan:
        from abstract_figure import build
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "drawing.svg"
        changes = build(a.input, f, plan, ev)
        res = deliver(a.input, a.out, f, ev, changes, delivery)
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        raise SystemExit(str(e))
