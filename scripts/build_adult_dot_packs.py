"""Generate four original adult dot-to-dots, answer keys and paper-size editions."""
from bisect import bisect_left
from dataclasses import dataclass
from math import dist, pi, sin
from random import Random

import fitz
from PIL import Image
from reportlab.lib.pagesizes import A4, letter
from reportlab.pdfgen.canvas import Canvas

from build_printables import GREEN, INK, OUT, PALE, label_position, polygon


@dataclass(frozen=True)
class Track:
    points: list
    closed: bool


@dataclass(frozen=True)
class Puzzle:
    slug: str
    name: str
    size: float
    tracks: tuple


def curve(start, *segments):
    """Describe an original outline with connected cubic Bézier segments."""
    points = [start]
    for a, b, end in segments:
        x, y = points[-1]
        for i in range(1, 65):
            t = i / 64
            u = 1 - t
            points.append((u**3*x + 3*u*u*t*a[0] + 3*u*t*t*b[0] + t**3*end[0],
                           u**3*y + 3*u*u*t*a[1] + 3*u*t*t*b[1] + t**3*end[1]))
    return points


def smooth(points, number, closed=False):
    lengths = [0.]
    for previous, current in zip(points, points[1:]):
        lengths.append(lengths[-1] + dist(previous, current))
    assert lengths[-1] > 0 and (not closed or points[0] == points[-1])
    sampled = [points[0]]
    for i in range(1, number if closed else number-1):
        target = i * lengths[-1] / (number if closed else number-1)
        j = bisect_left(lengths, target)
        x, y = points[j - 1]
        end_x, end_y = points[j]
        t = (target - lengths[j-1]) / (lengths[j] - lengths[j-1])
        sampled.append((x+(end_x-x)*t, y+(end_y-y)*t))
    if not closed:
        sampled.append(points[-1])
    return Track(sampled, closed)


def angular(points, number):
    return Track(polygon(points)(number), True)


def ginkgo():
    start = (238, 62)
    border = curve(start,
        ((221,69),(207,180),(186,227)),
        ((128,252),(63,262),(29,310)),
        ((2,349),(24,392),(64,423)),
        ((88,416),(101,446),(132,455)),
        ((149,450),(161,473),(181,467)),
        ((198,478),(213,448),(240,389)),
        ((251,435),(264,477),(302,470)),
        ((318,486),(342,456),(360,461)),
        ((396,455),(437,421),(451,389)),
        ((477,329),(435,284),(384,263)),
        ((327,240),(269,233),(208,224)),
        ((239,168),(269,47),start))
    return Puzzle('ginkgo-fan','Ginkgo Fan',10,(smooth(border,96,True),))


def moth():
    start = (240,204)
    half = curve(start,
        ((202,128),(147,119),(105,149)),
        ((75,172),(106,217),(122,242)),
        ((67,254),(31,300),(22,350)),
        ((10,408),(32,455),(75,459)),
        ((127,468),(164,410),(207,351)),
        ((210,382),(225,405),(240,405)))
    border = half + list(reversed([(480-x,y) for x,y in half]))[1:]
    wing_start = (88,350)
    ring = curve(wing_start, ((100,411),(152,406),(186,340)),
                 ((158,302),(108,286),wing_start))
    rings = [smooth(ring,18,True), smooth([(480-x,y) for x,y in ring],18,True)]
    antenna = curve((218,419), ((210,455),(177,467),(164,492)))
    return Puzzle('lantern-moth','Lantern Moth',8.5,(smooth(border,114,True),*rings,
                  smooth(antenna,9),smooth([(480-x,y) for x,y in antenna],9)))


def deco():
    outer = [(25,77),(25,320),(64,320),(64,380),(111,380),(111,431),(167,431),
             (167,479),(313,479),(313,431),(369,431),(369,380),(416,380),
             (416,320),(455,320),(455,77)]
    marquee = [(82,115),(82,275),(111,275),(111,329),(144,329),(144,379),
               (191,379),(191,423),(289,423),(289,379),(336,379),(336,329),
               (369,329),(369,275),(398,275),(398,115)]
    doors = [(142,155),(142,273),(193,323),(240,348),(287,323),(338,273),(338,155)]
    diamond = [(240,193),(270,236),(240,279),(210,236)]
    return Puzzle('deco-theatre','Art Deco Theatre',8,(angular(outer,96),angular(marquee,72),
                                                     angular(doors,56),angular(diamond,16)))


def lighthouse():
    outer = [(135,185),(157,221),(188,390),(168,414),(192,430),(192,475),
             (240,527),(288,475),(288,430),(312,414),(292,390),(323,221),(345,185)]
    door = [(217,208),(217,267),(229,283),(251,283),(263,267),(263,208)]
    lamp = [(222,435),(222,463),(258,463),(258,435)]
    sun_start = (358,435)
    sun = curve(sun_start, ((350,475),(385,514),(423,494)),
                ((467,478),(459,425),(418,408)),
                ((389,399),(369,411),sun_start))
    wave = [(18+x*444/500,112+16*sin(x*pi/97)+6*sin(x*pi/51)) for x in range(501)]
    swell = [(46+x*390/500,60+10*sin(x*pi/110)) for x in range(501)]
    cloud = curve((25,462), ((26,489),(43,495),(61,493)),
                  ((72,517),(102,522),(121,500)), ((141,503),(160,488),(155,474)))
    shallows = [(93+x*294/260,21+3*sin(x*pi/79)) for x in range(261)]
    gull = curve((347,367), ((369,390),(384,381),(397,365)), ((417,387),(438,388),(463,380)))
    far_gull = curve((18,358), ((42,383),(58,369),(73,352)), ((93,379),(112,380),(145,364)))
    west = curve((14,270), ((54,292),(107,288),(139,262)))
    east = curve((343,267), ((380,286),(424,280),(468,295)))
    return Puzzle('tidewatch-lighthouse','Tidewatch Lighthouse',7.2,
                  (angular(outer,109),angular(door,14),angular(lamp,8),
                   smooth(sun,32,True),smooth(cloud,20),smooth(gull,12),smooth(wave,52),smooth(swell,43),smooth(shallows,30),smooth(far_gull,13),
                   smooth(west,13),smooth(east,14)))


