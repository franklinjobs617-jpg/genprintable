"""Generate the original GenPrintable Christmas PDFs and exact previews."""
import json

import fitz
from PIL import Image
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

from build_printables import GREEN, INK, OUT, PALE, ROOT, maze_tree, word_sheet

ACTIVITIES = json.loads((ROOT / 'scripts' / 'advent-activities.json').read_text())
MAZES = [
    ('Reindeer Run', 'Lead the reindeer from the stable to its sleigh.', 7, 8, 3826),
    ('Tree Farm Trail', 'Find the way from the farm gate to the evergreen tree.', 11, 12, 3832),
    ('North Pole Delivery', 'Guide the sleigh from the loading bay to the last house.', 15, 16, 3878),
]


def save(name, size, draw, preview=False):
    path = OUT / f'{name}.pdf'
    c = Canvas(str(path), pagesize=size, pageCompression=1, invariant=1)
    c.setAuthor('GenPrintable')
    c.setTitle(path.stem.replace('-', ' ').title())
    draw(c, *size)
    c.save()
    if preview:
        with fitz.open(path) as doc:
            pix = doc[0].get_pixmap(matrix=fitz.Matrix(.70, .70), alpha=False)
            Image.frombytes('RGB', (pix.width, pix.height), pix.samples).save(OUT / f'{name}.webp', quality=83)


def header(c, width, height, title, description, footer):
    c.setFillColor(GREEN)
    c.setFont('Helvetica-Bold', 11)
    c.drawString(42, height-39, 'GenPrintable')
    c.setFillColor(INK)
    c.setFont('Helvetica-Bold', 25)
    c.drawString(42, height-77, title)
    c.setFont('Helvetica', 11)
    c.drawString(42, height-104, description)
    c.setStrokeColor(PALE)
    c.line(42, 51, width-42, 51)
    c.setFont('Helvetica', 9)
    c.drawString(42, 35, footer)
    c.drawRightString(width-42, 35, 'GenPrintable.com')


def countdown(c, width, height):
    header(c, width, height, 'Our Advent countdown', 'Color or cross out one ornament after each activity or note.', 'December 1–24  /  Countdown board')
    c.setFont('Helvetica', 12)
    c.drawString(42, height-137, 'Name or class: __________________________________')
    c.setStrokeColor(GREEN)
    c.setFillColor(INK)
    usable = width-84
    step = (height-260)/6
    for index in range(24):
        row, col = divmod(index, 4)
        x = 42+usable*(col+.5)/4
        y = height-200-row*step
        c.line(x, y+26, x, y+37)
        c.roundRect(x-8,y+22,16,6,2)
        c.circle(x, y, 23)
        c.setFont('Helvetica-Bold', 17)
        c.drawCentredString(x, y-6, str(index+1))
    c.setFont('Helvetica', 10)
    c.drawString(42, 74, 'Starting late? Begin with today’s date and give the remaining days a simple plan.')
    c.showPage()


def cards(c, width, height, offset, blank=False):
    name = 'Write your own Advent notes' if blank else 'Advent activity cards'
    instructions = 'Write a note or draw a picture. Fold the card and put it in an envelope.' if blank else 'Cut the cards apart. Match each number to the same day on the countdown.'
    page = f'Days {offset+1} to {offset+8}' if not blank else '8 reusable blank cards'
    header(c, width, height, name, instructions, page)
    w = (width-84)/2
    h = (height-204)/4
    for n in range(8):
        row, col = divmod(n, 2)
        x = 42+col*w
        top = height-125-row*h
        c.setStrokeColor(GREEN)
        c.setDash(3, 3)
        c.rect(x, top-h, w, h, stroke=1, fill=0)
        c.setDash()
        c.setFillColor(GREEN)
        c.setFont('Helvetica-Bold', 10)
        if blank:
            c.drawString(x+12, top-19, 'Day: ____      From: __________________')
            c.setStrokeColor(PALE)
            for line in range(3):
                c.line(x+12, top-45-line*20, x+w-12, top-45-line*20)
            continue
        title, body, duration = ACTIVITIES[offset+n]
        c.drawString(x+12, top-18, f'DAY {offset+n+1:02d}   /   ABOUT {duration} MIN')
        c.setFillColor(INK)
        c.setFont('Helvetica-Bold',12)
        c.drawString(x+12, top-37, title)
        c.setFont('Helvetica', 11)
        for i, line in enumerate(simpleSplit(body,'Helvetica',11,w-24)):
            c.drawString(x+12, top-57-i*15, line)
    c.showPage()


def advent(c, width, height):
    countdown(c, width, height)
    for start in (0, 8, 16):
        cards(c,width,height,start)
    cards(c,width,height,0,blank=True)


def draw_mazes(c, width, height):
    for title, scenario, cols, rows, seed in MAZES:
        links, solution = maze_tree(cols, rows, seed)
        step = min((width-100)/cols, (height-243)/rows)
        left, top = (width-cols*step)/2, height-157
        for answer in (False, True):
            header(c, width, height, title + (' – Answer' if answer else ''), scenario,
                   f'{cols} × {rows} grid  /  '+('Answer key' if answer else 'Worksheet'))
            c.setStrokeColor(INK)
            c.setLineWidth(1.35)
            c.setFont('Helvetica-Bold',10)
            c.drawString(left,top+9,'START')
            c.drawRightString(left+cols*step,top-rows*step-17,'FINISH')
            for (x,y), neighbors in links.items():
                X,Y = left+x*step, top-y*step
                if y == 0 and x != 0:
                    c.line(X,Y,X+step,Y)
                if x == 0:
                    c.line(X,Y,X,Y-step)
                if (x+1,y) not in neighbors:
                    c.line(X+step,Y,X+step,Y-step)
                if (x,y+1) not in neighbors and (x,y)!=(cols-1,rows-1):
                    c.line(X,Y-step,X+step,Y-step)
            if answer:
                c.setStrokeColor(GREEN)
                c.setLineWidth(2.4)
                path=c.beginPath()
                path.moveTo(left+step/2,top+3)
                for x,y in solution:
                    path.lineTo(left+(x+.5)*step,top-(y+.5)*step)
                path.lineTo(left+(cols-.5)*step,top-rows*step-3)
                c.drawPath(path)
            c.showPage()


def large_word_search(c, width, height):
    word_sheet(c, 'Snow Day | Large print', ['SNOW', 'STAR', 'GIFT', 'BELL', 'SLED', 'TREE'],
               7, [(1, 0), (0, 1)], 4046, max_font=32)


def winter_word_search(c, width, height):
    word_sheet(c, 'Winter Weather', ['FROST', 'ICE', 'MITTEN', 'SKATE', 'SLED', 'SNOW'],
               7, [(1, 0), (0, 1)], 6062, max_font=32, theme='winter', page_size=(width, height))


if __name__ == '__main__':
    for name, size in (('a4', A4), ('letter', letter)):
        save(f'advent-countdown-{name}', size, advent, preview=name=='a4')
        save(f'christmas-mazes-{name}', size, draw_mazes, preview=name=='a4')
        save(f'winter-weather-word-search-{name}', size, winter_word_search, preview=name=='a4')
    save('christmas-word-search-large-print', A4, large_word_search, preview=True)
