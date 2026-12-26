"""Scene direction and keyframes for Bay Lanterns.

Only the title and dialogue overlays use type. All performers, sky, tides,
objects, lens effects and the map below are generated from geometric paths.
"""
from dataclasses import replace
from math import sin, cos, pi, radians
from random import Random

from editorial import ROOT, Script
from vector import (
    Canvas, NAVY, NIGHT, JADE, MINT, CREAM, PEARL, GOLD, SUN, BRASS, LAGOON, NONE, polar,
    tr, xy, mix, step, ease
)
from motifs import petal, tide_lock, whirl
from cast import Pose, zhaowan, tinghui
from bay import bay, gulls, motes, rock, rim, breaker, wave, flare, flicker
from harbor import packet, signal, ring_echoes, spall
from chart import dial, lens, turn as overhead_turn, echo_chart


def rotate(x,y,cx,cy,a):
    co,si=cos(radians(a)),sin(radians(a))
    return cx+(x-cx)*co-(y-cy)*si,cy+(x-cx)*si+(y-cy)*co


def mouth(line,t):
    """Timed syllable gesture with holds at punctuation. This is not phoneme tracking."""
    if not line:
        return 0
    weights=[1.3 if ch in '……' else .83 if ch in '。！、，？' else 1 for ch in line['text']]
    p=(t-line['start'])/(line['end']-line['start'])*sum(weights)
    for k,(ch,w) in enumerate(zip(line['text'],weights)):
        if 0<=p<w:
            return 0 if ch in '…。！、，？' else (.48+.29*abs(sin(1.98*k+.38)))*sin(p*pi)**1.4
        p-=w
    return 0


def perform(s,who,t,**actions):
    is_z=who=='zhaowan'
    # Eyelids briefly close around a change in attention.
    times=([4.35,6.63,16.59,22.25,24.11,26.07,50.92,54.12] if is_z
           else [4.9,7.0,8.89,10.18,21.88,23.71,29.89,31.68,50.16,53.26])
    blink=max(1-step(abs(t-b),.013,.134) for b in times)
    row=s.dialogue(t)
    speaking=row and row['speaker']==who
    p=Pose(t=t,nod=1.7*sin(t*3.22),eyelid=blink,mouth=mouth(row,t) if speaking else 0,
           sway=1.26*sin(t*2.44+int(is_z)),swing=5*sin(t*2.13))
    return replace(p,**actions)


def player(c,who,p,cx,cy,s=1,anchor=(500,500)):
    """Draw a puppet and return a callable projecting its local joints to the shot."""
    ax,ay=anchor
    side=1 if who=='zhaowan' else -1
    hip=(490,797) if side==1 else (499,794)
    neck=(509,473) if side==1 else (504,479)
    with c.g(tr(cx,cy,s*side,0,s)+' '+tr(-ax,-ay)):
        (zhaowan if side==1 else tinghui)(c,p)
    def joint(x,y,name='body'):
        if name=='jewel':
            x,y=rotate(x,y,246,381,p.swing-8+6*sin(3.63*p.t))
        if name in {'jewel','ear'}:
            x,y=rotate(x,y,365,295,p.ear-3*sin(2.2*p.t))
        if name in {'head','ear','jewel'}:
            x,y=rotate(x,y,*neck,p.nod)
        if name=='wing':
            x,y=rotate(x,y,590,550,-72*p.reach+3*sin(p.t*3))
        if name=='paw':
            x,y=rotate(x,y,600,545,-69*p.reach+3*sin(2.42*p.t))
        x,y=rotate(x,y,*hip,p.sway)
        return cx+side*s*(x-ax),cy+s*(y-ay)
    return joint


def wind(c,t,amount=1):
    rng=Random(601)
    paths=[]
    for i in range(24):
        x=(rng.uniform(0,2500)-t*rng.uniform(430,819))%2500-340
        y=rng.uniform(-29,947)+11*sin(i+t)
        l=rng.uniform(85,250)
        paths.append(f'M{xy(x,y)}q{l*.46:.2f} -9 {l:.2f} -34')
    c.l(''.join(paths),CREAM,2,.26*amount)


