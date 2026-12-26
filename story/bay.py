"""Paper-cut bay. The sea, clouds, constellations and cliffs have independent depth."""
from math import pi, sin, cos
from random import Random
from vector import (
    NAVY, NIGHT, JADE, MINT, CREAM, PEARL, GOLD, SUN, BRASS, CINNABAR, LAGOON, BLUSH,
    NONE, polar, tr, xy, around, tint
)
from motifs import whirl

W, H = 1920,1080


def flicker(t,i=0):
    return .85+.09*sin(t*5.21+i*7)+.06*cos(t*8.9+i*2.8)


def flare(c,x,y,r,amount=1):
    if amount<=.002:
        return
    c.e(x,y,r*1.6,r*.78,'@aura',op=.7*amount)
    c.c(x,y,r*.36,'@mist',op=amount)
    c.p(f'M{xy(x-r*1.57,y)} l{r*1.52:.1f} -5 l{r*1.61:.1f} 5 l-{r*1.61:.1f} 4Z',PEARL,op=.6*amount)
    c.star(x,y,r*.2,PEARL,amount)


def motes(c,t,number=48,seed=347,speed=1,glow=False):
    rnd=Random(seed)
    for i in range(number):
        x=(rnd.uniform(10,2120)-speed*t*rnd.uniform(17,62))%2130-100
        y=(rnd.uniform(10,1260)-speed*t*rnd.uniform(10,52))%1270-100
        y+=9*sin(t*1.45+i*4)
        r=rnd.uniform(1,4.5)
        f=.17+.74*(.5+.5*sin(t*2.2+i))
        if i%6==0 and glow:
            c.c(x,y,9*r,'@aura',op=f*.71)
            c.star(x,y,2.8*r,PEARL,f)
        else:
            c.c(x,y,r,GOLD if i%3 else CREAM,op=f*.8)


def stars(c,t,pan):
    rnd=Random(31)
    d=[]
    for i in range(125):
        x=rnd.uniform(-220,2150) - pan*.045
        y=rnd.uniform(0,436)
        if i%6:
            d.append('M'+xy(x,y)+'h1')
        else:
            c.star(x,y,rnd.uniform(3.2,8.8),GOLD if i%2 else PEARL,
                   .54+.34*cos(i+t*1.5),a=13*sin(i+t*.7))
    c.l(''.join(d),PEARL,1.7,.62)
    for x,y,s in [(155,138,1),(1729,283,.65),(807,90,.74),(1144,71,.55)]:
        x-=.045*pan
        c.star(x,y,s*10,GOLD,.8)
        c.c(x,y,s*16,NONE,GOLD,1,.54)


def moon(c,t,x,y,r=171,diagram=True):
    with c.g(tr(x,y,r/175)):
        c.c(0,0,516,'@aura',op=.33)
        c.c(0,0,303,'@mist',op=.24)
        if diagram:
            c.c(0,0,239,NONE,GOLD,1.2,.45)
            c.c(0,0,253,NONE,GOLD,1.3,.71,'1 12')
            c.c(0,0,207,NONE,CREAM,1.8,.71)
            for j in range(3):
                a=95*j+11*t
                c.a(0,0,231,a,a+35,GOLD,2.4,.6)
                c.c(*polar(0,0,239,a+35),5,PEARL)
            for j in range(12):
                a=j*30
                c.l('M'+xy(*polar(0,0,236,a))+'L'+xy(*polar(0,0,248,a)),GOLD,2,.9)
        c.linear('lunar',['#fff7d8','#ffe2a9','#ffb865'])
        c.c(0,0,175,'@lunar',PEARL,3)
        c.a(0,0,163,173,314,CREAM,2,.95)
        c.a(0,0,155,180,220,CREAM,1.5,.85)
        c.p('M-159 69 Q-142 111 -95 144 L102 139 Q136 119 160 68 Q88 125 20 103 Q-84 48 -159 69Z',CINNABAR,op=.2)
        c.p('M-127 -52 Q-47 -101 50 -75 Q125 -48 150 -73 Q134 -80 123 -99 Q77 -69 34 -89 Q-65 -118 -127 -52Z',PEARL,op=.34)
        c.l('M-99 35 H115 M-138 50 H-67 M92 14 H149',PEARL,1.6,.64)
        c.star(97,-47,11,PEARL)


