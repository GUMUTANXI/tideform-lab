"""Print plates and transparent, independent exports from the live scene graph."""
from PIL import Image, ImageChops, ImageDraw
from cast import Pose, zhaowan, tinghui
from motifs import petal, tide_lock
from harbor import packet, signal
from chart import dial
from bay import motes
from press import centered, spaced, diamond, face, paper
from vector import Canvas, NAVY, INK, NIGHT, JADE, CREAM, GOLD, BRASS, NONE, tr

# The published static SVGs contain no external URLs or external font references.
STILLS = {
    'zhaowan': [
        ('眺望',Pose()),
        ('示警',Pose(t=.53,nod=-8,reach=.69,front=.38,mood=-.82,mouth=.58,flare=.65,wind=1.11)),
        ('递环',Pose(t=1.72,nod=5,reach=.57,front=.71,down=.8,mood=.15))],
    'tinghui': [
        ('静候',Pose()),
        ('凝听',Pose(t=1.24,nod=-10,ear=-11,swing=12,front=.36,eyelid=1,flare=.45)),
        ('报平安',Pose(t=2.16,nod=-1,ear=8,swing=8,front=.72,reach=.58,mood=.9,mouth=.49,jewel=False))],
}
ALIASES = {
    'zhaowan': ('Glimmer','远视 · 海鸟','白羽指向海面，金圈标定视线。','风里先看桅杆，再找灯。'),
    'tinghui': ('Echo','远听 · 海獭','螺耳跟随回声，耳坠补全镜环。','让海水静一静，再听一遍。'),
}
PALETTES = {
    'zhaowan': ['#071D2E','#155D69','#D43C27','#F77641','#FFCD75','#FFF1CE'],
    'tinghui': ['#071D2E','#155D69','#219893','#5DD5B8','#FFCD75','#FFF1CE']
}


def actor(c,name,pose,x,y,scale=1):
    flip=1 if name=='zhaowan' else -1
    with c.g(tr(x,y,flip*scale,0,scale)+' '+tr(-500,-500)):
        (zhaowan if flip==1 else tinghui)(c,pose)


def preserve_svg(c,dest,title):
    dest.write_text(c.svg(title=title)+'\n',encoding='utf-8')


def save_jpeg(img,path,quality=92):
    img.save(path,quality=quality,subsampling=0,optimize=True)


def cutouts(film,folder):
    cast=film.script.story['cast']
    for name,poses in STILLS.items():
        for i,(label,p) in enumerate(poses):
            c=Canvas(1000,1000)
            actor(c,name,p,500,500)
            suffix=('', '-signal', '-reach')[i]
            preserve_svg(c,folder/f'{name}{suffix}.svg',cast[name]['name']+' · '+label)
    for closed in (True,False):
        c=Canvas(1000,1000)
        c.inlay=film.inlay
        tide_lock(c,500,503,2.12,closed=closed)
        preserve_svg(c,folder/('tide-lock.svg' if closed else 'open-ring.svg'),'合瓣镜环' if closed else '缺瓣镜环')
    c=Canvas(1000,1000)
    petal(c,500,503,7.91)
    preserve_svg(c,folder/'ear-petal.svg','听洄的花瓣耳坠')
    c=Canvas(1000,1000)
    signal(c,.5,500,491,1.25,1,3)
    preserve_svg(c,folder/'lantern.svg','第三盏湾灯')
    c=Canvas(1000,1000)
    packet(c,1.8,520,701,1.57,-4,spray=False)
    preserve_svg(c,folder/'packet.svg','送灯船')


