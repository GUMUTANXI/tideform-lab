"""Typography, print texture and final color treatment. No network fonts."""
import os
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont
from vector import CREAM, PEARL, GOLD, EMBER, NAVY, NIGHT, clamp, step

STAGE = (1920,1080)


@lru_cache(maxsize=128)
def face(px, serif=False, regular=False):
    family = 'Serif' if serif else 'Sans'
    name = f'Noto{family}CJK-{"Regular" if regular else "Bold"}.ttc'
    folders = [
        Path(os.environ.get('TIDE_FONT_DIR','/usr/share/fonts/opentype/noto')),
        Path('/usr/local/share/fonts'),Path.home()/'.local/share/fonts']
    for folder in folders:
        if (folder/name).is_file():
            return ImageFont.truetype(str(folder/name),px,index=2)
    raise FileNotFoundError('Install the CJK font collections and point TIDE_FONT_DIR to '+name)


def centered(draw,x,y,text,font,fill=CREAM,stroke=0,outline=NAVY):
    l,t,r,b=draw.textbbox((0,0),text,font=font)
    draw.text((round(x-(r+l)/2),round(y-(b+t)/2)),text,font=font,fill=fill,
              stroke_width=stroke,stroke_fill=outline)


def spaced(draw,x,y,text,font,spacing,fill=CREAM):
    width=sum(font.getlength(char) for char in text)+spacing*(len(text)-1)
    px=x-width/2
    l,t,r,b=draw.textbbox((0,0),text,font=font)
    for char in text:
        draw.text((round(px),round(y-(b+t)/2)),char,font=font,fill=fill)
        px+=font.getlength(char)+spacing


def diamond(draw,x,y,r,fill=GOLD):
    draw.polygon([(x,y-r),(x+r*.52,y-r*.35),(x+r,y),(x+r*.52,y+r*.35),
                  (x,y+r),(x-r*.52,y+r*.35),(x-r,y),(x-r*.52,y-r*.35)],fill=fill)


@lru_cache(maxsize=8)
def logo(series,title,english,episode):
    canvas=Image.new('RGBA',(960,475))
    d=ImageDraw.Draw(canvas)
    spaced(d,480,44,english.upper(),face(27,True),11,GOLD)
    for sign in (-1,1):
        d.line((480+sign*213,44,480+sign*308,44),fill=GOLD,width=2)
        diamond(d,480+sign*316,44,6)
    # Selective baseline offsets set a character rhythm without font deformation.
    font=face(197,True)
    n=len(series)
    for i,ch in enumerate(series):
        x=464+206*(i-(n-1)/2)
        y=206+[9,-12,3][i%3]
        centered(d,x+3,y+7,ch,font,'#6d3c27',2,NIGHT)
        centered(d,x,y,ch,font,CREAM,1,GOLD)
    x=464+206*n/2+38
    y=256
    d.rounded_rectangle((x-25,y-28,x+25,y+28),radius=8,fill='#ca4228',outline=GOLD,width=2)
    centered(d,x,y,'壹' if episode==1 else str(episode),face(38,True),PEARL)
    spaced(d,480,377,title,face(56,True),18,GOLD)
    for sign in (-1,1):
        d.line((480+sign*211,377,480+sign*288,377),fill=GOLD,width=2)
        diamond(d,480+sign*296,377,8)
    return canvas


@lru_cache(maxsize=4)
def signature(name,role):
    plate=Image.new('RGBA',(194,372))
    d=ImageDraw.Draw(plate)
    d.line((108,9,108,47),fill=GOLD,width=2)
    diamond(d,108,51,7)
    for i,ch in enumerate(name):
        centered(d,108,119+105*i,ch,face(92,True),CREAM,2,NAVY)
    d.rounded_rectangle((88,291,128,361),radius=8,fill=EMBER,outline=GOLD,width=2)
    for i,ch in enumerate(role):
        centered(d,108,311+i*28,ch,face(25,True),PEARL)
    return plate


