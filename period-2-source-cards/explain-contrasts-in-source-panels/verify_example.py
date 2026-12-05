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
from statistics import linear_regression
from csv import DictReader

plan = json.loads((here / "example/plan.json").read_text())
with (root / "input" / plan["data"]["file"]).open() as fp:
    data = list(DictReader(fp))
for spec in plan["panels"]:
    arr = obj["statistics"][spec["label"]]
    slope = linear_regression(
        [float(r[spec["x"]]) for r in data], [float(r[spec["y"]]) for r in data]
    ).slope
    assert arr["n"] == len(data) == 6 and math.isclose(arr["slope"], slope)
print("Teaching case independently verified.")
