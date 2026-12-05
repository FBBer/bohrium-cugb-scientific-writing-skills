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
from pptx import Presentation

ppt = Presentation(next(out.glob("*.pptx")))
assert obj["seconds"] == 90 and len(ppt.slides) == len(pages) == 3
chart = next(a.chart for a in ppt.slides[1].shapes if a.has_chart)
assert list(chart.series[1].values) == [12, 9, 11]
assert any(s.has_text_frame and "9 / 12" in s.text for s in ppt.slides[0].shapes)
assert any(s.has_table for s in ppt.slides[2].shapes)
assert all(s.notes_slide.notes_text_frame.text.strip() for s in ppt.slides)
print("Teaching case independently verified.")
