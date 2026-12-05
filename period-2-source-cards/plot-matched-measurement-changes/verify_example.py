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
values = obj["units"]
assert values["A01"]["delta"] == 1 and values["A02"]["delta"] == 0
assert math.isclose(values["A03"]["delta"], -1.3)
assert values["A05"]["b"] is None and values["A05"]["delta"] is None
assert obj["complete_pairs"] == 6
print("Teaching case independently verified.")
