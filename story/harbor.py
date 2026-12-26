"""Lantern, wooden packet boat, chime at the hull and overhead view."""
from math import pi, sin, cos
from random import Random
from vector import (
    NAVY, NIGHT, JADE, MINT, CREAM, PEARL, GOLD, BRASS, COPPER, CINNABAR, NONE, tr, around
)
from motifs import whirl
from bay import flicker, flare


def spall(c,t,x,y,s=1,seed=15,start=0,amount=1,drift=-1):
    if amount<=.01:
        return
    rng=Random(seed)
    for i in range(25):
        q=((t-start)*.64+i*.323)%1
        a=rng.uniform(0,3*pi)
        xx=x+drift*s*(q*rng.uniform(73,317)+17*sin(a+q*7))
        yy=y+s*(13*cos(a+q*4)-q*rng.uniform(60,185))
        r=s*rng.uniform(1.1,4.2)
        op=sin(pi*q)*amount
        if i%3:
            c.c(xx,yy,r,GOLD if i%2 else CINNABAR,op=op)
        else:
            c.c(xx,yy,r*5.8,'@aura',op=op)
            c.star(xx,yy,r*2,PEARL,op)


def signal(c,t,x,y,s=1,on=1,number=3):
    """An offshore lantern with inlaid tide lines. (x, y) marks its light."""
    pulse=flicker(t,number)
    b=on*(.68+.32*pulse)
    with c.g(tr(x,y,s)):
        c.c(0,0,352,'@aura',op=.75*b)
        # A split oak tripod, wood grain and tie bands.
        for d in [-1,1]:
            with c.g(tr(0,0,d,0,1)):
                c.p('M25 92 H51 L92 362 H58Z','@wood',NIGHT,6)
                c.l('M46 120 L79 351 M41 154 Q43 217 74 327',BRASS,3.7)
                c.l('M54 174 L74 317',GOLD,1.5,.86)
                c.p('M51 241 L77 233 L80 254 L52 260Z','@copper',NAVY,3)
        c.p('M-54 94 L47 92 L43 349 L-61 345Z','@wood',NIGHT,7)
        c.p('M-33 108 L23 113 L28 345 L-35 346Z','@lacquer',BRASS,4)
        c.l('M-43 128 Q-29 158 -45 221 Q-55 249 -48 336 M35 118 Q31 212 39 304',CINNABAR,2.5,.7)
        c.p('M-78 94 Q-49 177 0 185 Q59 168 81 95Z','@sea',GOLD,3)
        c.p('M-56 104 Q-37 148 0 173 Q40 149 55 102Z','@lacquer',GOLD,2)
        c.star(0,141,16,GOLD)
        for k in range(number):
            y0=212+21*k
            c.p(f'M-16 {y0} L0 {y0-5} L16 {y0} L0 {y0+5}Z','@gold')
        c.p('M-75 308 L69 307 L91 354 L-87 349Z','@lacquer',NIGHT,5)
        c.l('M-76 319 H72 M-81 335 H83',GOLD,4)
        c.p('M-124 84 Q-99 75 -91 22 Q-52 -120 0 -143 Q89 -65 103 59 Q105 77 125 84 L77 107 Q55 117 -83 110Z','@lacquer',NIGHT,7)
        c.p('M-75 45 C-84 -13 -18 -89 0 -115 Q26 -80 65 -16 Q94 44 65 85 H-64Z',
            '#143f50',BRASS,4.5)
        if on>.01:
            c.linear('flame',[(0,'#ff722f',1),(.46,'#ffc252',1),(.78,'#fff6c5',1),(1,'#ffbd49',1)])
            c.p('M-75 45 C-84 -13 -18 -89 0 -115 Q26 -80 65 -16 Q94 44 65 85 H-64Z','@flame',GOLD,4,b)
            c.p(f'M0 {(-80-11*pulse):.1f} C-7 -33 -60 19 -38 53 Q-14 93 23 58 Q46 35 24 -4 Q13 23 0 16 Q4 -23 0 {(-80-11*pulse):.1f}Z',PEARL,op=b)
            c.c(0,3,108,'@aura',op=.69*b)
        c.p('M-96 36 Q-117 -39 -51 -94 Q-31 -109 0 -137 Q-18 -92 -42 -76 Q-81 -14 -96 36Z','@gold',NIGHT,2.6)
        c.p('M96 36 Q115 -43 51 -94 Q31 -109 0 -137 Q18 -92 42 -76 Q81 -14 96 36Z','@gold',NIGHT,2.6)
        c.l('M-34 81 Q-56 -7 -1 -114 M34 83 Q52 -16 0 -114',BRASS,4)
        c.l('M-37 80 Q-59 -7 -4 -114 M31 84 Q50 -16 -3 -114',GOLD,2.2)
        c.p('M-127 65 Q-108 95 0 91 Q111 92 125 65 Q107 120 0 116 Q-109 119 -127 65Z','@wood',NIGHT,5)
        c.l('M-121 76 Q-76 103 0 97 Q79 103 117 76 M-81 101 Q-20 119 83 101',GOLD,3)
        c.p('M0 -132 Q-44 -120 -35 -162 Q-13 -151 0 -169 Q19 -151 35 -162 Q44 -120 0 -132Z','@sea',GOLD,3)
        c.c(0,-166,17,'@gold',NIGHT,3)
        c.p('M0 -229 Q16 -207 15 -200 Q12 -181 0 -171 Q-14 -188 -14 -200 Q-12 -214 0 -229Z','@coral',GOLD,3)
        c.star(0,-200,9,CREAM)
        c.p('M-108 39 Q-132 60 -76 76 H67 Q126 67 104 39 Q99 53 73 53 H-77 Q-97 56 -108 39Z','@sea',GOLD,3.8)
        c.l('M-87 65 H79',JADE,2)
        c.star(0,65,13,GOLD)
        if on>.01:
            flare(c,0,-6,142,b*.78)
            c.star(0,-10,18*pulse,PEARL,b)


