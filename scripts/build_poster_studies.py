"""Numbered vector posters drawn from our own paths, in PDF coordinates.
Use an A1 or A0 printer or tile at 100 percent with a PDF reader.
The answer is a separate sheet. See also build_studio.py.
"""
from math import sin, cos, pi, hypot, dist
from pathlib import Path
import fitz
from reportlab.lib.pagesizes import A0, A1, landscape, A4
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.lib.colors import HexColor
from build_studio import ROOT, IM, INK, TEAL, GOLD, pdf

DL=ROOT/'downloads'
DL.mkdir(exist_ok=True)

def oval(x,y,rx,ry,rot=0):
    def point(a):
        u,v=rx*cos(a),ry*sin(a)
        return x+u*cos(rot)-v*sin(rot),y+u*sin(rot)+v*cos(rot)
    return [point(i*pi/48) for i in range(96)]


def vintage():
    tracks=[
        [(38,316),(59,253),(192,224),(274,123),(323,104),(597,104),(709,217),(886,246),(921,260),(931,323),(960,330),(960,362),(857,364),(835,309),(805,280),(758,272),(710,283),(670,319),(659,369),(333,369),(321,324),(294,290),(248,272),(207,276),(161,303),(140,344),(136,368),(34,359),(34,337)],
        [(226,221),(298,139),(408,139),(408,218)],
        [(445,139),(576,139),(661,218),(445,218)],
        [(365,255),(620,255),(620,336),(365,336)],
        [(396,285),(483,285),(483,307),(396,307)],
        oval(875,286,19,14),
        [(71,303),(83,277),(131,266),(115,303)],
        [(340,393),(644,393),(644,409),(340,409)]
    ]
    for x in [232,758]:
        tracks.extend(oval(x,388,r,r) for r in (85,59,24))
    return tracks


def turtle():
    tracks=[oval(495,342,255,194),oval(495,342,220,160),
            [(441,287),(538,287),(574,342),(538,397),(441,397),(407,342)],
            [(414,268),(493,211),(580,256),(538,266),(450,266)],
            [(432,415),(553,415),(575,439),(484,474),(410,438)],
            [(365,255),(420,282),(375,353),(414,404),(368,433),(314,344)],
            [(612,265),(676,343),(605,424),(569,404),(603,336),(568,283)],
            oval(844,342,76,67),oval(852,315,15,12),oval(852,370,15,12),
            [(209,309),(209,376),(105,342)]]
    for side in [1,-1]:
        def flip(pts):
            return [(x,342+side*(y-342)) for x,y in pts]
        tracks.append(flip([(628,145),(733,57),(802,37),(847,38),(793,93),(749,171),(731,230),(692,187)]))
        tracks.append(flip([(260,213),(180,165),(138,88),(209,101),(312,164)]))
    return tracks


def iron():
    # Scaled lattice study with two observation decks, a tapering spire and an arch.
    tracks=[
        [(42,1152),(145,968),(226,714),(271,497),(306,104),(310,33),(320,33),(327,104),(362,497),(407,714),(486,968),(588,1152),
         (440,1152),(416,1082),(375,1032),(315,1014),(255,1032),(214,1082),(190,1152)],
        [(152,1013),(204,907),(425,907),(472,1013),(406,976),(315,962),(224,976)],
        [(190,862),(202,823),(429,823),(440,862)],[(249,648),(254,617),(377,617),(383,648)],
        [(293,503),(311,211),(319,211),(337,503)],[(286,532),(344,532),(357,586),(273,586)],
        [(257,688),(373,688),(397,785),(235,785)],
        [(90,1127),(136,1067),(178,1084),(161,1127)],
        [(540,1127),(494,1067),(452,1084),(469,1127)]]
    for y,x in [(1169,43),(1208,43)]:
        tracks.append([(x,y),(588,y),(588,y+21),(x,y+21)])
    for x in [65,566]:
        tracks.append(oval(x,745,43,43))
        tracks.append(oval(x,745,20,20))
    return tracks