def shafts(c,t,x,y,r,op=1,warm=True):
    """Small clusters of oblique light rays, confined to the back plane."""
    if op<=.005:
        return
    rng=Random(89)
    d=[]
    for i in range(28):
        angle=i*360/28+6*t
        rad=r*rng.uniform(.8,1.6)
        half=rng.uniform(.5,2.2)
        d.append('M'+xy(*polar(x,y,r*.35,angle))+'L'+xy(*polar(x,y,rad,angle-half))+' L'
                 +xy(*polar(x,y,rad*1.17,angle+half))+'Z')
    c.p(''.join(d),GOLD if warm else MINT,op=.13*op)


def shadow(c,d='h'):
    key='overlay'+d
    c.linear(key,[(0,'#06182c',.75),(.29,'#051e30',.44),(.46,NIGHT,.02),(1,NIGHT,0)],d)
    c.rect(0,0,1920,1080,'@'+key)


def lamp_rock(c,t,x,y,s,on,n):
    """Each reef terminates behind a waterline, never in a straight cut edge."""
    base=y+450*s
    w=s*350
    c.e(x+24*s,base+9*s,w*1.36,s*37,'@shade',op=.77)
    signal(c,t,x,y,s,on,n)
    d=(f'M{xy(x-w,-240)}H{(x+w*1.42):.2f} V{base-18*s:.2f} '
       f'Q{xy(x+w*.68,base+29*s)} {xy(x,base)} T{xy(x-w,base+4*s)}Z')
    with c.g(clip=c.clip(d)):
        rock(c,x-225*s,y+462*s,s)
    with c.g(tr(x,base,s)):
        c.l('M-268 -5 Q-181 -13 -83 -3 Q96 20 318 -9',JADE,4.1,.96)
        c.l('M-171 8 Q-35 36 274 2 M-233 18 H-103',GOLD if on>.5 else MINT,2.6,.72)
        c.e(-16,27,126,21,'@aura',op=.72*on)
        c.l('M-44 31 h120 M11 42 h99 M-79 58 h87',GOLD,3.5,.86*on)


def lamp_row(c,t,pan,on):
    lamp_rock(c,t,1582-.29*pan,553,.32,1,1)
    lamp_rock(c,t,1285-.5*pan,521,.55,1,2)
    lamp_rock(c,t,938-pan,426,.996,on,3)


def glow_trail(c,t,x0,y0,x1,y1,q,width=1):
    if q<=0:
        return
    def at(u):
        return (mix(x0,x1,u),mix(y0,y1,u)-96*sin(pi*u)+18*sin(6.3*u+t)*u)
    d='M'+'L'.join(xy(*at(q*i/36)) for i in range(37))
    c.l(d,SUN,17*width,.25)
    c.l(d,GOLD,4*width,.96)
    c.l(d,CREAM,1.5*width,.99)
    for i in range(5):
        u=max(0,q-.042*i)
        x,y=at(u)
        c.c(x,y,46*width,'@aura',op=.85-.13*i)
        c.star(x,y,(19-i*3)*width,PEARL)


def dusk(c,s,t,u):
    pan=-71+134*ease(u)
    off=s.story['beats'][0]['at']
    on=1-step(t,off-.09,off+.14)
    if off-.47<t<off-.07:
        on*=.39+.61*abs(cos(t*21))
    bay(c,t,pan,mx=1484,my=215,mr=131,light=.32*on,storm=.6*(1-on))
    gulls(c,t,820+134*u,188+22*sin(t*2),.7)
    lamp_row(c,t,pan,on)
    spall(c,t,938-pan,426,1.12,91,off,step(t,off-.17,off+.07))
    rim(c,t,pan*.7,1.03)
    wind(c,t,step(t,.92,1.97)*.71)
    motes(c,t,51,74,.97,True)
    shadow(c)
    c.e(424,221,603,351,'@shade',op=.41)