def brass_lamp(c,t,x,y,s=1,angle=0):
    with c.g(tr(x,y,s,angle)):
        c.l('M0 -32 V-7',GOLD,3.4)
        c.e(0,18,26,33,'@coral',NIGHT,4)
        c.e(0,17,18,29,'@gold',BRASS,2)
        c.e(0,17,6,28,CREAM)
        c.rect(-14,-15,28,8,'@lacquer',GOLD,1.5,rx=2)
        c.rect(-13,44,26,8,'@lacquer',GOLD,1.5,rx=2)
        c.l('M0 52 V63',GOLD,2.5)
        c.c(0,16,86,'@aura',op=.7*flicker(t,x))
        c.c(0,17,22,'@mist',op=.77)


def ring_echoes(c,t,x,y,cues,limit=200,sw=3,color=GOLD,duration=1.05,stretch=1):
    for i,at in enumerate(cues):
        u=(t-at)/(duration*(1.5 if i==2 else 1))
        if 0<u<1:
            r=(12+limit*u)*(1.44 if i==2 else 1)
            c.e(x,y,r,r*stretch,NONE,color,sw*(1.5-u),1-u)
            c.e(x,y,r*.93,r*.93*stretch,NONE,PEARL,sw*.52,.8*(1-u))
            c.star(x,y,14+16*(1-u),CREAM,1-u)
            c.c(x,y,72,'@aura',op=1-u)


