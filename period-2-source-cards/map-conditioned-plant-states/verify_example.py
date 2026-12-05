"""Check a completed run of the offline teaching case against its source."""

import json, math, sys
from pathlib import Path
import pymupdf

root = Path(sys.argv[1])
here = Path(__file__).resolve().parent
out = root / "output"
obj = json.loads((out / "objects.json").read_text())
pages = json.loads((out / "render.json").read_text())
assert json.loads((out / "result.json").read_text())["status"] == "success"
with pymupdf.open(out / "figure.pdf") as doc:
    assert len(doc) == len(pages) > 0
assert all((out / r["png"]).stat().st_size > 1000 for r in pages)
assert len(obj["observations"]) == 3
assert [x["kind"] for x in obj["edges"]] == ["observed-later", "observed-later"]
assert {x["state"] for x in obj["observations"]} == {"changed", "stable", "unmeasured"}
print("Teaching case independently verified.")