def alert(c,s,t,u):
    pan=-110+210*ease(u)
    bay(c,t,pan,mx=1522,my=242,mr=114,storm=.58)
    c.rect(0,0,1920,1080,NIGHT,op=.19)
    wave(c,t,897,53,880,NAVY,JADE,.12,1.7,3)
    p2=perform(s,'tinghui',t,nod=2-7*step(u,.24,.5),ear=11*step(u,.44,.73),
               look=.82,down=-.3,mood=-.7)
    player(c,'tinghui',p2,1843-72*u,706+7*sin(t*3),1.12)
    p=perform(s,'zhaowan',t,look=-.2+1.1*step(u,.04,.27),down=.51-.42*step(u,.18,.34),
              mood=-.91,front=.23+.28*step(u,.26,.61),reach=.23+.54*step(u,.24,.62),
              sway=-4+6*step(u,.06,.39),wind=1.57,
              nod=5.6-14*step(u,.05,.39)+5*step(u,.56,.7)-2*sin(9*t))
    player(c,'zhaowan',p,671-81*u,510+8*sin(t*3.2),1.39+.13*u,(510,381))
    wind(c,t,.34)
    motes(c,t,34,721,1.35)


def wick(c,s,t,u):
    bay(c,t,120*u,mx=1590,my=209,mr=151,storm=1)
    c.rect(0,0,1920,1080,NIGHT,op=.41)
    x,y=970-78*u,528-16*u
    signal(c,t,x,y,2.71+.27*u,0,3)
    c.c(x-23,y+67,76,'@aura',op=.47*(1-u))
    spall(c,t,x-18,y+91,2.66,123,7.25,.88)
    wind(c,t,1.24)


def listen(c,s,t,u):
    cues=[row['at'] for row in s.story['beats'][1:4]]
    bay(c,t,110-171*u,mx=672,my=301,mr=124,storm=.74)
    c.rect(0,0,1920,1080,NIGHT,op=.29)
    lamp_rock(c,t,231-79*u,573,.47,1,1)
    rim(c,t,75*u,1)
    attention=step(u,.06,.48)
    f=max(0,max(1-step(abs(t-at),0,.28) for at in cues))
    p=perform(s,'tinghui',t,nod=-6-6*attention+1.7*sin(t*6)+4*f,ear=12-25*attention+7*f,
              look=.86,down=.21+attention*.54,front=.12+.44*attention,
              reach=.13,flare=f,swing=6+9*sin(t*3.62),mood=-.42,
              sway=-2.5+4.8*attention)
    j=player(c,'tinghui',p,1254-143*u,513+9*sin(t*3.2),1.45+.29*u,(500,363))
    x,y=j(272,276,'ear')
    ring_echoes(c,t,x,y,cues,339,5.1,GOLD,.92)
    motes(c,t,45,872,1.13,True)


def knock(c,s,t,u):
    cues=[row['at'] for row in s.story['beats'][1:4]]
    bay(c,t,227*u,mx=415,my=257,mr=141,storm=1,town=False)
    c.rect(0,0,1920,1080,NIGHT,op=.3)
    breaker(c,t,1520,465,1.4)
    packet(c,t,982+139*u,671+42*cos(t*3.9),2.25+.27*u,-5.4+6.2*sin(t*3),cues)
    wave(c,t,929,55,914,'#0b465b',JADE,1.64,2.4,4)
    breaker(c,t,-199,823,1.3)
    wind(c,t,.77)
    motes(c,t,35)


def echo(c,s,t,u):
    echo_chart(c,t,u)