def portrait():
    tracks=[oval(420,526,363,470),oval(420,526,334,440),
            [(211,363),(295,255),(420,212),(556,254),(633,358),(627,577),(553,722),(420,815),(283,720),(215,568)],
            [(420,432),(453,570),(421,586),(388,570)],
            [(336,644),(401,622),(421,636),(444,622),(505,644),(420,685)],
            [(331,161),(421,111),(508,161),(420,188)],
            [(338,852),(420,877),(501,852),(467,926),(367,926)]]
    for side in [1,-1]:
        def flip(pts):
            return [(420+side*(x-420),y) for x,y in pts]
        tracks.extend([flip([(241,452),(298,408),(361,448),(299,472)]),
            flip(oval(298,442,14,13)),flip([(238,378),(293,315),(387,337),(390,386),(298,369)]),
            flip([(243,503),(329,520),(353,588),(286,579)]), flip(oval(163,520,26,87)),
            flip([(199,739),(217,646),(265,740),(301,813),(242,812)])])
    return tracks


def length(points):
    return sum(dist(a,b) for a,b in zip(points,points[1:]+points[:1]))


def resample(points,n):
    step=length(points)/n
    here=0
    out=[]
    for a,b in zip(points,points[1:]+points[:1]):
        span=dist(a,b)
        while len(out)<n and len(out)*step<here+span:
            k=(len(out)*step-here)/span
            out.append(tuple(x+(y-x)*k for x,y in zip(a,b)))
        here+=span
    assert len(out)==n
    return out


