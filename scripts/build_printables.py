"""Rebuild the GenPrintable worksheet PDFs and matching first-page previews.

Run with Python, ReportLab, PyMuPDF and Pillow. All drawings and puzzle layouts
are generated here. Fixed seeds keep printed answer keys and previews in sync.
"""
import math
import random
import string
from collections import deque
from pathlib import Path

import fitz
from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.pdfmetrics import stringWidth

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'printable-pdf' / 'worksheets'
W, H = A4
INK = HexColor('#172f46')
GREEN = HexColor('#255b53')
PALE = HexColor('#c0cfcc')


def heading(c, name, help_text, footer, page_size=A4):
    width, height = page_size
    c.setFillColor(GREEN)
    c.setFont('Helvetica-Bold', 11)
    c.drawString(40, height-42, 'GenPrintable')
    c.setFillColor(INK)
    c.setFont('Helvetica-Bold', 24)
    c.drawString(40, height-82, name)
    c.setFont('Helvetica', 11)
    for i, line in enumerate(help_text):
        c.drawString(40, height-106-i*16, line)
    c.setStrokeColor(PALE)
    c.line(40, 53, width-40, 53)
    c.setFont('Helvetica', 9)
    c.drawString(40, 36, footer)
    c.drawRightString(width-40, 36, 'GenPrintable.com')


def save(slug, draw):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / (slug+'.pdf')
    c = Canvas(str(path), pagesize=A4, pageCompression=1, invariant=1)
    c.setTitle(slug.replace('-', ' ').title())
    c.setAuthor('GenPrintable')
    draw(c)
    c.save()
    with fitz.open(path) as doc:
        pix = doc[0].get_pixmap(matrix=fitz.Matrix(.73, .73), alpha=False)
        Image.frombytes('RGB', (pix.width, pix.height), pix.samples).save(OUT/(slug+'.webp'), quality=82)
        return len(doc)


def polygon(points):
    """Sample each edge and retain its vertices so corners remain recognizable."""
    def sampled(count):
        edges = list(zip(points, points[1:] + points[:1]))
        lengths = [math.dist(a,b) for a,b in edges]
        quota = [length*count/sum(lengths) for length in lengths]
        parts = [max(1,int(q)) for q in quota]
        while sum(parts) < count:
            k = max(range(len(parts)), key=lambda i: quota[i]-parts[i])
            parts[k] += 1
        while sum(parts) > count:
            k = max((i for i in range(len(parts)) if parts[i]>1), key=lambda i: parts[i]-quota[i])
            parts[k] -= 1
        return [(a[0]+(b[0]-a[0])*j/n, a[1]+(b[1]-a[1])*j/n)
                for (a,b),n in zip(edges,parts) for j in range(n)]
    return sampled


def flower(petals, amplitude, phase=0):
    def sampled(n):
        pts = []
        for i in range(n):
            a = math.pi/2 - 2*math.pi*i/n
            r = 1-amplitude+amplitude*math.cos(petals*a+phase)
            pts.append((r*math.cos(a),r*math.sin(a)))
        return pts
    return sampled


def loop(shape, n, scale=1):
    return [(W/2+x*208*scale, H*.49+y*222*scale) for x,y in shape(n)]


def label_position(point, normal, label, size, all_points, occupied):
    """Keep labels legible, clear of other dots, and closest to their own dot."""
    x, y = point
    base_angle = math.atan2(normal[1], normal[0])
    half_width = stringWidth(label, 'Helvetica', size) / 2
    nearby = [p for p in all_points if p != point and math.dist(p, point) < 50]
    for distance in (8, 9.5, 6.5, 11, 13, 15, 17, 20):
        for turn in (0, 180, 30, -30, 150, -150, 60, -60, 120, -120, 90, -90):
            angle = base_angle + math.radians(turn)
            cx, cy = x + distance * math.cos(angle), y + distance * math.sin(angle)
            baseline = cy - 2
            # Include ascenders, descenders and a thin margin for print.
            box = (cx-half_width-.5, baseline-size*.30-.5,
                   cx+half_width+.5, baseline+size*1.08+.5)
            left, bottom, right, top = box
            if any(left < r and l < right and bottom < t and b < top
                   for l, b, r, t in occupied):
                continue
            if any(left-1.6 < px < right+1.6 and bottom-1.6 < py < top+1.6
                   for px, py in [point] + nearby):
                continue
            if any(math.hypot(px-cx, py-cy) < distance+.15 for px, py in nearby):
                continue
            occupied.append(box)
            return cx, baseline
    raise ValueError(f'Cannot place label {label} without a collision')