def focus(c,s,t,u):
    c.rect(0,0,1920,1080,'@lacquer')
    c.c(1110,517,930,'@aura',op=.63)
    q=step(u,.22,.9)
    p=perform(s,'zhaowan',t,look=-.8+1.68*step(u,.05,.36)-.33*q,
              down=.28-.23*step(u,.1,.5),nod=-3.5+4*step(u,.15,.55),mood=-.84,
              flare=step(u,.12,.43)*(1-.56*step(u,.52,.74)))
    j=player(c,'zhaowan',p,970-42*u,521,2.51+2.51*q,(553,321))
    x,y=j(553,321,'head')
    dial(c,t,x,y,(2.51+2.51*q)*103,GOLD,.46+.4*q)
    if q>.05:
        sx=x+51
        c.c(sx,y+19,133,'@aura',op=q*.6)
        with c.g(tr(sx,y+43,.31,-4),q*.91):
            c.p('M-155 0 Q0 34 155 -4 Q84 88 -136 52Z',GOLD)
            c.p('M-15 -26 L-21 -219 Q92 -139 108 -43Z',CREAM)
            c.p('M-37 -21 L-43 -182 Q-123 -120 -120 -39Z',MINT)
            c.star(146,-62,21,PEARL)
    motes(c,t,34)
    c.rect(0,0,1920,1080,CREAM,op=.63*step(u,.92,1))


def reef(c,s,t,u):
    pan=185*u
    bay(c,t,pan,mx=1441,my=185,mr=134,storm=1,town=False)
    c.rect(0,0,1920,1080,NIGHT,op=.35)
    breaker(c,t,210-138*u,504,1.31)
    rock(c,1475-158*u,744,1.31)
    rock(c,1970-144*u,788,1.24,True)
    wave(c,t,771,41,652,'#13546a',MINT,2.78,1.8,3)
    packet(c,t,639+363*u,659+28*sin(5.3*t),1.04+.24*u,7.4*sin(3.56*t)-4)
    wave(c,t,829,55,847,'#0b4654',JADE,.88,2.44,3)
    rock(c,1543-132*u,951,1.07)
    breaker(c,t,-111,723,1.52)
    breaker(c,t+.52,2107-368*u,818-87*u,1.06,True)
    wave(c,t,1035,64,953,NAVY,LAGOON,.29,2.1,3)
    wind(c,t,.84)
    lens(c,t,900+121*u,543,648-39*u)
    motes(c,t,53,721,.96)
    c.rect(0,0,1920,1080,CREAM,op=.68*(1-step(u,0,.085)))


def cliff(c,t,pan=0):
    c.p('M-15 967 Q437 840 778 934 Q1197 861 1611 907 L1950 919 V1180 H-15Z','@wood',NAVY,9)
    c.l('M-10 980 Q529 876 788 954 M803 938 Q1228 878 1618 926',GOLD,4.2,.5)
    for i in range(4):
        c.l(f'M-37 {995+i*15} C454 {890+i*16} 603 {1112+i*16} 971 {987+i*16} Q1321 {887+i*16} 1944 {1016+i*16}',BRASS,4,.77)


def ask(c,s,t,u):
    pan=-79+151*u
    bay(c,t,pan,mx=933,my=227,mr=154,storm=.38)
    c.rect(0,0,1920,1080,NIGHT,op=.14)
    cliff(c,t,pan)
    width=25*ease(u)
    q=step(u,.11,.63)
    near=step(u,.32,.84)
    p=perform(s,'zhaowan',t,nod=-6+11*near+1.5*sin(3.4*t),look=.69,down=-.17+.99*near,
              reach=.04+.57*near,front=.17+.46*near,sway=-1.1+1.55*sin(2.6*t),wind=1.36,mood=-.5)
    h=perform(s,'tinghui',t,look=.82,nod=-4.3+3.7*q+2.55*sin(t*5.7),
              down=.45*q,reach=.22+.48*q,front=.24+.58*q,mood=-.23,
              sway=1.6+3*q,swing=13*cos(t*3.6))
    z=player(c,'zhaowan',p,439+width,497+5*sin(3*t),1.011+.038*u)
    player(c,'tinghui',h,1468-width,487+5*sin(3*t+.4),1.036+.029*u)
    mx,my=z(782,705,'wing')
    if near>.52:
        size=step(near,.52,.99)
        c.c(mx+37,my-75,160,'@aura',op=.76*size)
        tide_lock(c,mx+45,my-76,.27*size,-17,False,t=t)
    motes(c,t,49,746,.97,True)


