"""GenPrintable originals. Run with Python, PyMuPDF and reportlab, from any directory."""
from pathlib import Path
from math import pi, cos, sin, hypot
from random import Random
import ast
import re
import fitz
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor

ROOT = Path(__file__).resolve().parents[1]
IM = ROOT/'images'
STUDIES = IM/'dot-studies'
SHEETS = ROOT/'printable-pdf'/'worksheets'
INK, TEAL, GOLD = '#17344a', '#087465', '#c77222'


def render_svg(dest, body, width=600, height=400):
    src = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"><rect width="{width}" height="{height}" fill="#fff"/>{body}</svg>'
    with fitz.open(stream=src.encode(),filetype='svg') as doc:
        doc[0].get_pixmap().save(dest)


def studies():
    # Single closed outlines for the automatic contour lesson.
    shapes = {
        'fish': 'M47 201 Q90 134 154 109 L172 59 Q236 60 274 99 Q364 96 441 171 L546 107 L519 202 L549 294 L441 233 Q364 301 288 296 L216 348 L217 294 Q119 281 47 201Z',
        'fir': 'M300 20 L399 136 H358 L455 240 H403 L504 337 H336 V381 H264 V337 H96 L197 240 H145 L242 136 H201Z',
        'pumpkin':'M266 91 L256 33 L317 24 L329 90 C562 39 585 392 299 363 C15 390 30 42 266 91Z',
        'tulip':'M300 358 C248 342 133 356 96 197 Q197 219 272 295 L272 216 Q155 201 174 35 L254 88 L300 20 L346 88 L426 35 Q445 201 328 216 L328 295 Q403 219 504 197 Q473 346 300 358Z',
        'whale':'M43 176 Q108 20 263 94 C365 142 399 312 471 188 Q415 135 424 61 Q497 69 512 117 Q543 72 575 81 Q577 156 522 190 Q483 328 313 320 L226 369 L231 316 Q26 314 43 176Z'
    }
    for name, shape in shapes.items():
        dest = IM/'fish-outline.png' if name=='fish' else STUDIES/(name+'.png')
        render_svg(dest, f'<path d="{shape}" stroke="#101521" fill="none" stroke-width="8" stroke-linejoin="round"/>')
    cup = ast.literal_eval(re.search(r'const coffeeRim = (.*?);',(ROOT/'tools/connect-the-dots.html').read_text(),re.S)[1])
    wood = ''.join(f'<path d="M0 {y} Q150 {y-20} 292 {y} T600 {y+8}" stroke="#bc724b" stroke-width="3" fill="none"/>' for y in range(9,420,42))
    render_svg(STUDIES/'cup-scene.png', f'''<rect width="600" height="400" fill="#dd9d6a"/>{wood}
<ellipse cx="295" cy="289" rx="219" ry="78" fill="#95573b"/>
<ellipse cx="290" cy="277" rx="216" ry="76" fill="#ce594a" stroke="#ffab78" stroke-width="9"/>
<ellipse cx="290" cy="277" rx="175" ry="53" fill="#f98e62"/>
<path d="M380 139 Q451 106 468 173 Q479 231 354 247 L361 215 Q443 207 435 171 Q429 149 377 170Z" fill="#176572"/>
<path d="M132 123 Q136 307 243 311 Q372 316 382 117Z" fill="#1e8890"/>
<path d="M145 211 Q276 269 375 198 L371 221 Q251 285 151 233Z" fill="#f6d38d"/>
<ellipse cx="257" cy="120" rx="125" ry="45" fill="#fef7dd"/>
<ellipse cx="257" cy="123" rx="111" ry="34" fill="#643226"/>
<ellipse cx="257" cy="123" rx="95" ry="27" fill="#9b5636"/>
<path d="M257 145 C143 105 250 90 257 119 C268 91 358 104 257 145" fill="#ffe8bf"/>
<g transform="rotate(13 535 217)"><rect x="526" y="109" width="17" height="234" rx="8" fill="#ffe2a0"/><ellipse cx="535" cy="106" rx="32" ry="48" fill="#ffdf90"/><ellipse cx="536" cy="104" rx="24" ry="36" fill="#cc8739"/></g>''')
    study_pdf(cup,'coffee','Afternoon cup')
    lamp = ast.literal_eval(re.search(r'const lampOutline = (.*?);',(ROOT/'tools/connect-the-dots.html').read_text(),re.S)[1])
    study_pdf([(x*480,y*480) for x,y in lamp], 'lamp','Reading lamp')


def pdf(file,title,size=A4):
    c=Canvas(str(file),pagesize=size,invariant=1,pageCompression=1)
    c.setTitle(title)
    c.setAuthor('GenPrintable')
    return c


