"""Hearing chart, sighting lens and a top-down trajectory round the reef."""
from math import pi, sin, cos, atan2, degrees
from random import Random
from vector import (
    NAVY, NIGHT, JADE, MINT, CREAM, PEARL, GOLD, SUN, CINNABAR, LAGOON, NONE, polar, tr,
    xy, step
)
from bay import motes
from harbor import overhead_boat


def dial(c,t,x,y,r,pale=GOLD,opa=1,small=False):
    """Constellation rings with distance marks on separate rotating discs."""
    with c.g(tr(x,y,r/300,2.7*t)):
        c.c(0,0,300,NONE,pale,1.3,.86*opa)
        c.c(0,0,312,NONE,pale,1.95,.72*opa,'1 9')
        c.c(0,0,283,NONE,pale,2.1,.81*opa)
        for i in range(12):
            a=30*i
            c.l('M'+xy(*polar(0,0,289,a))+'L'+xy(*polar(0,0,309,a)),pale,1.5,opa)
            if i%3==0:
                c.star(*polar(0,0,302,a),14,pale,opa)
        if small:
            return
        c.c(0,0,324,NONE,pale,.85,.55*opa)
        with c.g(tr(a=-t*6)):
            for i in range(4):
                a=90*i
                c.a(0,0,292,a,a+47,pale,3.4,.7*opa)
                c.c(*polar(0,0,292,a+47),4.4,pale,op=opa)
                c.c(*polar(0,0,292,a+47),8.4,NONE,pale,1.6,.9*opa)
        with c.g(tr(a=3*t)):
            for i in range(5):
                a=i*72
                c.a(0,0,345,a,a+37,pale,1.3,.51*opa)
                c.star(*polar(0,0,345,a+37),8,pale,opa)
                c.c(*polar(0,0,345,a+37),14,NONE,pale,1,.76*opa)


def windrose(c,t,x,y,r):
    dial(c,t*.35,x,y,r,GOLD,.88,True)
    with c.g(tr(x,y,r/300)):
        for i in range(8):
            with c.g(tr(0,0,1 if i%2==0 else .71,i*45)):
                c.p('M0 -280 L39 -62 L0 -7 L-38 -62Z','@lacquer',GOLD,4)
                c.p('M0 -278 V-14 L-35 -62Z','@gold')
        c.c(0,0,51,'@coral',GOLD,4)
        c.star(0,0,43,PEARL)


def coast_path(r,offset,t=0,phase=0):
    pts=[]
    for i in range(72):
        a=2*pi*i/72
        bend=(1+.12*sin(a*3+phase)+.064*cos(a*5+phase*2)
              +.036*sin(a*8+t*.63)+.045*sin(a*2-phase-.3*t))
        radial=r*bend+offset*(1+.12*sin(a*4+.18*t))
        pts.append((radial*cos(a),radial*sin(a)))
    return 'M'+'L'.join(xy(*p) for p in pts)+'Z'


def island(c,t,x,y,r,ratio=.78,angle=0,mode='chart',seed=4):
    with c.g(tr(x,y,1,angle,ratio)):
        map_view=mode=='chart'
        for i in range(8,0,-1):
            d=coast_path(r,i*r*.088,t,seed)
            col=GOLD if map_view and i==3 else (PEARL if i==1 else JADE)
            c.p(d,col,col,1.5+i*.1,.025 if i>1 else .18)
            c.l(d,col,1.8 if i>1 else 3.1,.79-(i-1)*.081,'49 6 5 7' if i%3==1 else None)
        d=coast_path(r,0,0,seed)
        c.p(d,'@lacquer' if map_view else '#164455',GOLD if map_view else MINT,4.3)
        for j in range(4):
            path=coast_path(r,-r*.094*(j+1),0,seed)
            c.p(path,NAVY,op=.24)
            c.l(path,GOLD if j==0 else LAGOON,2.1,.85)
        rng=Random(seed)
        for k in range(12):
            a=rng.uniform(0,360)
            x0,y0=polar(0,0,r*(.02+.55*rng.random()),a)
            s=r*(.14+.54*rng.random())/60
            with c.g(tr(x0,y0,s,rng.uniform(-18,19))):
                c.p('M-59 38 L-23 -9 L-13 -3 L8 -54 L59 26 Q-6 55 -59 38Z','@lacquer',NIGHT,3)
                c.p('M-10 -2 L7 -49 L-1 8 L-39 21 L-17 0Z',LAGOON)
                c.p('M8 -53 L30 -17 L12 -24 L-5 -16Z',GOLD if map_view else MINT)
                c.l('M-52 35 Q-8 41 42 28',JADE,2,.7)