def offer(c,s,t,u):
    bay(c,t,91*u,mx=1406,my=230,mr=143,storm=.4)
    c.rect(0,0,1920,1080,NIGHT,op=.24)
    p=perform(s,'zhaowan',t,nod=5.4-7*u,look=.84,down=.62-.39*u,reach=.62+.23*u,
              front=.6+.2*u,mood=-.74)
    q=perform(s,'tinghui',t,nod=1,look=.78,down=.53,reach=.69+.18*u,front=.72,mood=.22)
    player(c,'zhaowan',p,275-144*u,484,1.4+.1*u,(500,446))
    player(c,'tinghui',q,1623+123*u,471,1.36+.12*u,(500,447))
    k=step(u,0,.97)
    x=797+175*k
    y=661-158*k-86*sin(pi*u)
    c.c(x,y,385,'@aura',op=.61)
    glow_trail(c,t,720,732,x,y,1,.73)
    dial(c,t,x,y,168+59*k,GOLD,.7,True)
    tide_lock(c,x,y,.42+.46*k,-16*(1-k),False,t=t)
    motes(c,t,47,145,.92,True)


def enamel_stage(c,t,x,y,s,energy=0):
    c.radial('muslin',[(0,'#368b84',1),(.35,'#195767',1),(.7,'#0b3145',1),(1,'#061428',1)],.53,.47,.69)
    c.rect(0,0,1920,1080,'@muslin')
    c.c(x,y,774,'@halo',op=.32)
    c.c(x,y,795,'@aura',op=.75*energy)
    shafts(c,t,x,y,790,.54+energy*.44,energy>.19)
    for side in (-1,1):
        with c.g(tr(960,0,side,0,1)):
            c.p('M406 1212 C732 920 752 441 1054 364 L1078 1209Z','@lacquer',GOLD,2,.73)
            for i in range(8):
                k=15*sin(t*1.87+1.3*i)
                d=(f'M{502-18*i+k:.1f} 1174 C{782-26*i:.1f} {815-k:.1f} {725-18*i:.1f} '
                   f'{412-27*i:.1f} 1056 {381-23*i:.1f}')
                c.l(d,JADE if i%4 else GOLD,1.5 if i%2 else 2.1,.65-i*.043,
                    '9 7 83 12 18 8' if i%3==1 else None)
            whirl(c,763,751,2.54,-38,GOLD,.42)
            whirl(c,879,817,2.2,-42,JADE,.53)
            whirl(c,694,1003,2.6,-42,JADE,.5)
            for i in range(7):
                c.a(913,38,178+i*19,47,219,MINT if i%2 else GOLD,1.8,.41)
            c.c(873,91,79,NONE,GOLD,1.4,.36,'2 8')
    dial(c,t,x,y,s*258,GOLD,.82)
    dial(c,-t*.75,x,y,s*333,MINT,.26,True)
    c.c(x,y,s*266,'@shade',op=.69)


def gap(c,s,t,u):
    q=step(u,.04,.94)
    x,y=959+13*sin(u*4),505-10*q
    scale=1.46+.44*q
    enamel_stage(c,t,x,y,scale,.17)
    tide_lock(c,x,y,scale,-11+11*step(u,0,.69),False,t=t)
    if u>.51:
        x0,y0=polar(x,y,166*scale,-90-11+11*step(u,0,.69))
        f=step(u,.51,.79)
        c.c(x0,y0,99,'@aura',op=.44*f)
        c.star(x0,y0,8+11*f,GOLD,f)
        for i in range(3):
            v=(u-.51)*2.1-i*.29
            if 0<v<1:
                c.c(x0,y0,42+v*79,NONE,CREAM,2.1,(1-v)*.91)
    motes(c,t,57,547,.86,True)