def cloud(c,x,y,s,opacity=1,reverse=False):
    with c.g(tr(x,y,-s if reverse else s,0,s),opacity):
        c.p('M-24 14 H109 Q143 12 160 -4 C171 -19 170 -42 216 -40 Q244 -48 250 -60 C278 -98 365 -80 359 -42 Q416 -47 433 -27 C446 -5 469 -9 516 -9 H643 Q621 -2 545 1 Q456 0 412 14 Q369 26 243 21 Q198 25 182 36 H94 Q141 21 179 21 H8Z','@cloud')
        c.l('M36 8 H96 Q142 9 155 -16 Q169 -46 211 -46 Q229 -46 247 -63 C287 -100 346 -82 363 -46 Q418 -50 435 -30 C451 -8 487 -15 569 -15',GOLD,1.9,.91)
        c.l('M198 -11 Q179 -30 209 -32 H278 Q304 -32 309 -48 Q318 -62 302 -63 Q287 -63 290 -53 H265 M325 -24 Q371 -37 410 -16 Q424 -1 463 -1',CREAM,2.3,.73)
        c.l('M45 25 H111 M-44 21 H-7 M304 31 H442 M466 13 H553',GOLD,2.5,.8)


def sky(c,t,pan=0,mx=1350,my=256,mr=163,light=0,storm=0):
    c.linear('skybow',[
        (0,tint('#061e34','#062841',light),1),
        (.45,tint('#155467','#1a7680',light),1),
        (.76,tint('#308e8f','#66a689',light),1),
        (1,tint(tint('#e9af77','#536b79',storm),'#ffd17b',light),1)])
    c.linear('cloud',['#ffc579','#e8a85d','#7da69a'])
    c.rect(-4,-5,1928,655,'@skybow')
    stars(c,t,pan)
    if mr>0:
        moon(c,t,mx-.05*pan,my,mr)
    for i,(x,y,s,op,rev) in enumerate([
         (-210,323,1.1,.33,False),(792,283,.76,.25,True),(821,200,.67,.29,False),
         (2095,351,1.3,.57,True),(1340,428,.82,.6,True),(53,484,.92,.54,False),
         (688,409,.83,.37,False),(1180,365,.54,.58,False)]):
        x=x-(.11+i*.02)*pan-34*sin(t*.2+i)
        cloud(c,x,y+7*sin(t*.18+i*2),s,op,rev)
    if storm:
        c.rect(0,0,W,650,NAVY,op=.26*storm)


def gulls(c,t,x=770,y=290,s=1):
    for i,(dx,dy,sc) in enumerate([(0,0,.95),(115,-41,.72),(201,8,.55),(-88,35,.6)]):
        with c.g(tr(x+dx*s,y+dy*s+9*sin(t*2.2+i),s*sc,-7+8*sin(t*2+i))):
            h=-16-17*sin(5.42*t+i*1.2)
            c.p(f'M-41 {h:.2f} Q-16 {h-5:.2f} 2 1 Q12 {h-1:.2f} 44 {h+5:.2f} Q21 {h+9:.2f} 4 8 Q0 12 -4 6 Q-19 {h+7:.2f} -41 {h:.2f}Z',CREAM)


def pine(c,x,y,s,col):
    with c.g(tr(x,y,s)):
        c.p('M-8 4 Q4 -39 -2 -73 L-41 -46 Q-55 -55 -59 -39 Q-52 -26 -30 -33 L-14 -43 Q-16 -15 -24 5Z M-2 -72 Q4 -106 -11 -119 Q14 -107 8 -79 L23 -88 Q26 -106 41 -101 Q61 -104 65 -94 Q66 -82 40 -81 L8 -67 Q2 -44 18 -27 Q36 -49 56 -42 Q83 -42 78 -29 Q69 -20 41 -30 L19 -16 L21 4Z M-45 -73 Q-27 -91 -41 -98 Q-56 -106 -71 -94 Q-93 -76 -75 -70Z M-44 -105 Q-60 -136 -22 -141 Q13 -150 30 -125 Q31 -105 -44 -105Z',col)