def map_water(c,t):
    c.radial('mapSea',['#277f81','#145566','#07283b'],.49,.42,.79)
    c.rect(0,0,1920,1080,'@mapSea')
    paths=[[],[]]
    for i in range(54):
        y=i*25-102
        d='M'
        for j in range(33):
            x=j*64-64
            q=.0087*x+.0143*y+t*.54
            yy=y+18*sin(q)+31*cos(q*.33-y*.01-t*.34)
            d+=('L' if j else '')+xy(x,yy)
        paths[i%2].append(d)
    c.l(''.join(paths[0]),MINT,1.8,.18,'16 34 40 35 8 20')
    c.l(''.join(paths[1]),JADE,1.2,.24)
    rng=Random(449)
    for i in range(52):
        x=(rng.uniform(0,2080)-23*t)%2080-80
        y=rng.uniform(-36,1116)+11*sin(i+t*.83)
        c.star(x,y,4+3*sin(i),MINT,.18+.18*sin(i+t*3.62))


def echo_chart(c,t,u):
    map_water(c,t)
    # The chart is a subjective image, drawn by the receiver as the signal arrives.
    with c.g(tr(-144*u, -30*u)):
        for i in range(14):
            c.l(f'M{i*170-87} 0 l-200 1200',JADE,1.8,.27)
        for i in range(6):
            c.l(f'M0 {i*184-48} l2390 204',JADE,1.8,.27)
        windrose(c,t,1680,342,179)
        island(c,t,118,220,417,.67,-31,seed=21)
        island(c,t,1529,1043,449,.74,-23,seed=37)
        island(c,t,1326,548,137,.73,36,seed=14)
        for k in range(5):
            x0,y0=polar(450,656,270,195+k*33)
            c.c(x0,y0,6,GOLD)
        dial(c,t,471,633,243,MINT,.82)
        c.c(471,633,191,NONE,GOLD,2,.73,'12 12 2 12')
        c.c(471,633,122,NONE,CREAM,2,.8)
        c.l('M149 634 H786 M470 293 V974',GOLD,2.3,.62)
        c.c(471,633,84,'@lacquer',GOLD,4)
        with c.g(tr(471,633,.74)):
            c.p('M69 -34 C22 -117 -92 -58 -74 11 C-53 94 29 80 41 34 C59 -16 2 -46 -26 -14 C-53 18 -1 51 11 17 C0 31 -19 6 -4 1 C11 -7 27 7 18 32 C-5 74 -64 15 -40 -22 C-2 -85 68 -5 72 34 Q88 -9 69 -34Z','@coral',GOLD,5)
            c.star(0,7,14,PEARL)
        # Two short displacements and one longer return.
        for i,at in enumerate((.02,.16,.30)):
            q=step(u,at,at+(.32 if i==2 else .19))
            if 0<q<1:
                c.a(471,633,92+q*496,-48,39,GOLD,6 if i==2 else 3,1-.63*q)
                c.a(471,633,78+q*496,-47,38,PEARL,2,1-.65*q)
                c.c(471,633,174,'@aura',op=1-q)
        c.l('M601 615 Q906 487 1214 516',GOLD,3,.73,'6 12')
        for i,w in enumerate((39,39,105)):
            x=685+i*65
            c.rect(x,409,w,10,'@gold',op=step(u,.04+i*.14,.08+i*.14),rx=5)
            c.star(x+w*.5,387,7,PEARL,step(u,.04+i*.14,.08+i*.14))
        x,y=914+211*u,541-25*u
        dial(c,t,x,y,131,CINNABAR,.8,True)
        overhead_boat(c,t,x,y,.57,-8)
        c.star(1133,414,16,GOLD,step(u,.55,.7))
        c.l('M1203 364 L1254 410 M1254 364 L1203 410',CINNABAR,7,step(u,.55,.7))
        if u>.51:
            c.c(1229,387,33+(u-.51)*243,NONE,CINNABAR,4,1-step(u,.7,1))
    motes(c,t,36)