def page(c,title,sub,answer):
    c.setFillColor(HexColor(TEAL))
    c.setFont('Helvetica-Bold',11)
    c.drawString(44,778,'GENPRINTABLE    /    STUDIO SERIES')
    c.drawRightString(550,778,'02   ANSWER' if answer else '01   PUZZLE')
    c.setFillColor(HexColor(INK))
    c.setFont('Helvetica-Bold',30)
    c.drawString(44,721,title)
    c.setFont('Helvetica',12)
    c.drawString(44,689,sub)
    c.setStrokeColor(HexColor(TEAL))
    c.line(44,75,550,75)
    c.setFont('Helvetica-Bold',11)
    c.drawString(44,50,'genprintable.com')
    c.drawRightString(550,50,'Personal and classroom use')


def study_pdf(pts, slug,title):
    f=SHEETS/(slug+'-dot-study-a4.pdf')
    c=pdf(f,title)
    ox,oy=map(lambda a:(min(a)+max(a))/2,zip(*pts))
    dots=[(297+(x-ox)*1.22,394-(y-oy)*1.22) for x,y in pts]
    for answer in [False,True]:
        page(c,title, f'Connect 1 to {len(pts)} in order. Join {len(pts)} back to 1. Add a pattern of your own.',answer)
        if answer:
            c.setLineWidth(2)
            c.lines([(*a,*b) for a,b in zip(dots,dots[1:]+dots[:1])])
        c.setFont('Helvetica-Bold',12)
        for i,(x,y) in enumerate(dots,1):
            c.circle(x,y,3,stroke=0,fill=1)
            dx,dy=x-297,y-394
            r=hypot(dx,dy)
            if not answer or i == 1:
                c.drawCentredString(x+15*dx/r,y-4+15*dy/r,str(i))
        c.showPage()
    c.save()
    with fitz.open(f) as d:
        for idx,suffix in enumerate(['puzzle','order']):
            if slug == 'coffee' and idx == 1: continue
            d[idx].get_pixmap(clip=fitz.Rect(20,213,575,683)).save(STUDIES/(('cup' if slug=='coffee' else slug)+'-'+suffix+'.png'))


def orbit(file, rings, sectors, seed):
    # Cut a spanning tree through ring sectors, with one spoke into the hub.
    rng = Random(seed)
    step = 360/sectors
    offset = 90-step/2
    outer = 247
    band = outer/(rings+1)
    start = (rings,0)
    parents = {start:None}
    stack=[start]
    while stack:
        r,a = stack[-1]
        moves = [(r,(a+1)%sectors),(r,(a-1)%sectors),(r-1,a),(r+1,a)]
        choices=[p for p in moves if 1<=p[0]<=rings and p not in parents]
        if not choices:
            stack.pop()
            continue
        child=rng.choice(choices)
        parents[child]=stack[-1]
        stack.append(child)
    def solution(a):
        p=(1,a)
        route=[]
        while p:
            route.append(p)
            p=parents[p]
        return route
    paths=sorted([solution(a) for a in range(sectors)],key=len)
    route=paths[len(paths)//2]
    assert len(parents)==rings*sectors and route[-1]==start
    def linked(a,b):
        return parents.get(a)==b or parents.get(b)==a
    def point(rad,angle):
        t=angle*pi/180
        return rad*cos(t),rad*sin(t)
    def arc(r,angle,length):
        c.arc(-r,-r,r,r,angle,length)
    title = 'Orbit Garden' if rings==5 else 'Moon Station'
    c=pdf(file,title)
    for answer in [False,True]:
        page(c,title,'Enter at the top. Follow the open paths to the star in the center.',answer)
        c.setFont('Helvetica-Bold',11)
        c.drawCentredString(297,650,'START')
        c.saveState()
        c.translate(297,388)
        c.setLineCap(1)
        c.setStrokeColor(HexColor(INK))
        c.setLineWidth(2.8)
        for (r,a) in parents:
            ang=offset+a*step
            if (r,a)!=start and not linked((r,a),(r+1,a)):
                arc((r+1)*band,ang,step)
            if not linked((r,a),(r,(a-1)%sectors)):
                c.line(*point(r*band,ang),*point((r+1)*band,ang))
            if r==1 and a!=route[0][1]:
                arc(band,ang,step)
        if answer:
            c.setStrokeColor(HexColor(GOLD))
            c.setLineWidth(4)
            for (r,a),(n,b) in zip([(0,route[0][1])]+route,route+[(rings+1,0)]):
                if r==n:
                    arc((r+.5)*band,90+step*(a if (a+1)%sectors==b else b),step)
                else:
                    c.line(*point((r+.5)*band,90+step*a),*point((n+.5)*band,90+step*b))
        star=c.beginPath()
        for n in range(10):
            (star.lineTo if n else star.moveTo)(*point(7 if n%2 else 15,90+36*n))
        star.close()
        c.drawPath(star,stroke=0,fill=1)
        c.restoreState()
        c.showPage()
    c.save()
    if rings==5:
        with fitz.open(file) as doc:
            doc[0].get_pixmap(clip=fitz.Rect(41,198,553,710)).save(IM/'orbit-preview.png')


if __name__=='__main__':
    studies()
    orbit(IM/'circle-maze-easy-3.pdf',5,10,731)
    orbit(ROOT/'printable-pdf/maze_challenge.pdf',8,16,83)