def cape(c,x,y,s,col,reverse=False,detail=1):
    """One tapered strata of coastal rock. Left land mass rises out of the horizon."""
    with c.g(tr(x,y,-s if reverse else s,0,s)):
        c.p('M-120 51 L-120 -61 Q-15 -128 25 -165 Q70 -195 87 -179 L127 -216 Q148 -217 167 -180 Q192 -136 218 -141 Q243 -149 270 -113 Q301 -76 346 -72 L387 -96 L420 -83 Q468 -20 533 -23 Q613 -18 688 19 L690 72Z',col)
        if detail:
            c.p('M-16 -133 Q64 -154 128 -208 Q106 -173 93 -139 Q48 -75 74 0 L-6 0Z M167 -176 Q190 -140 212 -133 L249 -112 Q191 -122 162 -72 Q202 -142 167 -176Z M277 -94 Q345 -48 377 -78 Q348 -31 249 -28Z',JADE,op=.15)
            c.l('M6 -126 Q69 -187 87 -174 L127 -213 Q151 -207 155 -194 M178 -144 Q231 -75 303 -65 M392 -89 Q423 -84 457 -49',GOLD,1.9,.5)
        for dx,dy,size in [(106,-190,.58),(213,-124,.38),(399,-77,.26),(52,-167,.32)]:
            pine(c,dx,dy,size,col)


def horizon(c,t,pan=0,light=0,storm=0,town=True):
    # Mountains, mist, abstract boathouse lights. These are imaginary forms.
    c.p(f'M-1 640 L-1 453 Q{350-.14*pan:.1f} 419 595 578 Q693 598 770 531 Q864 440 981 522 Q1034 541 1102 506 Q1171 468 1279 500 Q1362 470 1519 522 Q1733 441 1925 366 V651Z','#356d73')
    cape(c,-91-.26*pan,575,.86,'#265c67')
    cape(c,1910-.26*pan,563,.85,'#245667',True)
    cape(c,655-.2*pan,593,.44,'#2b6670')
    c.linear('haze',[(0,GOLD,0),(1,'#f3c98e',.6-.44*storm)])
    c.rect(0,442,W,175,'@haze')
    cape(c,-26-.36*pan,600,1.18,'#103c4b')
    cape(c,1980-.36*pan,621,1.38,'#124052',True)
    if town:
        rng=Random(12)
        # The houses are hand-scaled irregular silhouettes, lit on the water side.
        for i in range(42):
            x=449+i*29-.32*pan+rng.uniform(-9,9)
            y=588+rng.uniform(-10,13)
            size=rng.uniform(.5,1.2)
            with c.g(tr(x,y,size)):
                c.p('M-15 34 L-14 -5 L-22 -4 L-8 -20 H12 L22 -4 L15 -5 V34Z','#103a49')
                if i%4 or light>.5:
                    c.rect(-9,0,6,10,GOLD,op=flicker(t,i))
                    c.rect(2,1,7,9,CREAM,op=.89)
                    if i%5==0:
                        c.c(1,3,29,'@aura',op=.73)
    c.l('M-4 612 H1924',GOLD,3,.7)


def sea(c,t,pan=0,mx=1350,light=0,storm=0):
    c.linear('water',[(0,'#438a8b',1),(.15,tint('#267d83','#397580',storm),1),(.5,'#0b5167',1),(1,'#062334',1)])
    c.rect(-3,612,1926,484,'@water')
    c.linear('lane',[(0,GOLD,.77),(.55,SUN,.47),(1,SUN,0)])
    x=mx-.12*pan
    c.p(f'M{x-35:.1f} 612 l70 0 l257 467 l-587 0Z','@lane',op=.31+.28*light)
    rng=Random(912)
    d,spec=[],[]
    for i in range(116):
        y=615+(rng.random()**2)*449
        depth=(y-615)/446
        sz=3+rng.random()*87*(.12+depth)
        x0=(rng.uniform(-40,2000)-pan*(.29+depth*.8)-t*depth*16)%2110-120
        y+=2.2*depth*sin(t*4.1+i)
        d.append(f'M{xy(x0,y)}h{sz:.2f}')
    c.l(''.join(d),MINT,1.8,.42)
    for i in range(88):
        y=614+rng.random()**1.25*391
        depth=(y-615)/391
        x0=x+(53+159*depth)*rng.uniform(-1,1)+22*sin(i+t*1.4)
        y+=6*depth*cos(i+t*2.83)
        sz=(.47+.55*rng.random())*(50+103*depth)*(.7+.34*sin(i*3.68+t*2.06))
        spec.append(f'M{xy(x0-sz*.5,y)}l{sz*.43:.2f} {-2-2*depth:.2f}l{sz*.67:.2f} {2+3*depth:.2f}l{-sz*.69:.2f} {1+depth:.2f}Z')
    c.p(''.join(spec),GOLD,op=.57+.33*light-.25*storm)
    for j in range(4):
        x0=x+42*sin(j*1.23+t*.94)
        y=684+j*49+4*sin(t*3.45+j)
        c.star(x0,y,6+8*abs(sin(t*2.3+j)),PEARL,.74)