def secret(c,s,t,u):
    q=step(u,.12,.98)
    bay(c,t,148*u,mx=341,my=248,mr=163,storm=.17)
    c.rect(0,0,1920,1080,NIGHT,op=.28)
    lamp_rock(c,t,251-65*u,624,.56,1,1)
    p=perform(s,'tinghui',t,ear=-3+14*q,
              swing=-8+13*sin(4.32*t),nod=-4+9*q+1.2*sin(4*t),
              look=.57-1.42*q,down=.26+.57*q,mood=.08+.69*q,front=.16+.61*q,
              reach=.44-.23*q,sway=1.61*cos(t*3.5))
    j=player(c,'tinghui',p,1117-272*q,467-57*q,1.56+.64*q,(504,361))
    px,py=j(246,478,'jewel')
    c.c(px,py,203,'@aura',op=.53*q)
    c.star(px+38,py-33,34,PEARL,q*flicker(t))
    motes(c,t,48,223,.85,True)


def lift(c,s,t,u):
    q=step(u,.14,.98)
    bay(c,t,-84+235*u,mx=1602,my=269,mr=149,storm=.29)
    c.rect(0,0,1920,1080,NIGHT,op=.39)
    angular=-11+13*sin(4.32*t)
    p=perform(s,'tinghui',t,nod=5+2.2*sin(3*t),ear=11+4*sin(2*t),
              swing=angular,look=-.93,down=.77,mood=.74,front=.71,jewel=False)
    sc=3.36+.29*q
    j=player(c,'tinghui',p,1006-666*q,558-189*q,sc,(264,474))
    x,y=j(246,478,'jewel')
    a=-(angular-8+6*sin(3.63*t)+p.nod+p.sway+p.ear-3*sin(2.2*t))
    px=mix(x,1044,q)+245*sin(pi*q)
    py=mix(y,400,q)+73*sin(2*pi*q)
    ang=(1-q)*a + 22*sin(pi*q) - 12*q
    amt=.28+.72*q
    if q>.01:
        glow_trail(c,t,x,y,px,py,1,1.33)
        spall(c,t,px-31,py+11,1.46,129,32.4,.75*q)
    dial(c,t,px,py,217+48*q,GOLD,amt*.77,True)
    c.c(px,py,418,'@aura',op=.85*amt)
    petal(c,px,py,.98*sc+.43*q,ang,lit=.19+.4*q)
    c.star(px-62,py-99,39,PEARL,amt*flicker(t))
    motes(c,t,52,853,.81,True)


def join(c,s,t,u):
    dock=s.story['beats'][4]['at']
    clicked=t>=dock
    approach=step(t,34.31,dock)
    reveal=step(t,dock,37.78)
    x=960+63*(1-approach)
    y=707-143*approach-29*reveal
    size=1.16+.43*approach+.32*reveal
    angle=-21*(1-approach)+sin(reveal*pi)*1.7
    energy=.12*approach+.84*step(t,dock-.13,dock+.54)
    enamel_stage(c,t,x,y,size,energy)
    dst=polar(x,y,size*166,-90+angle)
    if not clicked:
        # A designed change of scale follows the lift as the camera pulls back.
        px=mix(1213,dst[0],approach)-318*sin(pi*approach)
        py=mix(187,dst[1],approach)-109*sin(pi*approach)
        ps=mix(2.51,size*.98,approach)
        glow_trail(c,t,px+38,py-18,*dst,1,.94)
    tide_lock(c,x,y,size,angle,clicked,lit=.57*energy,t=t)
    if not clicked:
        c.c(px,py,241,'@aura',op=.71)
        petal(c,px,py,ps,-12*(1-approach)+angle*approach+24*sin(pi*approach),lit=.48)
        c.star(px-21,py-37,29,PEARL,.76)
    else:
        f=(t-dock)
        x0,y0=dst
        flare(c,x0,y0,213,1-step(f,.13,.57))
        for i in range(4):
            v=(f-i*.12)*1.09
            if 0<v<1:
                c.c(x,y,104+v*759,NONE,CREAM,5*(1-v)+1,1-v)
        for i in range(6):
            a=i*60-90+angle
            px,py=polar(x,y,166*size,a)
            c.c(px,py,92,'@aura',op=energy*.38)
            c.star(px,py,16+8*sin(t*6+i),PEARL,energy)
        c.c(x,y,1150,'@aura',op=.72*step(f,.83,1.18))
    motes(c,t,110,385,1.2,True)
    c.rect(0,0,1920,1080,PEARL,op=.96*step(t,37.73,38))