def draw_track(c, points, start, key, alphabet, label_size, all_points, occupied):
    if key:
        path=c.beginPath()
        path.moveTo(*points[0])
        for point in points[1:]:path.lineTo(*point)
        path.close()
        c.setStrokeColor(GREEN)
        c.setLineWidth(1.5)
        c.drawPath(path)
    for i,(x,y) in enumerate(points):
        c.setFillColor(INK)
        c.circle(x,y,1.6,fill=1,stroke=0)
        if key:continue
        prev, nxt = points[i-1], points[(i+1)%len(points)]
        nx, ny = prev[1]-nxt[1], nxt[0]-prev[0]
        if nx*(x-W/2)+ny*(y-H*.49)<0:nx,ny=-nx,-ny
        label=alphabet[i] if alphabet else str(start+i)
        cx, baseline = label_position((x,y), (nx,ny), label, label_size, all_points, occupied)
        c.setFont('Helvetica',label_size)
        c.drawCentredString(cx,baseline,label)


def dot_sheet(c, name, tracks, alpha=False, *, lowercase=False):
    alphabet = string.ascii_lowercase if lowercase else string.ascii_uppercase if alpha else None
    total=sum(n for _,n,_ in tracks)
    ranges=[]; idx=1
    for _,n,_ in tracks:
        ranges.append(f'{idx}-{idx+n-1}')
        idx+=n
    paths = [loop(shape,n,scale) for shape,n,scale in tracks]
    all_points = [point for path in paths for point in path]
    for key in (False,True):
        occupied = []
        instruction = (f'Follow {alphabet[0]} to {alphabet[-1]}, then join {alphabet[-1]} to {alphabet[0]}.' if alphabet else
                       'Follow each number range in order and close its loop.')
        note='Lift your pencil between tracks: '+', '.join(ranges)+'.' if len(tracks)>1 else 'Close the shape by connecting the last dot to the first.'
        heading(c,name+(' | Answer' if key else ''),[instruction,note],f'{"Answer key" if key else "Worksheet"}   /   {total} points')
        idx=1
        for path in paths:
            n = len(path)
            label_size = 13 if lowercase else 8 if n < 80 else 6.8
            draw_track(c, path, idx, key, alphabet, label_size, all_points, occupied)
            idx+=n
        c.showPage()


def maze_tree(n,m,seed):
    rng=random.Random(seed)
    connected={(0,0):[]}
    trail=[(0,0)]
    while trail:
        x,y=trail[-1]
        choices=[(X,Y) for X,Y in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)) if 0<=X<n and 0<=Y<m and (X,Y) not in connected]
        if not choices:
            trail.pop()
            continue
        dest=rng.choice(choices)
        connected[(x,y)].append(dest)
        connected[dest]=[(x,y)]
        trail.append(dest)
    parents={(0,0):None}; queue=deque(parents)
    while queue:
        node=queue.popleft()
        for dst in connected[node]:
            if dst not in parents:
                parents[dst]=node;queue.append(dst)
    solution=[];node=(n-1,m-1)
    while node is not None:
        solution.append(node);node=parents[node]
    return connected,solution[::-1]


def maze_pack(c,theme,num,seed):
    themes={'valentine':['Paper heart','Envelope','Ribbon','Post box'], 'halloween':['Pumpkin patch','Moonlit path','Lantern walk','Owl trail']}
    for index in range(num):
        n=8+index;m=n+2
        connected,solution=maze_tree(n,m,seed+index)
        step=min(455/n,517/m);left=(W-n*step)/2;top=638
        for key in (False,True):
            heading(c,themes[theme][index%4]+'  '+str(index+1),['Start in the opening at the upper left.','Trace a path through open corridors to the lower-right exit.'],f'{theme.title()} mazes  /  {index+1} of {num}  /  '+('Answer key' if key else 'Worksheet'))
            c.saveState()
            c.translate(W-66,H-78)
            c.setStrokeColor(GREEN)
            c.setLineWidth(1.8)
            if theme == 'valentine':
                heart = c.beginPath()
                heart.moveTo(0,-13)
                heart.curveTo(-35,8,-10,30,0,12)
                heart.curveTo(10,30,35,8,0,-13)
                c.drawPath(heart)
            else:
                c.ellipse(-19,-12,19,13)
                c.ellipse(-9,-12,9,13)
                c.line(0,13,4,20)
                c.line(4,20,8,19)
            c.restoreState()
            c.setStrokeColor(INK);c.setLineWidth(1.4)
            for (x,y), links in connected.items():
                X,Y=left+x*step,top-y*step
                if y==0 and x!=0:c.line(X,Y,X+step,Y)
                if x==0:c.line(X,Y,X,Y-step)
                if (x+1,y) not in links:c.line(X+step,Y,X+step,Y-step)
                if (x,y+1) not in links and (x,y)!=(n-1,m-1):c.line(X,Y-step,X+step,Y-step)
            c.setFont('Helvetica-Bold',10);c.drawString(left,top+8,'START');c.drawRightString(left+n*step,top-m*step-16,'FINISH')
            if key:
                c.setStrokeColor(GREEN);c.setLineWidth(2.5)
                path=c.beginPath()
                path.moveTo(left+step/2,top+3)
                for x,y in solution:path.lineTo(left+(x+.5)*step,top-(y+.5)*step)
                path.lineTo(left+(n-.5)*step,top-m*step-2);c.drawPath(path)
            c.showPage()