def number_layout(allpoints, font):
    # Measure each printed number, try neighboring angles, check against
    # every dot or label within reach, then reject unsafe compositions.
    boxes={}
    grid={}
    def neighbors(x,y):
        for a in range(int(x//45)-1,int(x//45)+2):
            for b in range(int(y//45)-1,int(y//45)+2):
                yield from grid.get((a,b),[])
    for i,(x,y) in enumerate(allpoints,1):
        grid.setdefault((int(x//45),int(y//45)),[]).append((i,x,y))
    ranked=[]
    for i,(x,y) in enumerate(allpoints,1):
        near=[p for p in neighbors(x,y) if p[0]!=i]
        ranked.append((min((hypot(x-u,y-v) for _,u,v in near),default=100),i,x,y,near))
    for gap,i,x,y,near in sorted(ranked):
        w=stringWidth(str(i),'Helvetica-Bold',font)/2+.6
        h=font*.48+.7
        assert gap>4,(i,gap,x,y,sorted(near,key=lambda q:hypot(q[1]-x,q[2]-y))[:2])
        for k in range(48):
            angle=k*pi/2+(k%16//4)*pi/8
            dx,dy=cos(angle),sin(angle)
            r=2.7+w*abs(dx)+h*abs(dy)+(k//16)*1.3
            u,v=x+r*dx,y+r*dy
            def safe(j,a,b):
                if hypot(a-u,b-v)<r+.4: return False
                if abs(a-u)<w+2 and abs(b-v)<h+2: return False
                if j in boxes:
                    px,py,pw,ph=boxes[j]
                    if abs(u-px)<pw+w and abs(v-py)<h+ph: return False
                return True
            if all(safe(*p) for p in near):
                boxes[i]=(u,v,w,h)
                break
        if i not in boxes: raise ValueError((i,x,y))
    return boxes


def draw(file,title,tracks,total,size):
    width,height=size
    xs,ys=zip(*(p for t in tracks for p in t))
    scale=min((width-140)/(max(xs)-min(xs)),(height-345)/(max(ys)-min(ys)))
    ranges=[]
    centers=[]
    lengths=[length(t) for t in tracks]
    counts=[round(total*s/sum(lengths)) for s in lengths]
    counts[0]+=total-sum(counts)
    for line,n in zip(tracks,counts):
        assert n>=3
        start=len(centers)+1
        for x,y in resample(line,n):
            centers.append((width/2+(x-(min(xs)+max(xs))/2)*scale,
                            height/2-61-(y-(min(ys)+max(ys))/2)*scale))
        ranges.append((start,len(centers)))
    assert len(centers)==total
    for size_pt in [8.5,8,7.5,7,6.5,6]:
        try:
            labels=number_layout(centers,size_pt)
            break
        except ValueError:
            if size_pt==6: raise
    print(title,total,counts,size_pt)
    c=pdf(file,title,size)
    for key in [False,True]:
        c.setFillColor(HexColor(TEAL))
        c.setFont('Helvetica-Bold',18)
        paper='A0' if max(size)>3000 else 'A1'
        c.drawString(60,height-58,'GENPRINTABLE    /    POSTER STUDIES    /    '+paper)
        c.drawRightString(width-60,height-58, '02   ANSWER' if key else '01   PUZZLE')
        c.setFillColor(HexColor(INK))
        c.setFont('Helvetica-Bold',43)
        c.drawString(60,height-116,f'{title}   /   {total:,} dots')
        c.setFont('Helvetica',19)
        c.drawString(60,height-157,'Close each numbered range back to its first dot. Lift your pencil between ranges. Follow these loops in order.')
        c.setFont('Helvetica-Bold',18)
        for row in range(0,len(ranges),10):
            c.drawString(60,height-194-30*(row//10),'     /     '.join(f'{a} - {b}' for a,b in ranges[row:row+10]))
        c.setFont('Helvetica',17)
        c.drawString(60,40,f'genprintable.com      Print the puzzle at full {paper} size or tile page 1 at 100% in Poster mode. Use Fit only for the key.')
        c.setFont('Helvetica-Bold',size_pt)
        if key:
            c.setLineWidth(2.4)
            c.setStrokeColor(HexColor(TEAL))
            for a,b in ranges:
                loop=centers[a-1:b]
                c.lines([(*p,*q) for p,q in zip(loop,loop[1:]+loop[:1])])
        for i,(x,y) in enumerate(centers,1):
            c.circle(x,y,1.6,fill=1,stroke=0)
            if not key:
                u,v,_,_=labels[i]
                c.drawCentredString(u,v-size_pt*.34,str(i))
        c.showPage()
    c.save()
    with fitz.open(file) as doc:
        pix=doc[1].get_pixmap(matrix=fitz.Matrix(940/width,940/width))
        pix.save(IM/(file.stem+('.jpg' if file.parent==DL else '.png')))


def log_sheet():
    file=DL/'hardest-dot-to-dot-completion-time-statistics-chart.pdf'
    c=pdf(file,'Dot puzzle time log')
    c.setFillColor(HexColor(TEAL))
    c.setFont('Helvetica-Bold',13)
    c.drawString(40,775,'GENPRINTABLE    /    PERSONAL RECORD')
    c.setFillColor(HexColor(INK))
    c.setFont('Helvetica-Bold',30)
    c.drawString(40,717,'Dot puzzle time log')
    c.setFont('Helvetica',12)
    c.drawString(40,683,'Time one puzzle at a time. Subtract breaks and write down active minutes.')
    c.drawString(40,660,'To compare different sizes, divide minutes by the dot count and multiply by 100.')
    c.setFont('Helvetica-Bold',11)
    for x,name in zip([40,220,280,362,441],['Puzzle / date','Dots','Elapsed','Breaks','Min per 100 dots']):
        c.drawString(x,610,name)
    c.setStrokeColor(HexColor(TEAL))
    for row in range(11):
        c.line(40,595-row*40,551,595-row*40)
    c.setFont('Helvetica',12)
    c.drawString(40,140,'Example only     600 dots in 80 minutes with a 20 minute break = 10 min per 100 dots.')
    c.drawString(40,112,'Circle the middle rate after sorting your records from fastest to slowest.')
    c.drawString(40,90,'For an even number of records, average the two middle rates.')
    c.drawString(40,45,'genprintable.com')
    c.showPage()
    c.save()
    with fitz.open(file) as doc:
        doc[0].get_pixmap().save(IM/(file.stem+'.jpg'))


if __name__=='__main__':
    log_sheet()
    draw(DL/'printable-vintage-car-dot-to-dot-750-hard.pdf','Sunday roadster',vintage(),750,landscape(A1))
    draw(DL/'detailed-animal-connect-the-dots-600-adults.pdf','Reef traveler',turtle(),600,landscape(A1))
    draw(ROOT/'printable-pdf/eiffel-tower-connect-the-dots-adults-1800-dots.pdf','Paris ironwork',iron(),1800,A0)
    draw(IM/'iconic-portrait-connect-the-dots-advanced-1500-dots.pdf','The stargazer',portrait(),1500,A0)
