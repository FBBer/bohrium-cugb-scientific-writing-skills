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
assert obj["associated_instrument"] == "display"
assert len(obj["connections"]) == 3 and len(obj["calibration_readings"]) == 7
assert [(a, b) for a, b, _ in obj["calibration_readings"]][::6] == [
    (0, 1.02),
    (90, 0.02),
]
print("Teaching case independently verified.")
