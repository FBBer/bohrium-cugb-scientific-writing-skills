"""Construct a labeled synthetic microscopy field without an external image download."""

from PIL import Image, ImageDraw
from pathlib import Path


def prepare(path):
    img = Image.new("RGB", (600, 360), "#e4e3d2")
    g = ImageDraw.Draw(img)
    grains = [
        ([(0, 0), (210, 0), (203, 71), (79, 166), (0, 140)], "#98ab9b"),
        ([(211, 0), (466, 0), (447, 106), (366, 180), (203, 71)], "#dbbba1"),
        ([(466, 0), (600, 0), (600, 122), (447, 106)], "#a3bdc0"),
        ([(0, 140), (79, 166), (139, 281), (79, 360), (0, 360)], "#8eaaa4"),
        ([(79, 166), (203, 71), (366, 180), (363, 263), (139, 281)], "#c4cdb5"),
        (
            [(447, 106), (600, 122), (600, 360), (521, 359), (363, 263), (366, 180)],
            "#c9b7a2",
        ),
        ([(139, 281), (363, 263), (521, 359), (79, 360)], "#b1b7bd"),
    ]
    for pts, col in grains:
        g.polygon(pts, fill=col, outline="#6c7c71", width=2)
    for j in range(8):
        x = 248 + j * 10
        g.line(
            [(x, 124 + (j % 3) * 4), (x + 15, 146 + (j % 3) * 4)],
            fill="#abb593",
            width=2,
        )
    img.save(Path(path) / "field.png")
