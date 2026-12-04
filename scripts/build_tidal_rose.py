"""Build the 2,000-dot Tidal Rose poster, its A4 tiles, and two genuine previews.

Run from the repository root with python3 scripts/build_tidal_rose.py.
"""
from bisect import bisect_left
import math

import fitz
from PIL import Image
from reportlab.pdfgen.canvas import Canvas

from build_printables import OUT, W, H, INK, GREEN, PALE, label_position

COLS, ROWS = 4, 3
TILE_W, TILE_H = 515, 680
POSTER_W, POSTER_H = COLS*TILE_W, ROWS*TILE_H
COUNT = 2000


def rose_points():
    # Sample equally far apart along a single original winding line.
    curve, lengths = [], [0.]
    samples = 42000
    for i in range(samples+1):
        u = i/samples
        theta = math.pi/2 - .12 + 2*math.pi*12.25*u
        base = 851*(1-u) + 38*u
        petal = 8*theta + .85*math.sin(2*math.pi*u) + 1.8*u
        radius = base*(1+.112*math.cos(petal)+.018*math.cos(2*petal))
        point = (POSTER_W/2+radius*math.cos(theta), POSTER_H/2+radius*math.sin(theta))
        if curve:
            lengths.append(lengths[-1]+math.dist(curve[-1],point))
        curve.append(point)
    result = [curve[0]]
    for i in range(1,COUNT-1):
        length = lengths[-1]*i/(COUNT-1)
        j = bisect_left(lengths,length)
        t = (length-lengths[j-1])/(lengths[j]-lengths[j-1])
        result.append(tuple(a+(b-a)*t for a,b in zip(curve[j-1],curve[j])))
    return result+[curve[-1]]


def poster_form(c, points):
    c.beginForm('RosePuzzle',0,0,POSTER_W,POSTER_H)
    c.setFillColor(INK); c.setFont('Helvetica',8)
    occupied = []
    for i, (x,y) in enumerate(points):
        prev, nxt = points[max(0,i-1)], points[min(len(points)-1,i+1)]
        normal = (nxt[1]-prev[1],prev[0]-nxt[0])
        cx, baseline = label_position((x,y),normal,str(i+1),8,points,occupied)
        c.circle(x,y,1.6,fill=1,stroke=0)
        c.drawCentredString(cx,baseline,str(i+1))
    c.endForm()


def solution(c,points):
    path=c.beginPath();path.moveTo(*points[0])
    for x,y in points[1:]:path.lineTo(x,y)
    c.setStrokeColor(GREEN);c.setLineWidth(2.3);c.drawPath(path)


def label(row,col):
    return chr(ord('A')+row)+str(col+1)


def overview(c,points):
    c.setFillColor(INK);c.setFont('Helvetica-Bold',24);c.drawString(40,H-62,'Tidal Rose | Assembly & answer')
    c.setFont('Helvetica',11)
    instructions=[
        'Print pages 1-12 single-sided at actual size on A4. Use one scale for every tile.',
        'Trim at the four corner marks. Lay out A1-A4 across the top, then rows B and C.',
        'Butt the trimmed edges together and tape the backs. Page 13 stays separate.',
        'Start at 1 on tile A3, then follow the numbers inward. Stop at 2,000.',
        'Some labels cross a tile edge. Match the neighboring tile before drawing there.'
    ]
    for i,line in enumerate(instructions):c.drawString(40,H-92-18*i,line)
    scale=(W-80)/POSTER_W
    left,bottom=40,93
    c.saveState();c.translate(left,bottom);c.scale(scale,scale);solution(c,points);c.restoreState()
    c.setLineWidth(.5);c.setStrokeColor(PALE);c.setFont('Helvetica',9)
    for row in range(ROWS):
        for col in range(COLS):
            x=left+col*TILE_W*scale;y=bottom+(ROWS-row-1)*TILE_H*scale
            c.rect(x,y,TILE_W*scale,TILE_H*scale);c.drawString(x+3,y+TILE_H*scale-10,label(row,col))
    c.setFont('Helvetica',10);c.drawString(40,45,'GenPrintable.com  |  2,000 dots, one continuous path')
    c.showPage()


def tiles(c):
    left,bottom=(W-TILE_W)/2,(H-TILE_H)/2
    for row in range(ROWS):
        for col in range(COLS):
            name=label(row,col);index=row*COLS+col+1
            c.setFillColor(INK);c.setFont('Helvetica-Bold',16)
            c.drawString(left,H-37,'Tidal Rose   /   '+name)
            c.setFont('Helvetica',10);c.drawRightString(W-left,H-36,f'Tile {index} of 12   |   2,000 dots')
            c.drawString(left,H-54,'Print at actual size. Trim at corner marks. Arrange four tiles across, three down.')
            c.saveState()
            clip=c.beginPath();clip.rect(left-9,bottom-9,TILE_W+18,TILE_H+18);c.clipPath(clip,stroke=0)
            c.translate(left-col*TILE_W,bottom-(ROWS-1-row)*TILE_H);c.doForm('RosePuzzle');c.restoreState()
            c.setLineWidth(.55);c.setStrokeColor(INK)
            for x,dx in [(left,-1),(left+TILE_W,1)]:
                for y,dy in [(bottom,-1),(bottom+TILE_H,1)]:
                    c.line(x+dx*3,y,x+dx*13,y);c.line(x,y+dy*3,x,y+dy*13)
            c.setFont('Helvetica',10);c.drawString(left,45,'GenPrintable.com   |   Do not restart numbering at tile edges.')
            c.drawRightString(W-left,45,'Row '+name[0]+'   Column '+name[1]);c.showPage()


def preview(pdf,page,dest,scale):
    with fitz.open(pdf) as doc:
        pix=doc[page].get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
        Image.frombytes('RGB',(pix.width,pix.height),pix.samples).save(OUT/dest,quality=86)


def build():
    points=rose_points()
    tiled=OUT/'tidal-rose-2000-a4.pdf';full=OUT/'tidal-rose-2000-poster.pdf'
    for path,size in [(tiled,(W,H)),(full,(POSTER_W,POSTER_H))]:
        c=Canvas(str(path),pagesize=size,pageCompression=1,invariant=1)
        c.setTitle('Tidal Rose | 2,000-dot '+('A4 tiles and answer' if path==tiled else 'full-size puzzle'));c.setAuthor('GenPrintable')
        poster_form(c,points)
        if path==tiled:
            tiles(c);overview(c,points)
        else:
            c.doForm('RosePuzzle');c.showPage()
        c.save()
    preview(tiled,0,'tidal-rose-2000-a4.webp',.73)
    preview(tiled,12,'tidal-rose-2000-key.webp',.73)


if __name__=='__main__':
    build()