def light(c,s,t,u):
    ignite=s.story['beats'][5]['at']
    on=step(t,ignite-.086,ignite+.21)
    pull=step(t,ignite+.28,41.54)
    pan=-74+144*pull
    bay(c,t,pan,mx=1459,my=234,mr=156,light=on,storm=1-on)
    c.rect(0,0,1920,1080,NIGHT,op=.38*(1-on))
    x,y=989-315*pull,524-118*pull
    scale=2.66-1.65*pull
    lamp_rock(c,t,1719+552*(1-pull),581,.32,1,1)
    lamp_rock(c,t,1293+962*(1-pull),519,.56,1,2)
    shafts(c,t,x,y,975,.65*on)
    lamp_rock(c,t,x,y,scale,on,3)
    if t<ignite:
        glide=step(t,38,ignite)
        x0,y0=mix(1854,x,glide),mix(57,y,glide)
        c.c(x0,y0,252,'@aura',op=.93)
        c.star(x0,y0,72,PEARL)
    else:
        flare(c,x,y,418,(1-step(t,ignite+.23,ignite+1.05))*.9)
        for i in range(4):
            k=(t-ignite-i*.153)*.77
            if 0<k<1:
                c.c(x,y,107+742*k,NONE,GOLD,4,(1-k)*.86)
        spall(c,t,x,y,scale,555,ignite,.61)
        for i in range(3):
            q=step(t,39.12+i*.2,40.82+i*.26)
            glow_trail(c,t,x,y,1764+i*103,675+i*56,q,1.2-i*.23)
        c.e(1240,814,813,118,'@aura',op=.87*pull)
    rim(c,t,pan,.9)
    motes(c,t,91,554,1.3,True)
    c.rect(0,0,1920,1080,PEARL,op=.96*(1-step(t,38,38.32)))


def turn(c,s,t,u):
    overhead_turn(c,t,u)


def safe(c,s,t,u):
    cues=[row['at'] for row in s.story['beats'][6:9]]
    pan=163*ease(u)
    bay(c,t,pan,mx=1354,my=238,mr=163,light=.89)
    gulls(c,t,522+280*u,190+21*sin(pi*u),.69)
    lamp_rock(c,t,1647-pan*.42,525,.41,1,1)
    lamp_rock(c,t,796-pan*.73,515,.68,1,2)
    lamp_rock(c,t,307-pan,372,1.14,1,3)
    wave(c,t,832,22,821,'#0d4855',MINT,1.17,1.88,3)
    packet(c,t,632+777*u,703+18*sin(t*3.4),1.09+.1*sin(pi*u),3.7*sin(t*3.52)-1.5,cues)
    rim(c,t,pan,.66)
    motes(c,t,64,664,.88,True)


def relief(c,s,t,u):
    pan=57-124*u
    bay(c,t,pan,mx=952,my=219,mr=142,light=.97)
    c.rect(0,0,1920,1080,NIGHT,op=.12)
    cliff(c,t,pan)
    retreat=step(u,.02,.95)
    q=step(t,51.06,52.89)
    burst=step(t,52.3,54.95)
    p=perform(s,'zhaowan',t,nod=-5+2*sin(4*t)+3.8*q,look=.8,down=.47*q,
              reach=.19+.41*q,front=.21+.18*q,mood=.7,wind=.82,
              flare=.61*burst,eyelid=max(1-step(abs(t-50.83),.04,.14),1-step(abs(t-54.61),.04,.16)))
    h=perform(s,'tinghui',t,nod=-4.5+3.8*q+1.9*sin(t*4.38),look=.82,down=.34*q,
              reach=.23+.41*q,front=.29+.15*q,mood=.91,jewel=False,
              swing=8*cos(t*3.6),flare=.68*burst)
    player(c,'zhaowan',p,415+53*retreat,477+8*sin(t*3.66),1.38-.34*retreat,(500,428))
    player(c,'tinghui',h,1504-55*retreat,483+7*sin(t*3.42),1.37-.33*retreat,(500,432))
    if q>.002:
        x,y=959+18*sin(t*2.22),706-242*q+12*sin(t*2.61)
        shafts(c,t,x,y,547,.76*q)
        c.c(x,y,381,'@aura',op=.81*q)
        dial(c,t,x,y,183*q,GOLD,.77*q,True)
        tide_lock(c,x,y,.63*q,-14*(1-q),True,.28+.46*burst,t)
        for i in range(6):
            x0,y0=polar(x,y,171+254*burst,60*i+22*t)
            c.star(x0,y0,14*burst,PEARL,q)
    wave(c,t,1034,33,987,NAVY,JADE,.28,1.82,3)
    motes(c,t,75,916,1.14,True)