def reference(film,name,folder):
    info=film.script.story['cast'][name]
    alias,role,shape,line=ALIASES[name]
    c=Canvas(1920,1200)
    c.inlay=film.inlay
    c.linear('page',['#fff9e7','#f3e6c7'])
    c.rect(0,0,1920,1200,'@page')
    c.linear('deep',['#0b2338','#17485b','#071c2d'])
    c.p('M0 0 H838 C778 386 895 856 809 1200 H0Z','@deep')
    c.l('M817 0 C756 388 876 865 786 1200',GOLD,2.4,.9)
    c.c(405,606,398,'@halo',op=.76)
    dial(c,1.71,407,592,327,GOLD,.84)
    motes(c,.8,37,271,.34)
    actor(c,name,STILLS[name][0][1],418,580,.829)
    c.p('M0 1055 Q129 988 250 1044 T816 1047 L808 1200 H0Z','@lacquer')
    for i in range(3):
        c.l(f'M-9 {1064+i*13} Q169 {981+i*13} 268 {1042+i*13} T811 {1054+i*13}',GOLD if not i else JADE,2.2,.8)
    c.l('M941 401 H1824 M941 889 H1824',BRASS,1.8,.58)
    for i,(pose_name,p) in enumerate(STILLS[name]):
        x=1064+i*313
        c.c(x,649,128,'#eddfbe')
        c.c(x,649,135,NONE,BRASS,1.4,.6)
        actor(c,name,p,x+8,647,.285)
    c.c(1701,213,126,'@lacquer',BRASS,2.4)
    c.c(1701,213,116,NONE,GOLD,1.5,.94,'1 7')
    if name=='zhaowan':
        tide_lock(c,1701,213,.46,closed=False)
    else:
        petal(c,1701,214,1.62)
    im=ImageChops.add(c.raster(),paper(1920,1200),offset=-128)
    d=ImageDraw.Draw(im)
    spaced(d,403,95,'BAY LANTERNS',face(27,True),9,GOLD)
    for x in (187,619):
        diamond(d,x,95,7)
    centered(d,405,1138,'湾灯记   /   双守护者设定',face(29,True),CREAM)
    centered(d,1051,167,info['name'],face(103,True),NAVY)
    centered(d,1359,140,info['pinyin']+'   /   '+alias,face(30,True),BRASS)
    centered(d,1354,207,role,face(37),INK)
    d.text((948,260),shape,font=face(35,True),fill=NAVY)
    d.text((948,318),'「'+line+'」',font=face(26,True,True),fill=BRASS)
    centered(d,1701,367,info['prop'],face(24),BRASS)
    d.text((942,427),'动作与表情',font=face(34,True),fill=NAVY)
    for i,(label,p) in enumerate(STILLS[name]):
        centered(d,1065+i*313,830,label,face(27),INK)
    d.text((942,918),'基准色',font=face(34,True),fill=NAVY)
    for i,color in enumerate(PALETTES[name]):
        x=942+i*149
        d.rounded_rectangle((x,994,x+135,1061),radius=6,fill=color,outline='#b79c71',width=1)
        centered(d,x+66,1092,color,face(22),INK)
    centered(d,1380,1160,'AI 辅助设计 · 原创虚构 · 仅供样片审阅与演示',face(23,False,True),BRASS)
    save_jpeg(im,folder/(name+'-guide.jpg'))


def contact(film,folder):
    script=film.script
    d=script.story
    width,height=576,324
    gap=24
    pad=46
    pages=[('封面',None)]
    focus={'dusk':.32,'alert':.42,'listen':.77,'knock':.37,'focus':.76,'ask':.74,
           'secret':.64,'join':.83,'light':.72,'turn':.53,'safe':.57,'relief':.79}
    for n,(shot,end) in enumerate(zip(d['shots'],script.starts[1:]+[d['seconds']]),1):
        t=shot['at']+(end-shot['at'])*focus.get(shot['scene'],.52)
        pages.append((f"{n:02d}    {shot['at']:05.2f} s    {shot['lens']}",t))
    rows=(len(pages)+3)//4
    out=Image.new('RGB',(pad*2+4*width+3*gap,162+rows*(height+84)),NIGHT)
    draw=ImageDraw.Draw(out)
    draw.text((pad,28),d['series']+'  /  '+d['title']+'   ·   分镜',font=face(59,True),fill=CREAM)
    centered(draw,2063,80,f"{len(pages)-1} 镜     {d['seconds']} 秒     {d['fps']} fps     AI 辅助 · 原创虚构",face(27),GOLD)
    for i,(label,t) in enumerate(pages):
        x=pad+i%4*(width+gap)
        y=148+i//4*(height+84)
        im=film.frame(52.4 if t is None else t,width,as_poster=t is None)
        out.paste(im,(x,y))
        draw.text((x,y+height+9),label,fill=GOLD if i==0 else CREAM,font=face(25))
    save_jpeg(out,folder/'board.jpg',93)


def export(film,folder):
    folder.mkdir(parents=True,exist_ok=True)
    cutouts(film,folder)
    for name in STILLS:
        reference(film,name,folder)
    save_jpeg(film.frame(52.4,as_poster=True),folder/'poster.jpg',95)
    contact(film,folder)
    print('OK  11 SVG  2 guides  1 poster  1 board')