def word_sheet(c,name,words,n,directions,seed,max_font=24, theme="Christmas", page_size=A4):
    rng=random.Random(seed);grid={};placed=[]
    for word in sorted(words,key=len,reverse=True):
        options=[]
        for x in range(n):
            for y in range(n):
                for dx,dy in directions:
                    cells=[(x+k*dx,y+k*dy) for k in range(len(word))]
                    if all(0<=u<n and 0<=v<n and grid.get((u,v),ch)==ch for (u,v),ch in zip(cells,word)):
                        options.append(cells)
        if not options:raise ValueError('Cannot place '+word)
        cells=rng.choice(options)
        grid.update(zip(cells,word));placed.append((word,cells))
    for y in range(n):
        for x in range(n):grid.setdefault((x,y),rng.choice(string.ascii_uppercase))
    width, height = page_size
    cell=450/n;left=(width-450)/2;top=660+(height-H)
    for key in (False,True):
        directions_text='across and down' if len(directions)==2 else ('across, down and diagonally' if len(directions)==3 else 'in all eight directions')
        heading(c,name+(' | Key' if key else ''),[f'Find {len(words)} {theme} words {directions_text}.','Circle each word and cross it off the list.'],f'{n} x {n} grid   /   '+('Answer key' if key else 'Word search'),page_size=page_size)
        if key:
            c.setStrokeColor(PALE);c.setLineWidth(cell*.58);c.setLineCap(1)
            for _, cells in placed:
                (a,b),(x,y)=cells[0],cells[-1]
                c.line(left+(a+.5)*cell,top-(b+.5)*cell,left+(x+.5)*cell,top-(y+.5)*cell)
        c.setFont('Courier-Bold',min(cell*.63,max_font));c.setFillColor(INK)
        for (x,y),ch in grid.items():c.drawCentredString(left+(x+.5)*cell,top-(y+.5)*cell-cell*.2,ch)
        c.setFont('Helvetica-Bold',13)
        for i,word in enumerate(words):c.drawString(left+(i%3)*150,170+(height-H)-(i//3)*23,word)
        c.showPage()


def trace_sheet(c,name,words):
    heading(c,name,['Trace the pale letters, then copy the word on the blank line below.','Use the name tracing tool to make a sheet with your own text.'],'Handwriting practice  /  A4')
    for i,word in enumerate(words):
        y=638-i*175
        for off in (0,-58):
            c.setStrokeColor(PALE);c.setLineWidth(.8)
            c.line(45,y+off,550,y+off)
            c.saveState();c.setDash(3,3);c.line(45,y+off+21,550,y+off+21);c.restoreState()
        c.setFillColor(HexColor('#969fa4'));c.setFont('Helvetica',51);c.drawString(48,y+2,word)
    c.showPage()


def owl_craft(c):
    heading(c,'Build a paper owl',['Color the pieces. Have an adult help with scissors.','Cut on solid lines. Place the eyes and beak on the body, then glue down the wings.'],'Paper craft  /  1 body, 2 wings, 2 eyes and 1 beak')
    c.setLineWidth(2);c.setStrokeColor(INK);c.setFillColor(INK)
    def shape(points):
        p=c.beginPath();p.moveTo(*points[0])
        for pos in points[1:]:p.lineTo(*pos)
        p.close();c.drawPath(p)
    shape([(65,650),(114,614),(197,614),(243,650),(239,477),(204,429),(154,411),(103,429),(67,479)])
    for x in (335,451):
        c.ellipse(x-33,552,x+33,639);c.circle(x,598,8,fill=1)
    shape([(352,480),(419,480),(385,438)])
    for x in (145,383):
        p=c.beginPath();p.moveTo(x-68,345);p.curveTo(x-70,409,x+43,410,x+61,350);p.curveTo(x+77,292,x+15,234,x-54,201);p.curveTo(x-25,254,x-49,298,x-68,345);p.close();c.drawPath(p)
    c.setFont('Helvetica',12);c.drawString(51,111,'Try a different expression: rotate the eyes before you glue them.')
    c.showPage()


STAR=polygon([(math.cos(math.pi/2+i*math.pi/5)*(1 if i%2==0 else .46),math.sin(math.pi/2+i*math.pi/5)*(1 if i%2==0 else .46)) for i in range(10)])
TREE=polygon([(0,1),(.48,.37),(.26,.37),(.77,-.19),(.48,-.19),(.95,-.72),(.18,-.72),(.18,-.95),(-.18,-.95),(-.18,-.72),(-.95,-.72),(-.48,-.19),(-.77,-.19),(-.26,.37),(-.48,.37)])
TOWER=polygon([(0,1),(.06,.70),(.13,.24),(.22,.18),(.18,.12),(.31,-.26),(.39,-.31),(.36,-.38),(.65,-.80),(.78,-.93),(.36,-.93),(.24,-.68),(0,-.57),(-.24,-.68),(-.36,-.93),(-.78,-.93),(-.65,-.8),(-.36,-.38),(-.39,-.31),(-.31,-.26),(-.18,.12),(-.22,.18),(-.13,.24),(-.06,.70)])
BRIDGE=polygon([(-1,-.36),(-.74,-.36),(-.74,.55),(-.62,.55),(-.62,.34),(-.37,.05),(0,-.09),(.37,.05),(.62,.34),(.62,.55),(.74,.55),(.74,-.36),(1,-.36),(1,-.53),(-1,-.53)])
BAT=polygon([(-1,.40),(-.55,.28),(-.19,.10),(-.15,.50),(0,.29),(.15,.50),(.19,.10),(.55,.28),(1,.40),(.80,-.23),(.64,-.12),(.42,-.36),(.26,-.26),(0,-.59),(-.26,-.26),(-.42,-.36),(-.64,-.12),(-.80,-.23)])
GHOST=polygon([(-.59,-.73),(-.61,.15),(-.50,.55),(-.28,.77),(0,.85),(.28,.77),(.50,.55),(.61,.15),(.61,-.74),(.36,-.56),(.13,-.78),(-.10,-.56),(-.34,-.78)])

DOTS={
 'rosette':('Garden rosette',[(flower(5,.20),55,1),(flower(5,.16),30,.43)]),
 'tide':('Tidal rings',[(flower(3,.15),57,1),(flower(3,.17,1),33,.48)]),
 'compass':('Compass star',[(STAR,60,1)]),
 'pine':('Mountain pine',[(TREE,48,1)]),
 'tower':('Tower silhouette',[(TOWER,76,1)]),
 'bridge':('Suspension bridge',[(BRIDGE,70,1)]),
 'pinwheel':('Pinwheel study',[(flower(7,.13),84,1),(flower(7,.11,.5),49,.57)]),
 'quilt':('Quilt medallion',[(flower(8,.115),88,1),(flower(4,.16),48,.57)]),
 'aster':('Layered aster',[(flower(9,.095),108,1),(flower(9,.09,.3),72,.68),(flower(6,.11),36,.39)]),
 'ripple':('Ripple labyrinth',[(flower(8,.075,.7),104,1),(flower(7,.1,.4),70,.69),(flower(5,.12),40,.40)]),
 'bat':('Twilight bat',[(BAT,35,1)]),'ghost':('Little ghost',[(GHOST,28,1)]),
 'alphabet-star':('Alphabet star',[(STAR,26,1)]),'alphabet-tree':('Alphabet tree',[(TREE,26,1)])}

WORDS={
 'christmas-easy':('Christmas lights','STAR BELL SNOW PINE ELF GIFT',9,[(1,0),(0,1)],18),
 'christmas-medium':('Holiday workshop','RIBBON CANDLE SLEIGH COCOA CAROL HOLLY WREATH ANGEL',12,[(1,0),(0,1),(1,1)],33),
 'christmas-hard':('Winter traditions','NUTCRACKER GINGERBREAD ORNAMENT STOCKING SNOWFLAKE REINDEER MISTLETOE GARLAND LANTERN CHIMNEY SOLSTICE EVERGREEN',15,[(dx,dy) for dx in (-1,0,1) for dy in (-1,0,1) if dx or dy],115)}

if __name__=='__main__':
    for slug,(name,tracks) in DOTS.items():
        save(slug,lambda c:dot_sheet(c,name,tracks,slug.startswith('alphabet-')))
    for slug,(name,words,n,dirs,seed) in WORDS.items():
        save(slug,lambda c:word_sheet(c,name,words.split(),n,dirs,seed))
    for theme,num,seed in [('valentine',10,1250),('halloween',12,7050)]:
        save(theme+'-mazes',lambda c:maze_pack(c,theme,num,seed))
    for slug,title,words in [('trace-names','First names',['Sam','Mia','Alex']),('trace-words','Name-writing warm-up',['sun','map','leaf'])]:
        save(slug,lambda c:trace_sheet(c,title,words))
    save('paper-owl',owl_craft)
