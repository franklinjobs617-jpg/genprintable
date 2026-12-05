"""Build previews and the worksheets-only pilot pack from the existing printable PDFs."""
from pathlib import Path

import fitz
from PIL import Image, ImageDraw


SHEETS = Path(__file__).resolve().parents[1] / "printable-pdf" / "worksheets"
INK = "#116b64"
ACCENT = "#b25a31"


def raster(page, bounds, scale, *, transparent=False):
    pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), clip=bounds, alpha=transparent)
    return Image.frombytes("RGBA" if transparent else "RGB", (pix.width, pix.height), pix.samples)


def art_previews():
    bounds = fitz.Rect(39, 196, 557, 778)
    with fitz.open(SHEETS / "tidewatch-lighthouse-a4.pdf") as document:
        for page, suffix in zip(document, ("dots", "finished")):
            raster(page, bounds, 1.35).save(
                SHEETS / f"tidewatch-view-{suffix}.webp", quality=88
            )

    for slug in ("ginkgo-fan", "lantern-moth", "deco-theatre"):
        with fitz.open(SHEETS / f"{slug}-a4.pdf") as document:
            answer = document[1]
            paths = [path["rect"] for path in answer.get_drawings()[1:]]
            crop = fitz.Rect(paths[0])
            for bounds in paths[1:]:
                crop |= bounds
            crop += (-12, -12, 12, 12)
            raster(answer, crop, 1, transparent=True).save(
                SHEETS / f"{slug}-art.webp", quality=91
            )


def teaching_images():
    with fitz.open(SHEETS / "tidewatch-lighthouse-a4.pdf") as document:
        puzzle = document[0]
        dots = [path["rect"].tl + (path["rect"].br - path["rect"].tl) / 2
                for path in puzzle.get_drawings() if path["type"] == "f"]

        def mark(crop, steps, focus, name):
            bounds = fitz.Rect(crop)
            scale = 4
            image = raster(puzzle, bounds, scale)
            draw = ImageDraw.Draw(image)

            def position(number):
                point = dots[number - 1]
                return ((point.x - bounds.x0) * scale, (point.y - bounds.y0) * scale)

            for step in steps:
                draw.line([position(number) for number in step], fill=INK, width=5, joint="curve")
                for number in step:
                    x, y = position(number)
                    draw.ellipse((x - 4, y - 4, x + 4, y + 4), fill=INK)
            x, y = position(focus)
            draw.ellipse((x - 9, y - 9, x + 9, y + 9), outline=ACCENT, width=3)
            image.save(SHEETS / f"tidewatch-guide-{name}.webp", quality=94)

        # Exactly the closing segment of track 1 and the start of the door.
        mark((166, 507, 300, 609), ((108, 109, 1), (110, 111)), 110, "close")
        # Last visible segment of the open 196–247 wave.
        mark((474, 622, 551, 687), ((242, 243, 244, 245, 246, 247),), 247, "stop")


def landmark_previews():
    # Each detail uses the same rectangle on the worksheet and answer pages.
    crops = {
        "tower": ((108, 177, 487, 653), (211, 525, 384, 646)),
        "bridge": ((65, 278, 530, 561), (184, 388, 410, 470)),
    }
    for name, (overview, detail) in crops.items():
        with fitz.open(SHEETS / f"{name}.pdf") as document:
            puzzle, answer = document
            raster(puzzle, fitz.Rect(overview), 1.6).save(
                SHEETS / f"landmark-{name}-worksheet.webp", quality=91
            )
            for page, state in ((puzzle, "puzzle"), (answer, "answer")):
                raster(page, fitz.Rect(detail), 3).save(
                    SHEETS / f"landmark-{name}-detail-{state}.webp", quality=93
                )


def worksheets_only():
    for size in ("a4", "letter"):
        with fitz.open(SHEETS / f"adult-dot-to-dot-pack-{size}.pdf") as pack:
            with fitz.open() as subset:
                subset.insert_pdf(pack, from_page=0, to_page=2)
                subset.set_metadata({
                    "title": "Adult Connect-the-Dots Pack – Worksheets Only",
                    "author": "GenPrintable",
                })
                subset.save(
                    SHEETS / f"adult-dot-to-dot-worksheets-{size}.pdf",
                    garbage=4,
                    deflate=True,
                    no_new_id=True,
                    use_objstms=1,
                )


if __name__ == "__main__":
    art_previews()
    teaching_images()
    landmark_previews()
    worksheets_only()
