"""Create the fictional source report distributed with the offline example."""

from pathlib import Path
import csv
import pymupdf


def prepare(source):
    d = Path(source)
    with (d / "panel-data.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    pdf = pymupdf.open()
    page = pdf.new_page(width=595, height=440)
    page.insert_text(
        (55, 47),
        "Bench example: insulating layer and surface temperature",
        fontsize=16,
        color=(0.13, 0.25, 0.22),
    )
    page.insert_text(
        (56, 73), "Synthetic source report", fontsize=11, color=(0.29, 0.40, 0.37)
    )
    a, b = 122, 476
    X = lambda x: a + (b - a) * float(x) / 30
    Y = lambda y: 275 - 15 * float(y)
    for j in (0, 2, 4, 6, 8):
        pt = Y(j)
        page.draw_line((a, pt), (b, pt), color=(0.83, 0.88, 0.85), width=0.72)
        page.insert_text((99, pt + 3), str(j), fontsize=10)
    page.draw_line((a, Y(8)), (a, Y(0)), color=(0.14, 0.29, 0.26), width=1)
    page.draw_line((a, Y(0)), (b, Y(0)), color=(0.14, 0.29, 0.26), width=1)
    for t in (0, 10, 20, 30):
        q = X(t)
        page.insert_text((q - 5, 295), str(t), fontsize=10)
    for j, (s, name, col) in enumerate(
        [
            ("thin", "Thin layer", (0.15, 0.48, 0.40)),
            ("thick", "Thick layer", (0.30, 0.40, 0.59)),
        ]
    ):
        coords = [(X(z["min"]), Y(z[s])) for z in rows]
        page.draw_polyline(coords, color=col, width=1.85)
        for xy in coords:
            page.draw_circle(xy, 3.6, color=col, fill=col)
        x = 342 + 88 * j
        page.draw_line((x, 110), (x + 14, 110), color=col, width=1.7)
        page.insert_text((x + 19, 114), name, color=col, fontsize=10.5)
    page.insert_text((68, 132), "Decrease (°C)", fontsize=11)
    page.insert_text((256, 315), "Time (min)", fontsize=11)
    page.insert_textbox(
        pymupdf.Rect(56, 358, 531, 395),
        "Figure 2. Surface temperature decrease in the same bath by layer thickness (degrees Celsius). Single demonstration at four observation times.",
        fontsize=11,
    )
    pdf.save(d / "report.pdf")
