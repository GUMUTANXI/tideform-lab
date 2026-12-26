"""Original pieces of the lock shared by the rig, the close-ups and the asset plates."""
import base64
from functools import lru_cache
from io import BytesIO
from math import sin
from vector import NIGHT, JADE, MINT, CREAM, PEARL, GOLD, BRASS, COPPER, NONE, polar, tr


@lru_cache(maxsize=4)
def inlay_data(path):
    """Normalize only the caller-provided ornament. Never load external SVG URLs."""
    from PIL import Image
    with Image.open(path, formats=['PNG']) as original:
        w, h = original.size
        if w != h or not 32 <= w <= 4096:
            raise ValueError('The inlay must be a square 32–4096 px PNG.')
        png = original.convert('RGBA')
    png.thumbnail((1024,1024), Image.Resampling.LANCZOS)
    # A compact reusable copy keeps frame assembly inexpensive.
    data = BytesIO()
    png.save(data, 'PNG')
    return base64.b64encode(data.getvalue()).decode('ascii')


def inlay(c, radius=94):
    ornament = getattr(c, 'inlay', None)
    if ornament is not None:
        if 'inlay-source' not in c.defs:
            code = inlay_data(str(ornament))
            c.defs['inlay-source'] = ('<image id="inlay-source" x="-100" y="-100" '
                'width="200" height="200" xlink:href="data:image/png;base64,'+code+'"/>')
        with c.g(tr(0,0,radius/88), clip=c.clip('M-88 0 A88 88 0 1 1 88 0 A88 88 0 1 1 -88 0Z')):
            c.use('inlay-source')
        return
    with c.g(tr(0,0,radius/94)):
        c.a(0,0,78,187,348,GOLD,1.5)
        c.a(0,0,69,194,276,MINT,1.5)
        c.c(14,-32,16,'@gold')
        c.star(-28,-29,8,PEARL)
        c.p('M-82 11 Q-49 -20 -22 0 Q-10 7 -1 6 Q-37 -67 -82 11Z','@gold')
        c.p('M-87 15 Q-46 -1 -19 20 C18 46 50 50 88 4 Q63 25 39 14 C-4 -6 -19 -23 -87 15Z','@spray')
        c.p('M-77 30 Q-51 18 -12 39 Q43 70 75 32 Q55 46 7 30 Q-45 6 -77 30Z','@gold')
        c.p('M-59 48 Q-37 43 -6 56 Q12 65 38 64 Q6 85 -17 65 Q-46 48 -59 48Z','@glint')
        c.a(0,0,82,55,150,GOLD,1.5)


def petal(c, x=0, y=0, s=1, angle=0, lit=0, hollow=False):
    """Tip points up. Attachment at (0, -53), base at (0, 53)."""
    with c.g(tr(x,y,s,angle)):
        outline = 'M0 -56 C19 -35 42 -14 37 10 C32 32 18 41 0 55 C-16 43 -36 29 -38 9 C-41 -14 -18 -36 0 -56Z'
        if hollow:
            c.p(outline,NIGHT,BRASS,4)
            c.l('M0 -48 C19 -25 32 -11 30 8 Q26 31 0 47 Q-36 24 -29 0 Q-22 -26 0 -48Z',GOLD,1.4,.85,'2 6')
            c.star(0,0,8,GOLD,.9)
            return
        c.p(outline,'@gold',COPPER,3)
        c.l('M-34 12 Q-41 -4 0 -52 Q20 -30 25 -21',PEARL,2.4)
        c.p('M0 -43 C17 -24 30 -11 28 7 Q23 27 0 42 Q-20 26 -26 12 C-34 -8 -17 -24 0 -43Z','@glass',BRASS,2.5)
        c.p('M1 -36 Q23 -14 23 2 Q19 18 6 25 Q15 4 1 -36Z','@spray',op=.75)
        c.p('M-8 28 Q-40 1 -3 -24 Q-20 4 -8 28Z',JADE,op=.62)
        c.p('M0 -28 Q22 3 0 32 Q-17 10 0 -28Z','@coral',GOLD,1.8)
        c.p('M0 -16 C-8 -1 -6 7 0 13 C3 7 5 -1 0 -16Z',GOLD)
        c.c(-16,-11,3.5,PEARL)
        c.c(0,21,2.4,PEARL)
        if lit:
            c.p(outline,'@aura',op=lit)
            c.star(-8,-14,14,PEARL,lit)


def whirl(c, x, y, s=1, angle=0, color=GOLD, op=1):
    """A curling tide incision. Its outer line doubles as a wood grain."""
    with c.g(tr(x,y,s,angle)):
        c.l('M-48 8 Q-19 4 -13 -9 C-4 -27 18 -24 17 -9 C16 4 -1 5 -1 -6 C-1 -11 6 -13 8 -8',color,3,op)
        c.l('M-33 14 C-6 11 -14 -8 -4 -12 M6 8 Q29 5 41 -13',color,1.6,op)
        c.c(24,-8,2.1,color,op=op)


def tide_lock(c, x=0, y=0, s=1, angle=0, closed=True, lit=0, t=0):
    """Six-petal enamel clasp. The upper petal is supplied by Tinghui."""
    with c.g(tr(x,y,s,angle)):
        c.c(0,9,214,'@wood',NIGHT,8)
        c.c(0,4,214,'@gold',BRASS,1.5)
        c.c(0,0,209,'@lacquer',PEARL,2)
        c.c(0,0,202,NONE,'@gold',4)
        c.c(0,0,196,NONE,GOLD,1.5,.9,'1 6.1')
        for k in range(6):
            with c.g(tr(a=60*k)):
                c.p('M-92 -148 Q-58 -194 0 -201 Q61 -193 94 -147 L59 -94 Q1 -123 -59 -95Z','@sea',GOLD,2)
                c.p('M-89 -150 Q-69 -174 -27 -187 Q-57 -153 -48 -115 Q-75 -116 -89 -150Z','@lacquer')
                c.p('M86 -150 Q67 -173 30 -186 Q57 -151 49 -116 Q77 -118 86 -150Z','@lacquer')
                c.l('M-80 -151 Q-71 -164 -44 -175 Q-61 -154 -56 -130 Q-76 -145 -67 -153',JADE,2.7)
                c.l('M57 -133 Q61 -152 43 -176 Q73 -162 77 -150 Q69 -150 63 -141',GOLD,2)
                with c.g(tr(a=30)):
                    c.p('M0 -202 Q-17 -173 0 -125 Q18 -174 0 -202Z','@gold',BRASS,1)
                    c.c(0,-167,6,'@coral',CREAM,1.5)
                    c.c(0,-135,3,CREAM)
                is_gap = (not closed and k==0)
                glow = lit if k==0 else max(lit,.74*max(0,sin(t*4-k*1.3))**10)
                petal(c,0,-166,.98,lit=glow,hollow=is_gap)
        c.c(0,0,119,'@gold',COPPER,3)
        c.c(0,0,112,'@lacquer',PEARL,2)
        c.c(0,0,106,NONE,GOLD,2.7,1,'1.3 5.6')
        c.c(0,0,99,'#0c4553','@gold',4)
        inlay(c,93)
        c.a(0,0,203,193,257,PEARL,2.6,.95)
        c.a(0,0,115,184,224,PEARL,3,.87)
        for a in (30,90,150,210,270,330):
            c.c(*polar(0,0,208,a),4,'@gold',BRASS,1)
        if lit:
            c.c(0,0,370,'@aura',op=.28*lit)
            c.c(0,0,221,NONE,CREAM,2,lit)
            c.star(*polar(0,0,214,245+60*t),37,PEARL,lit)