def packet(c,t,x,y,s=1,angle=0,cues=(),spray=True):
    """Boat profile, pivoted just below the gunwale. Bow faces screen right."""
    with c.g(tr(x,y,s,angle)):
        # Rigging and separate, wind-loaded canvas panels.
        heel=-2+2.4*sin(t*2.31)
        with c.g(around(5,-53,heel)):
            c.l('M-225 -18 L-22 -326 L202 -21',NAVY,4)
            c.l('M-18 -343 L-12 -37',NIGHT,15)
            c.l('M-18 -343 L-12 -37',BRASS,7)
            c.l('M-23 -336 L-17 -122',GOLD,2)
            c.c(-19,-344,10,'@gold',NAVY,2)
            dy=11*sin(t*4.77)
            c.p(f'M-24 -338 Q-51 {-350+dy:.1f} -97 {-329+dy:.1f} L-128 {-335+dy:.1f} L-108 {-312+dy:.1f} L-126 {-298+dy:.1f} Q-72 {-319+dy:.1f} -24 -309Z','@coral',NIGHT,3)
            c.l(f'M-30 -334 Q-68 {-341+dy:.1f} -98 {-325+dy:.1f}',GOLD,2.8)
            c.p('M-32 -303 Q-83 -291 -120 -226 Q-177 -142 -150 -82 L-31 -92Z','@spray',NIGHT,4)
            c.l('M-35 -285 Q-92 -264 -126 -193 M-34 -221 L-141 -184 M-34 -161 L-153 -136 M-34 -106 L-148 -93',GOLD,3)
            billow=12*sin(t*2.71)
            full=f'M-4 -315 Q{147+billow:.1f} -248 {159+billow:.1f} -117 Q{92+billow:.1f} -78 -3 -84Z'
            c.p(full,'@coral',NIGHT,5)
            with c.g(clip=c.clip(full)):
                c.p('M8 -302 Q37 -251 54 -84 L-4 -82Z',CREAM,op=.2)
                c.p(f'M56 -285 Q{128+billow:.1f} -191 111 -98 L187 -102 L165 -218Z','@ember',op=.54)
                c.p('M49 -179 Q87 -236 118 -174 Q88 -202 49 -179Z',CREAM)
                c.c(85,-167,9,PEARL)
                for i in range(5):
                    yy=-274+43*i
                    c.l(f'M0 {yy} Q96 {yy-1} 171 {yy-32}',COPPER,6)
                    c.l(f'M0 {yy-3} Q96 {yy-4} 171 {yy-35}',GOLD,2.5)
            c.l(f'M5 -303 Q{135+billow:.1f} -242 {151+billow:.1f} -123 Q86 -93 7 -93Z',GOLD,3)
        c.l('M-203 -52 L-182 -92 H-80 L-63 -45',NIGHT,7)
        c.p('M-187 -15 V-74 H-63 V-19Z','@wood',NIGHT,4)
        for i in range(4):
            c.rect(-178+i*28,-73,20,22,'@gold',BRASS,2)
        c.p('M-214 -70 Q-179 -121 -116 -116 Q-74 -112 -43 -68 Q-99 -87 -214 -70Z','@lacquer',NIGHT,5)
        c.l('M-210 -72 Q-177 -85 -59 -76',GOLD,3)
        c.l('M-176 -88 Q-137 -114 -98 -103',MINT,2)
        c.l('M149 -43 L169 -136 L213 -144',NIGHT,7)
        c.l('M150 -43 L170 -136 L213 -144',BRASS,3)
        brass_lamp(c,t,203,-117,.8,6*sin(4*t)+angle*.43)
        brass_lamp(c,t,-201,-75,.6,5*sin(4*t+.3))
        for i in range(3):
            x0=59+i*32
            c.l(f'M{x0} -17 V-81',NAVY,4)
            brass_lamp(c,t+i,x0,-58,.57,(i-1)*4)
        # Curved hardwood boards and a self-contained hull signal.
        c.p('M-263 -74 Q-186 -12 -16 -24 Q149 -17 267 -79 Q245 -30 195 35 Q110 88 -122 75 Q-222 67 -263 -74Z','@wood',NIGHT,8)
        c.p('M-243 -46 Q0 23 242 -53 Q214 -5 180 19 Q-55 86 -202 33Z','@ember',BRASS,4)
        c.l('M-260 -65 Q-44 24 263 -70 M-243 -48 Q-11 26 246 -50',GOLD,4.7)
        c.l('M-210 27 Q-63 78 172 24 M-178 51 Q-51 97 141 51',BRASS,3.5)
        c.l('M-211 10 Q-73 57 185 4 M-157 43 Q-72 65 8 51',GOLD,1.5,.91)
        c.p('M174 -21 Q206 -33 234 -33 Q215 -7 178 6Z','@gold',NAVY,3)
        c.c(201,-17,10,'@lacquer',CREAM,1.5)
        c.c(203,-21,3,PEARL)
        whirl(c,-143,6,.89,9,GOLD)
        whirl(c,124,4,.73,-11,GOLD)
        c.p('M-62 0 Q11 12 58 -7 L53 15 Q21 33 -53 22Z','@lacquer',GOLD,2.4)
        for i,xx in enumerate([-27,-8,12,32]):
            c.c(xx,10,4 if i!=2 else 7,'@gold')
        hit=max([0]+[max(0,1-abs(t-k)*7.5) for k in cues])
        with c.g(around(-83,-105,-16+20*hit)):
            c.p('M-95 -116 L-86 -132 L-69 -122 L-63 -25 L-91 -16Z','@wood',NIGHT,4)
            c.l('M-87 -112 L-79 -35',GOLD,2.4)
            c.c(-77,-26,19,'@gold',NAVY,4)
            c.c(-77,-26,10,'@coral',GOLD,1.4)
        if spray:
            c.p('M-339 35 Q-273 83 -175 61 Q-69 94 113 50 Q61 94 -89 92 Q-306 100 -339 35Z','@spray')
            c.l('M-341 81 Q-268 109 -75 101 M-280 103 Q-150 120 -7 102',MINT,4,.8)
            for i in range(19):
                v=(t*1.63+.23*i)%1
                xx=173+5.7*i-v*(46+i*5)
                yy=39+v*28-v*(1-v)*(169+94*cos(i*3))
                c.e(xx,yy,5+3*cos(i),4+3*cos(i),PEARL,op=sin(pi*v)*.94)
            c.p('M114 66 Q209 38 224 18 Q239 10 249 19 L222 27 Q271 17 263 40 Q228 24 203 49 Q173 67 114 66Z','@spray')
        ring_echoes(c,t,-73,-8,cues,178,4,CREAM)