def credit(c,s,t,u):
    pan=63*ease(u)
    bay(c,t,pan,mx=1608,my=293,mr=142,light=.92)
    lamp_rock(c,t,191-pan,427,.89,1,3)
    packet(c,t,1281+278*u,796+15*sin(t*3.14),.75,.9+2*sin(2.2*t))
    rim(c,t,pan,.81)
    c.rect(0,0,1920,1080,NIGHT,op=.48)
    c.e(866,489,1115,722,'@shade',op=.97)
    c.e(924,573,807,342,'@shade',op=.85)
    motes(c,t,38,753,.73,True)


def poster(c,s,t,u):
    bay(c,t,0,mx=963,my=562,mr=261,light=.71)
    c.rect(0,0,1920,1080,NIGHT,op=.19)
    c.e(960,158,889,494,'@shade',op=.96)
    dial(c,t,960,670,384,GOLD,.63)
    shafts(c,t,960,582,858,.5)
    p=Pose(t=1.94,nod=-4,look=.68,down=.58,reach=.57,front=.53,sway=.6,wind=.83,flare=.33,mood=.47)
    h=Pose(t=1.31,nod=3,look=.79,down=.47,ear=6,reach=.64,front=.56,sway=1,swing=6,mood=.82,jewel=False)
    player(c,'zhaowan',p,401,695,1.14)
    player(c,'tinghui',h,1527,703,1.109)
    c.c(960,698,355,'@aura',op=.85)
    dial(c,t,960,698,252,GOLD,.97,True)
    tide_lock(c,960,698,1.02,0,True,.28,t)
    c.star(1064,505,36,PEARL)
    c.star(797,833,23,PEARL)
    wave(c,t,998,51,858,'#10394c',JADE,1.73,1.12,3)
    breaker(c,t+1.1,-81,838,1.07)
    breaker(c,t,2031,829,1.09,True)
    wave(c,t,1083,59,911,NAVY,GOLD,.91,1.35,2)
    motes(c,t,44,436,.88,True)


SCENES={fn.__name__:fn for fn in (
    dusk,alert,wick,listen,knock,echo,focus,reef,ask,offer,gap,secret,lift,
    join,light,turn,safe,relief,credit
)}


class Film:
    def __init__(self,script=None,inlay='auto'):
        self.script=script or Script.load()
        self.inlay=ROOT/'assets/inlay.png' if inlay=='auto' else inlay
        if inlay=='auto' and not self.inlay.is_file():
            self.inlay=None
        for row in self.script.story['shots']:
            if row['scene'] not in SCENES:
                raise ValueError('无对应的镜头实现。'+row['scene'])

    def frame(self,t,w=1920,subtitle=True,texture=True,as_poster=False):
        from press import finish
        if w%16:
            raise ValueError('画面宽度须为 16 的整数倍')
        c=Canvas()
        c.inlay=self.inlay
        if as_poster:
            name,u='poster',.5
            poster(c,self.script,t,u)
        else:
            name,u=self.script.shot(t)
            SCENES[name](c,self.script,t,u)
        return finish(c.raster(w,w*9//16),self.script,name,t,u,subtitle,texture)