def lens(c,t,x,y,r):
    """Cropped brass sight with tracking marks. The aperture leaves the action open."""
    d=(f'M-100 -100 H2100 V1200 H-100 Z M{xy(x-r,y)} '
       f'A{r} {r} 0 1 0 {xy(x+r,y)} A{r} {r} 0 1 0 {xy(x-r,y)}Z')
    c.p(d,NIGHT,op=.84)
    c.c(x,y,r,NONE,'@gold',8,.9)
    dial(c,t,x,y,r*300/277,GOLD,.85)
    for i in range(4):
        with c.g(tr(x,y,1,90*i)):
            c.l(f'M0 {-r:.1f} v82',GOLD,3.4,.94)
            c.p(f'M-10 {-r+54:.1f} h20 l-10 24Z',GOLD)
            c.a(0,0,r*.94,-123,-54,CREAM,2,.7,'3 12')
    c.a(x,y,r*.85,207,269,PEARL,8,.37)
    c.a(x,y,r*.87,190,218,PEARL,1.8,.6)
    c.a(x,y,r*.8,19,52,PEARL,5,.33)


def course(q):
    x=173+1540*q+72*sin(q*2*pi)
    y=238+575*step(q,.215,.748)+20*sin(q*1.4*pi)
    return x,y


def wake(c,t,u,offset,side):
    points=[]
    for i in range(50):
        v=i/49
        k=u-v*.82
        x,y=course(k)
        x1,y1=course(k+.001)
        a=atan2(y1-y,x1-x)
        z=(29+offset+215*v+7*cos(23*v+t*3))*side
        points.append((x-z*sin(a),y+z*cos(a)))
    return 'M'+'L'.join(xy(x,y) for x,y in points)


def turn(c,t,u):
    map_water(c,t)
    with c.g(tr(49-94*u,18*sin(2*pi*u))):
        # The suggested course becomes a reflection, broken into dashes at the far end.
        route='M'+'L'.join(xy(*course(i/120)) for i in range(-18,160))
        c.l(route,SUN,64,.24)
        c.l(route,GOLD,34,.33)
        c.l(route,CREAM,7,.92,'18 22')
        for i in range(23):
            x,y=course((i*.064+t*.13)%1.46-.1)
            c.c(x,y,75,'@aura',op=.5)
            c.star(x,y,9+7*sin(i+t*3.34),PEARL)
        # The hull follows the analytic tangent, never flips between almost-vertical headings.
        x,y=course(u)
        x1,y1=course(u+.001)
        a=degrees(atan2(y1-y,x1-x))
        for sign in (-1,1):
            for k in range(3):
                d=wake(c,t,u,k*17,sign)
                c.l(d,CREAM if k==0 else MINT,7-1.8*k,.83-.13*k,'34 2 47 12 23 4' if k==0 else '17 9 52 5 78 12')
        island(c,t,1296,196,343,.84,-31,'sea',32)
        island(c,t,907,161,145,.69,35,'sea',15)
        island(c,t,143,959,372,.73,-22,'sea',42)
        island(c,t,580,802,147,.6,24,'sea',27)
        island(c,t,1960,556,129,.78,-55,'sea',63)
        overhead_boat(c,t,x,y,1.05,a)
    motes(c,t,38,1121,.95,True)