def overhead_boat(c,t,x,y,s,angle):
    """Top view with sail, cargo, wakes and oars. Bow follows the path tangent."""
    with c.g(tr(x,y,s,angle)):
        c.e(-10,14,172,80,'@shade')
        c.p('M-162 0 Q-121 -75 -12 -70 Q118 -66 176 0 Q107 76 -7 66 Q-146 72 -162 0Z','@spray')
        c.p('M-153 0 Q-107 -68 20 -55 Q130 -40 169 0 Q112 49 16 57 Q-101 66 -153 0Z','@wood',NIGHT,6)
        c.p('M-129 0 Q-100 -61 9 -44 Q116 -37 146 0 Q84 50 -14 45 Q-101 41 -129 0Z','@lacquer',GOLD,3.8)
        for j in range(4):
            c.rect(-117+j*31,-28,24,56,'@copper',COPPER,2,rx=3)
        for j in range(3):
            c.c(61,(-1+j)*22,12,'@gold',COPPER,2)
            c.c(61,(-1+j)*22,7,PEARL)
        c.p('M-21 -49 Q74 -8 12 58 L-45 53 Q-25 17 -72 -47Z','@coral',NAVY,4)
        c.l('M-62 -39 Q19 -17 -38 49 M-28 -44 Q53 -9 7 51',GOLD,3)
        c.p('M-36 -40 L-24 -42 Q-16 -21 -8 -12Z',CREAM)
        c.l('M-48 -66 Q-3 2 -21 70',COPPER,8)
        c.l('M-48 -66 Q-3 2 -21 70',GOLD,3)
        c.c(-19,0,12,'@gold',COPPER,2)
        c.c(120,0,16,'@coral',GOLD,3)
        c.star(120,0,11,PEARL)
        c.c(120,0,58,'@aura',op=flicker(t))
        for side in [-1,1]:
            with c.g(tr(0,0,1,0,side)):
                a=12*sin(5.1*t)
                with c.g(around(-69,59,a)):
                    c.p('M-53 21 L-80 84 L-96 98 L-94 116 L-72 109 L-68 94 L-49 24Z','@gold',NAVY,3)
                c.l('M155 10 Q74 85 -76 79',CREAM,3,.89)
                c.l('M80 67 Q17 97 -108 96',MINT,2,.74,'33 18')