@lru_cache(maxsize=48)
def caption_strip(line):
    strip=Image.new('RGBA',(1920,248))
    d=ImageDraw.Draw(strip)
    for row in range(248):
        d.line((0,row,1919,row),fill=(2,17,31,int(171*step(row,0,210))))
    centered(d,961,136,line,face(50),NIGHT,4,NIGHT)
    centered(d,960,132,line,face(50),PEARL,3,'#091f30')
    return strip


@lru_cache(maxsize=8)
def disclosure(text):
    badge=Image.new('RGBA',(410,58))
    d=ImageDraw.Draw(badge)
    centered(d,206,30,text,face(24),CREAM,2,NAVY)
    return badge


@lru_cache(maxsize=4)
def notices(credits):
    layer=Image.new('RGBA',(1410,269))
    d=ImageDraw.Draw(layer)
    for i,line in enumerate(credits):
        font=face(43 if i==0 else 39,False,i>0)
        centered(d,705,52+i*74,line,font,GOLD if i==0 else PEARL,2,NAVY)
    return layer


def overlay(img,layer,x,y,scale=1,op=1):
    if op<=.002:
        return
    ratio=img.width/1920.
    scale*=ratio
    if abs(scale-1)>.0001:
        w,h=max(1,round(layer.width*scale)),max(1,round(layer.height*scale))
        layer=layer.resize((w,h),Image.Resampling.LANCZOS)
    corner=(round(x*ratio-layer.width/2),round(y*ratio-layer.height/2))
    mask=layer.getchannel('A')
    if op<.999:
        mask=mask.point(lambda q:round(q*clamp(op)))
    img.paste(layer,corner,mask)


def typeset(img,script,scene,t,u,subtitle=True):
    d=script.story
    if scene in {'poster','dusk','credit'}:
        plate=logo(d['series'],d['title'],d['series_en'],d['episode'])
        if scene=='poster':
            overlay(img,plate,960,226,.85)
        elif scene=='dusk':
            f=step(t,0,.53)*(1-step(t,3.35,3.94))
            overlay(img,plate,449-23*u,288-19*step(t,0,.83),.92+.025*u,f)
        else:
            overlay(img,plate,924,289,.78)
            overlay(img,notices(tuple(d['credits'])),924,623)
    elif scene in {'alert','listen'}:
        is_z=scene=='alert'
        who=d['cast']['zhaowan' if is_z else 'tinghui']
        f=step(u,.03,.21)*(1-step(u,.73,.9))
        overlay(img,signature(who['name'],who['ability']),1286 if is_z else 351,
                277+26*(1-step(u,0,.26)),.94,f)
    if scene!='credit':
        overlay(img,disclosure('AI 辅助制作 · 原创虚构'),1735,49,.89,.87)
    line=script.dialogue(t)
    if line and subtitle and scene!='poster':
        overlay(img,caption_strip(line['text']),960,956)


@lru_cache(maxsize=4)
def paper(w,h):
    """Fixed-seed fibre/noise field so flat gradients do not crawl between frames."""
    import numpy as np
    rng=np.random.default_rng(75129)
    rough=rng.normal(0,3.3,(h,w)).astype('f')
    for divx,divy,amt in ((3,3,1.8),(23,17,1.45),(52,3,.8),(76,82,1.6)):
        q=rng.normal(127,amt,(max(2,h//divy),max(2,w//divx))).clip(0,255).astype('uint8')
        rough+=np.asarray(Image.fromarray(q).resize((w,h),Image.Resampling.BICUBIC),dtype='f')-127
    x=np.linspace(-1,1,w,dtype='f')
    y=np.linspace(-1,1,h,dtype='f')
    r=(x[None,:]**2+y[:,None]**2)*.5
    rough+=128+1.5-16.2*r*r
    return Image.fromarray(rough.clip(0,255).astype('uint8')).convert('RGB')


def finish(img,script,scene,t,u,subtitle=True,texture=True):
    if texture:
        img=ImageChops.add(img,paper(*img.size),offset=-128)
    typeset(img,script,scene,t,u,subtitle)
    return img