def title_block(c, width, height, puzzle, answer):
    label = 'Answer key' if answer else 'Worksheet'
    count = sum(len(track.points) for track in puzzle.tracks)
    c.setFillColor(GREEN)
    c.setFont('Helvetica-Bold',11)
    c.drawString(35,height-38,'GenPrintable')
    c.setFillColor(INK)
    c.setFont('Helvetica-Bold',25)
    c.drawString(35,height-76,puzzle.name)
    c.setFont('Helvetica-Bold',12)
    c.drawString(35,height-101,f'{label}  /  {count} numbered dots')
    c.setFont('Helvetica',10.5)
    if answer:
        c.drawString(35,height-123,'Compare the finished lines with your drawing.')
    else:
        c.drawString(35,height-123,'Start at 1. Lift your pencil before each new range. Close = join end back to start.')
        next_dot = 1
        ranges = []
        for track in puzzle.tracks:
            last = next_dot+len(track.points)-1
            ranges.append(f'{next_dot}–{last} {"close" if track.closed else "stop"}')
            next_dot = last+1
        for i in range(0, len(ranges), 4):
            c.drawString(35,height-140-(i//4)*14,'   /   '.join(ranges[i:i+4]))
    c.setStrokeColor(PALE)
    c.line(35,45,width-35,45)
    c.setFillColor(INK)
    c.setFont('Helvetica',9)
    c.drawString(35,30,'Print at actual size  /  Personal and classroom use')
    c.drawRightString(width-35,30,'GenPrintable.com')


def draw(c, dim, puzzle, answer):
    width, height = dim
    title_block(c,width,height,puzzle,answer)
    scale = min((width-84)/480,(height-221)/560)
    left = (width-480*scale)/2
    paths = [[(left+x*scale,66+y*scale) for x,y in track.points] for track in puzzle.tracks]
    all_points = [point for path in paths for point in path]
    if answer:
        c.setStrokeColor(INK)
        c.setLineWidth(1.35)
        for points,track in zip(paths,puzzle.tracks):
            line = c.beginPath()
            line.moveTo(*points[0])
            for point in points[1:]:
                line.lineTo(*point)
            if track.closed:
                line.close()
            c.drawPath(line)
    else:
        numbered = []
        for points,track in zip(paths,puzzle.tracks):
            for i,point in enumerate(points):
                before = points[i-1] if i or track.closed else point
                after = points[(i+1)%len(points)] if i+1<len(points) or track.closed else point
                normal = before[1]-after[1],after[0]-before[0]
                numbered.append((point,normal))
        labels = place_labels(numbered, puzzle.size)
        c.setFillColor(INK)
        c.setFont('Helvetica',puzzle.size)
        for i,((x,y),(cx,baseline)) in enumerate(zip(all_points,labels),1):
            c.circle(x,y,1.45,fill=1,stroke=0)
            c.drawCentredString(cx,baseline,str(i))
    c.showPage()


def place_labels(numbered, size):
    all_points = [point for point, normal in numbered]

    def crowding(index):
        point = all_points[index]
        return sum(max(0,26-dist(point, other))**2 for other in all_points if other != point)

    priority = [crowding(index) for index in range(len(numbered))]
    rng = Random(620)
    for attempt in range(24):
        # Equal-density labels compete for space on either side of a track.
        # A different order lets the same collision checks find another layout.
        order = sorted(range(len(numbered)),
                       key=lambda index: priority[index] + (rng.uniform(-650,650) if attempt else 0),
                       reverse=True)
        occupied = []
        labels = [None]*len(numbered)
        try:
            for index in order:
                point,normal = numbered[index]
                if (index + attempt) % 2:
                    normal = -normal[0],-normal[1]
                labels[index] = label_position(point,normal,str(index+1),size,all_points,occupied)
        except ValueError:
            if attempt == 23:
                raise
        else:
            return labels



def pdf(filename,paper,puzzles):
    path = OUT / f'{filename}.pdf'
    c = Canvas(str(path),pagesize=paper,invariant=1,pageCompression=1)
    c.setAuthor('GenPrintable')
    c.setTitle(puzzles[0].name if len(puzzles)==1 else 'Free Adult Connect-the-Dots Collection')
    for answer in (False,True):
        for puzzle in puzzles:
            draw(c,paper,puzzle,answer)
    c.save()
    return path


def previews(path,slug):
    with fitz.open(path) as doc:
        for page,suffix in ((0,''),(1,'-answer')):
            pix = doc[page].get_pixmap(matrix=fitz.Matrix(.73,.73),alpha=False)
            Image.frombytes('RGB',(pix.width,pix.height),pix.samples).save(OUT/f'{slug}{suffix}.webp',quality=84)


if __name__ == '__main__':
    adult = (ginkgo(),moth(),deco())
    for suffix,paper in (('a4',A4),('letter',letter)):
        for puzzle in (*adult,lighthouse()):
            path = pdf(f'{puzzle.slug}-{suffix}',paper,(puzzle,))
            if suffix=='a4':
                previews(path,puzzle.slug)
        pdf(f'adult-dot-to-dot-pack-{suffix}',paper,adult)
