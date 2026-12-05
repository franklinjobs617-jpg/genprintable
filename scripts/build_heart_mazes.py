"""Build the two Valentine heart mazes and exact worksheet previews."""

from collections import deque
from io import BytesIO
from pathlib import Path
from random import Random

import fitz
from PIL import Image
from reportlab.lib.pagesizes import A4, letter
from reportlab.pdfgen import canvas

OUTPUT = Path(__file__).resolve().parents[1] / 'printable-pdf' / 'worksheets'
STEPS = ((1, 0), (0, 1), (-1, 0), (0, -1))
DESIGNS = (
    ('First Heart', 13, 404, 'Wide corridors for a first maze.'),
    ('Twisty Heart', 21, 833, 'Narrower corridors with more turns.'),
)


def build_maze(size, seed):
    cells = set()
    for row in range(size):
        for col in range(size):
            x = (col / (size - 1) - .5) * 2.45
            y = (.5 - row / (size - 1)) * 2.55 + .16
            if (x*x + y*y - 1)**3 <= x*x * y**3:
                cells.add((col, row))

    mid = size // 2
    entry = min(cell for cell in cells if cell[1] == mid)
    last = max(cell[1] for cell in cells)
    exit_cell = min(
        (cell for cell in cells if cell[1] == last),
        key=lambda cell: abs(cell[0] - mid),
    )
    rng = Random(seed)
    links = {entry: []}
    stack = [entry]
    while stack:
        col, row = current = stack[-1]
        choices = [
            (col + dx, row + dy) for dx, dy in STEPS
            if (col + dx, row + dy) in cells and (col + dx, row + dy) not in links
        ]
        if not choices:
            stack.pop()
            continue
        next_cell = rng.choice(choices)
        links[current].append(next_cell)
        links[next_cell] = [current]
        stack.append(next_cell)

    assert links.keys() == cells, 'Heart mask contains unreachable cells'
    assert sum(map(len, links.values())) == 2 * (len(cells) - 1)
    prev = {entry: None}
    queue = deque([entry])
    while exit_cell not in prev:
        current = queue.popleft()
        for adjacent in links[current]:
            if adjacent not in prev:
                prev[adjacent] = current
                queue.append(adjacent)
    path = []
    item = exit_cell
    while item is not None:
        path.append(item)
        item = prev[item]
    path.reverse()
    return links, path


def print_page(pdf, paper, design, maze, answer):
    width, height = paper
    title, size, _, detail = design
    links, path = maze
    pdf.setFillColorRGB(.15, .12, .17)
    pdf.setFont('Helvetica-Bold', 10)
    pdf.drawString(54, height - 63, 'GENPRINTABLE  /  VALENTINE MAZES')
    pdf.setFont('Helvetica-Bold', 32)
    pdf.drawString(54, height - 108, title + (' — Answer' if answer else ''))
    pdf.setFont('Helvetica', 12)
    pdf.drawString(54, height - 132, detail)
    pdf.drawString(54, height - 153, 'Enter on the left. Find your way to the tip of the heart.')

    total = 404
    cell = total / size
    left = (width - total) / 2
    top = height - 216
    entry, exit_cell = path[0], path[-1]

    pdf.setLineWidth(2.05 if size == 13 else 1.45)
    pdf.setStrokeColorRGB(.18, .15, .2)
    sides = (
        (1, 0, 1, 0, 1, 1), (0, 1, 0, 1, 1, 1),
        (-1, 0, 0, 0, 0, 1), (0, -1, 0, 0, 1, 0),
    )
    for col, row in sorted(links):
        current = (col, row)
        for dx, dy, x0, y0, x1, y1 in sides:
            adjacent = (col + dx, row + dy)
            if adjacent in links[current] or (adjacent in links and adjacent < current):
                continue
            if (current == entry and dx == -1) or (current == exit_cell and dy == 1):
                continue
            pdf.line(left + (col + x0) * cell, top - (row + y0) * cell,
                     left + (col + x1) * cell, top - (row + y1) * cell)

    x0, y0 = entry
    x1, y1 = exit_cell
    if answer:
        points = [(x0 - .13, y0 + .5)]
        points.extend((col + .5, row + .5) for col, row in path)
        points.append((x1 + .5, y1 + 1.35))
        route = pdf.beginPath()
        route.moveTo(left + points[0][0] * cell, top - points[0][1] * cell)
        for col, row in points[1:]:
            route.lineTo(left + col * cell, top - row * cell)
        pdf.setStrokeColorRGB(.67, .14, .32)
        pdf.setLineWidth(cell * .19)
        pdf.setLineJoin(1)
        pdf.setLineCap(1)
        pdf.drawPath(route)

    pdf.setFont('Helvetica-Bold', 9)
    pdf.drawRightString(left + x0 * cell - 8, top - (y0 + .6) * cell, 'START')
    pdf.drawCentredString(left + (x1 + .5) * cell, top - (y1 + 1) * cell - 22, 'FINISH')
    pdf.setStrokeColorRGB(.72, .69, .72)
    pdf.setLineWidth(.65)
    pdf.line(54, 60, width - 54, 60)
    pdf.setFont('Helvetica', 9)
    pdf.drawString(54, 43, 'GenPrintable.com  /  Personal and classroom use')
    pdf.showPage()


def main():
    mazes = [build_maze(size, seed) for _, size, seed, _ in DESIGNS]
    assert len(mazes[0][1]) < len(mazes[1][1])
    for name, paper in [('a4', A4), ('letter', letter)]:
        path = OUTPUT / f'valentine-heart-mazes-{name}.pdf'
        pdf = canvas.Canvas(str(path), pagesize=paper, invariant=True)
        pdf.setTitle('Two Valentine Heart Mazes')
        pdf.setAuthor('GenPrintable')
        for answer in (False, True):
            for design, maze in zip(DESIGNS, mazes):
                print_page(pdf, paper, design, maze, answer)
        pdf.save()

    with fitz.open(OUTPUT / 'valentine-heart-mazes-a4.pdf') as document:
        for page_number, name in enumerate(('first-heart', 'twisty-heart')):
            page = document[page_number]
            crop = fitz.Rect(37, 195, page.rect.width - 43, 655)
            pixmap = page.get_pixmap(matrix=fitz.Matrix(1.2, 1.2), clip=crop, alpha=False)
            image = Image.open(BytesIO(pixmap.tobytes('png')))
            image.save(OUTPUT / f'{name}-maze-preview.webp', quality=87)


if __name__ == '__main__':
    main()
