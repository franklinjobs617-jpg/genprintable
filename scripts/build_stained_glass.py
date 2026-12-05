"""Build the original 720-dot Stained Glass Courtyard worksheet and previews."""
import math

import fitz
from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, letter
from reportlab.pdfgen.canvas import Canvas

from build_printables import GREEN, INK, OUT, heading, label_position

PANELS = (
    ('Morning Sun', '#d58639', 12, -math.pi / 2),
    ('Evening Star', '#6288ab', 8, -math.pi / 2),
    ('Garden Clover', '#5c977a', 4, -math.pi / 2),
    ('River Current', '#93779d', 6, -math.pi / 3),
)
COUNTS = (68, 67, 45)
LABEL_SIZE = 8.5


def evenly_spaced(vertices, count):
    """Resample each loop at nearly equal distances, retaining the sharp corners."""
    edges = list(zip(vertices, vertices[1:] + vertices[:1]))
    lengths = [math.dist(a, b) for a, b in edges]
    quotas = [length * count / sum(lengths) for length in lengths]
    parts = [max(1, int(q)) for q in quotas]
    while sum(parts) < count:
        parts[max(range(len(parts)), key=lambda i: quotas[i] - parts[i])] += 1
    while sum(parts) > count:
        i = max((i for i, n in enumerate(parts) if n > 1), key=lambda i: parts[i] - quotas[i])
        parts[i] -= 1
    return [
        (a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n)
        for (a, b), n in zip(edges, parts)
        for j in range(n)
    ]


def panel_geometry(page, size):
    width, height = size
    dx, dy = (width - 600) / 2, (height - 792) / 2
    _, _, petals, rotation = PANELS[page]
    frame = [
        (89, 150), (89, 425), (112, 541), (180, 614), (300, 646),
        (420, 614), (488, 541), (511, 425), (511, 150),
        (423, 111), (177, 111),
    ]
    flower = []
    for i in range(petals * 2):
        angle = rotation + math.pi * i / petals
        radius = 150 if i % 2 == 0 else (95 if page in (1, 3) else 116)
        flower.append((300 + radius * math.cos(angle), 428 + 1.05 * radius * math.sin(angle)))
    border = [(129, 205), (178, 250), (241, 224), (300, 252), (359, 224),
              (422, 250), (471, 205), (423, 157), (177, 157)]
    return [
        [(x + dx, y + dy) for x, y in evenly_spaced(vertices, n)]
        for n, vertices in zip(COUNTS, (frame, flower, border))
    ]


def draw_panel(pdf, page, size, answer):
    title, color, _, _ = PANELS[page]
    number = 180 * page + 1
    first, second, third = number, number + COUNTS[0], number + sum(COUNTS[:2])
    help_text = [
        f'Frame {first}–{second - 1}     Emblem {second}–{third - 1}     Border {third}–{number + 179}',
        'Close each track by returning to its circled start. Lift your pencil before the next track.',
    ]
    heading(pdf, title + (' · Answer' if answer else ''), help_text,
            f'Stained Glass Courtyard · Panel {page + 1} · PDF page {page + (5 if answer else 1)}', size)
    tracks = panel_geometry(page, size)
    occupied = []
    all_points = [point for track in tracks for point in track]
    for track_index, track in enumerate(tracks):
        if answer:
            line = pdf.beginPath()
            line.moveTo(*track[0])
            for point in track[1:]:
                line.lineTo(*point)
            line.close()
            pdf.setLineJoin(1)
            pdf.setStrokeColor(GREEN)
            pdf.setLineWidth(2.15)
            pdf.setFillColor(HexColor(('#e1ebe1', color, '#f3e4c3')[track_index]))
            pdf.drawPath(line, fill=1)
        else:
            pdf.setFont('Helvetica', LABEL_SIZE)
            for i, (x, y) in enumerate(track):
                prev, nxt = track[i - 1], track[(i + 1) % len(track)]
                normal = (prev[1] - nxt[1], nxt[0] - prev[0])
                pdf.setFillColor(INK)
                pdf.circle(x, y, 1.45, stroke=0, fill=1)
                if i == 0:
                    pdf.setStrokeColor(GREEN)
                    pdf.setLineWidth(.8)
                    pdf.circle(x, y, 3.5)
                label = str(number + i)
                px, py = label_position((x, y), normal, label, LABEL_SIZE, all_points, occupied)
                pdf.drawCentredString(px, py, label)
        number += len(track)
    pdf.showPage()


def raster(doc, page, rect, scale):
    pix = doc[page].get_pixmap(matrix=fitz.Matrix(scale, scale), clip=fitz.Rect(*rect), alpha=False)
    return Image.frombytes('RGB', (pix.width, pix.height), pix.samples)


def main():
    for fmt, size in (('a4', A4), ('letter', letter)):
        pdf = Canvas(str(OUT / f'stained-glass-courtyard-{fmt}.pdf'), pagesize=size, pageCompression=1, invariant=1)
        pdf.setTitle('Stained Glass Courtyard – 720 dots')
        pdf.setAuthor('GenPrintable')
        for answer in (False, True):
            for page in range(len(PANELS)):
                draw_panel(pdf, page, size, answer)
        pdf.save()

    with fitz.open(OUT / 'stained-glass-courtyard-letter.pdf') as doc:
        art = Image.new('RGB', (840, 1060), '#e8eee8')
        for i in range(4):
            preview = raster(doc, i + 4, (73, 136, 539, 707), .89)
            preview.thumbnail((406, 505))
            art.paste(preview, (12 + (i % 2) * 414, 16 + (i // 2) * 521))
        art.save(OUT / 'stained-glass-courtyard-finished.webp', quality=86)
        raster(doc, 0, (63, 369, 375, 715), 1.66).save(OUT / 'stained-glass-courtyard-detail.webp', quality=88)


if __name__ == '__main__':
    main()