def wave_path(t,y,amp,wavelength,phase=0,speed=1,offset=0,close=True):
    """Cubic Hermite interpolation keeps crests continuous as their phase travels."""
    dx=wavelength/4
    f=2*pi/wavelength
    def sample(x):
        q=f*x+speed*t+phase
        h=amp*(.84*sin(q)+.22*sin(q*1.8+phase-.7*t)+.11*sin(.32*q+t))
        d=amp*f*(.84*cos(q)+.396*cos(q*1.8+phase-.7*t)+.035*cos(.32*q+t))
        return y+h+offset, d
    x=-80
    prev,dp=sample(x)
    d='M'+xy(x,prev)
    while x<1940:
        out,dn=sample(x+dx)
        d+='C'+xy(x+dx/3,prev+dp*dx/3)+' '+xy(x+2*dx/3,out-dn*dx/3)+' '+xy(x+dx,out)
        x,prev,dp=x+dx,out,dn
    return d+('V1370 H-80Z' if close else '')


def wave(c,t,y,amp,wl,col,foam,phase=0,speed=1,engraving=2,op=1):
    p=wave_path(t,y,amp,wl,phase,speed)
    c.p(p,col,foam,2.6,op)
    for i in range(engraving):
        offset=6+i*8+i*i*2.8
        c.l(wave_path(t,y,amp*.9,wl,phase+.05*i,speed,offset,False),foam,
            1.9 if i%2 else 1.4,op*.64/(1+i*.43),'29 12 5 10 79 43' if i%2 else None)


def bay(c,t,pan=0,mx=1350,my=256,mr=163,light=0,storm=0,town=True):
    sky(c,t,pan,mx,my,mr,light,storm)
    horizon(c,t,pan,light,storm,town)
    sea(c,t,pan,mx,light,storm)
    wave(c,t,760,15+11*storm,670,'#12586b','#56b2aa',pan/117,1.21,2,.7)
    wave(c,t,816,23+20*storm,869,'#103e55','#409e9a',2.6+pan/143,1.97,3,.89)


def breaker(c,t,x,y,s=1,reverse=False):
    """A crest with a moving, articulated lip, incised foam and ballistic spray."""
    yaw=2.8*sin(t*2.8)
    x+=s*28*sin(t*1.91)
    y+=s*19*cos(t*2.34)
    with c.g(tr(x,y,-s if reverse else s,yaw,s)):
        c.p('M-157 219 Q-43 228 63 116 C150 8 313 -11 350 98 Q291 92 261 130 Q331 179 442 161 L621 384 L-157 384Z','@lacquer')
        c.p('M-100 216 C43 198 52 42 194 20 Q282 4 325 38 Q178 0 193 101 Q203 162 309 202 Q152 181 130 96 Q19 218 -100 216Z','@sea')
        for i in range(4):
            c.l(f'M-85 {240+12*i} Q22 {205+17*i} 124 {118+15*i} Q{231-5*i} {219+23*i} 435 {198+13*i}',JADE,3-i*.4,.74)
        c.l('M-134 213 Q2 202 83 88 Q127 37 195 22',GOLD,2.9)
        with c.g(around(193,74,sin(t*2.77)*6)):
            c.p('M-42 190 Q62 104 106 54 Q161 2 231 7 Q295 1 341 47 Q389 87 333 115 Q317 84 293 93 Q271 97 296 121 Q285 144 246 119 Q219 105 230 81 Q222 56 198 66 Q166 41 141 69 Q94 53 66 128 Q27 165 -42 190Z','@spray')
            c.p('M69 113 Q121 43 142 58 Q181 28 209 51 C277 20 332 65 342 91 C347 37 258 -11 159 24 Q108 41 69 113Z',PEARL)
            c.p('M239 61 Q256 81 249 96 Q248 117 276 127 Q263 98 280 87 Q269 60 239 61Z',PEARL)
            c.l('M177 21 Q216 0 261 11 C324 24 373 71 343 99',GOLD,3.2,.86)
            c.l('M155 65 Q119 114 189 155 M173 77 Q140 146 312 183',MINT,3.3,.75)
            c.c(335,123,8,MINT)
        for i in range(13):
            u=(t*.74+i*.233)%1
            px=165+22*i+u*(75+sin(i*28)*52)
            py=46+59*u-u*(1-u)*(240+102*sin(i*2.7))
            r=3.7+2.3*cos(i*3.7)
            c.c(px,py,r,CREAM if i%2 else MINT,op=.94*sin(u*pi))
        whirl(c,218,199,1.32,19,MINT,.75)


