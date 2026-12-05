"""Build original companion worksheets, print packs and worksheet-derived previews."""

import fitz
from PIL import Image
from reportlab.lib.pagesizes import A4, letter

from build_printables import OUT, dot_sheet, polygon, save

SAILBOAT = polygon([
    (-.95, -.28), (-.64, -.58), (.61, -.58), (.94, -.28), (.18, -.28),
    (.18, .72), (-.56, -.18), (-.02, -.18), (-.02, -.28),
])
GATE = polygon([
    (0, .95), (.42, .84), (.74, .57), (.91, .19), (.89, -.22),
    (.77, -.53), (.91, -.65), (.91, -.79), (-.91, -.79),
    (-.91, -.65), (-.77, -.53), (-.89, -.22), (-.91, .19),
    (-.74, .57), (-.42, .84),
])
OPENING = polygon([
    (0, .65), (.26, .57), (.46, .39), (.56, .14), (.54, -.15),
    (.42, -.38), (.42, -.57), (-.42, -.57), (-.42, -.38),
    (-.54, -.15), (-.56, .14), (-.46, .39), (-.26, .57),
])
LANTERN = polygon([
    (0, .91), (.20, .86), (.29, .58), (.54, .49), (.51, -.42),
    (.63, -.56), (.63, -.70), (-.63, -.70), (-.63, -.56),
    (-.51, -.42), (-.54, .49), (-.29, .58), (-.20, .86),
])
PANE = polygon([(0, .38), (.31, .09), (.28, -.23), (0, -.42), (-.28, -.23), (-.31, .09)])


def pack(slug, pages):
    for name, size in [('a4', A4), ('letter', letter)]:
        with fitz.open() as result:
            for source, index in pages:
                with fitz.open(OUT / f'{source}.pdf') as original:
                    if name == 'a4':
                        result.insert_pdf(original, from_page=index, to_page=index)
                    else:
                        page = result.new_page(width=size[0], height=size[1])
                        page.show_pdf_page(page.rect, original, index)
            result.set_metadata({'title': slug.replace('-', ' ').title(), 'author': 'GenPrintable'})
            result.save(OUT / f'{slug}-{name}.pdf', deflate=True, garbage=4, no_new_id=True)


def view(slug, source, index, crop):
    with fitz.open(OUT / f'{source}.pdf') as original:
        pix = original[index].get_pixmap(matrix=fitz.Matrix(1.22, 1.22), clip=fitz.Rect(*crop), alpha=False)
        Image.frombytes('RGB', (pix.width, pix.height), pix.samples).save(OUT / f'{slug}.webp', quality=86)


if __name__ == '__main__':
    save('alphabet-sailboat', lambda c: dot_sheet(c, 'Lowercase Sailboat', [(SAILBOAT, 26, 1)], lowercase=True))
    save('moon-gate', lambda c: dot_sheet(c, 'Moon Gate', [(GATE, 96, 1), (OPENING, 40, 1)]))
    save('midnight-lantern', lambda c: dot_sheet(c, 'Midnight Lantern', [(LANTERN, 58, 1), (PANE, 20, 1)]))
    for name, items in [
        ('alphabet-dot-to-dot-pack', ['alphabet-star', 'alphabet-tree', 'alphabet-sailboat']),
        ('adult-dot-to-dot-art-pack', ['rosette', 'tide', 'moon-gate']),
        ('halloween-dot-to-dot-pack', ['ghost', 'bat', 'midnight-lantern']),
    ]:
        pack(name, [(item, index) for index in (0, 1) for item in items])
    pack('halloween-maze-starter-and-challenge', [
        ('halloween-mazes', i) for i in (0, 22, 1, 23)
    ])
    view('alphabet-sailboat-detail', 'alphabet-sailboat', 0, (68, 240, 534, 586))
    view('alphabet-sailboat-answer', 'alphabet-sailboat', 1, (68, 240, 534, 586))
    view('moon-gate-detail', 'moon-gate', 0, (63, 190, 532, 639))
    view('moon-gate-answer', 'moon-gate', 1, (63, 190, 532, 639))
    view('midnight-lantern-detail', 'midnight-lantern', 0, (141, 204, 454, 623))
    view('midnight-lantern-answer', 'midnight-lantern', 1, (141, 204, 454, 623))
    view('halloween-maze-pumpkin-detail', 'halloween-mazes', 0, (54, 179, 540, 779))
    view('halloween-maze-owl-detail', 'halloween-mazes', 22, (54, 179, 540, 779))
