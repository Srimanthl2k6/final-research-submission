"""Render every submission page and produce private contact sheets for review."""
import argparse
from pathlib import Path
import subprocess
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw, ImageOps


def verify_bounds(pdf):
    result = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"], check=True, capture_output=True)
    root = ET.fromstring(result.stdout)
    pages = root.findall(".//{*}page")
    for index, page in enumerate(pages, 1):
        width, height = map(float, (page.attrib["width"], page.attrib["height"]))
        for word in page.findall(".//{*}word"):
            left, top, right, bottom = (float(word.get(key)) for key in
                                       ("xMin", "yMin", "xMax", "yMax"))
            if not (5 < left < right < width - 5 and 5 < top < bottom < height - 5):
                raise ValueError((pdf.name, index, word.text, left, top, right, bottom))


def contact(cards, target, prefix):
    for start in range(0, len(cards), 8):
        selection = cards[start:start + 8]
        columns = 4
        cell_w, cell_h = 275, 390
        canvas = Image.new("RGB", (columns * cell_w, ((len(selection) + 3) // 4) * cell_h),
                           "#dbe4eb")
        draw = ImageDraw.Draw(canvas)
        for index, (label, page) in enumerate(selection):
            y, x = divmod(index, columns)
            with Image.open(page) as file:
                thumb = ImageOps.contain(file.convert("RGB"), (cell_w - 18, cell_h - 34))
            tx, ty = x * cell_w + (cell_w - thumb.width) // 2, y * cell_h + 22
            draw.text((x * cell_w + 9, y * cell_h + 4), label[:38], fill="#142840")
            canvas.paste(thumb, (tx, ty))
        canvas.save(target / f"{prefix}-{start // 8 + 1:02}.png")


def render(release, destination):
    destination.mkdir(parents=True, exist_ok=True)
    outputs = {None: [], "report": [], "figures": []}
    for name in sorted(release.rglob("*.pdf")):
        if name.name == "Original-Questionnaire.pdf":
            continue
        group = ("figures" if name.parent.name == "Figures" else
                 "report" if name.name == "Research-Report.pdf" else None)
        verify_bounds(name)
        folder = destination / ("pages-" + name.stem)
        folder.mkdir(exist_ok=True)
        subprocess.run(["pdftoppm", "-r", "105", "-png", str(name), str(folder / "page")],
                       check=True)
        for index, picture in enumerate(sorted(folder.glob("page-*.png")), 1):
            outputs[group].append((f"{name.stem} · {index}", picture))
    for group, cards in outputs.items():
        contact(cards, destination, group or "standalone")
        print(f"{group or 'standalone'}: {len(cards)} pages rendered")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    parser.add_argument("private_review_directory", type=Path)
    args = parser.parse_args()
    render(args.release, args.private_review_directory)


if __name__ == "__main__":
    main()