def rock(c,x,y,s=1,reverse=False,warm=False):
    """The same laminated hardwood contours appear on the reef and the signal post."""
    with c.g(tr(x,y,-s if reverse else s,0,s)):
        c.p('M-8 11 L56 -111 L88 -139 L122 -121 L194 -234 Q218 -261 246 -224 L302 -134 L349 -173 L387 -126 L429 -81 L492 -96 L515 -24 L573 48 L-20 66Z','@wood' if warm else '@lacquer',NIGHT,5)
        c.p('M12 0 L76 -129 L111 -115 L83 -53 L113 -69 L211 -244 L263 -156 L185 -89 L215 -152 L183 -138 L134 -66 L89 -13Z',BRASS if warm else '#226878')
        c.p('M214 -239 L245 -216 L282 -125 L242 -130Z M326 -132 L349 -166 L390 -116 L354 -129 L384 -77 L426 -83 L503 -80 L516 -28 L502 -22 L457 -64 L387 -49Z',SUN if warm else '#408783',op=.8)
        for i in range(4):
            c.l(f'M{18+i*9} {2+i*3} L{87+i*7} {-121+i*16} Q{86+i*5} {-50+i*8} {122+i*6} {-104+i*11} L{212+i*4} {-224+i*13} L{225+i*7} {-189+i*11} Q{183+i*7} {-82+i*12} {152+i*8} {-38+i*11} Q{120+i*5} {7+i*9} {65+i*4} {-7+i*5}',GOLD if i==0 else (BLUSH if warm else JADE),3.3-i*.45,.75-i*.1)
            c.l(f'M{251+i*17} {-130+i*12} Q{286+i*13} {-43+i*7} {316+i*8} {-97+i*10} Q{361+i*8} {-163+i*13} {382+i*9} {-103+i*13} Q{401+i*13} {-38+i*12} {459+i*13} {-71+i*12}',GOLD if i==0 else (BLUSH if warm else JADE),2.8-i*.35,.62-i*.1)
        c.l('M58 -111 L88 -139 L122 -121 L194 -234 Q216 -258 240 -232 M308 -135 L348 -171 L390 -122 M429 -81 L479 -93',CREAM if warm else GOLD,3,.81)
        c.l('M43 6 Q134 36 212 -23 Q269 -59 323 -8 Q391 53 488 -16',LAGOON,5.4,.88)
        c.e(317,-47,82,18,NONE,BRASS if warm else LAGOON,2,.5)
        c.e(308,-47,66,11,NONE,BRASS if warm else LAGOON,2,.5)


def rim(c,t,pan=0,intensity=1,crests=True):
    wave(c,t,922,52*intensity,1063,'#092f45','#4eb2a5',1.8+pan/226,1.52,4)
    if crests:
        breaker(c,t,-165-pan*.38,814,.99)
        breaker(c,t+1,1985-pan*.38,850,.91,True)
    wave(c,t,1054,45*intensity,780,NAVY,'#3d8c8b',3.3+pan/207,1.83,3)
