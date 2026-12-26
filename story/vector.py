"""Small, deterministic SVG drawing API for the paper theatre.

All geometry is expressed in local stage coordinates. SVG export requires only
the Python standard library. The optional rasterizer uses the host's librsvg
and Cairo via their public C APIs. Nothing is fetched from a network.
"""
from contextlib import contextmanager
from functools import lru_cache
from html import escape
from math import cos, sin, radians
import ctypes as ct
from ctypes.util import find_library


NAVY = '#092335'
INK = '#0a303d'
NIGHT = '#071d2e'
EDGE = '#226072'
LAGOON = '#228c8b'
JADE = '#52c3ac'
MINT = '#a2e1ba'
CREAM = '#fff1ce'
PEARL = '#fff8e2'
GOLD = '#ffcd75'
SUN = '#ffac48'
BRASS = '#a36034'
COPPER = '#77372a'
EMBER = '#da5132'
CINNABAR = '#f5733c'
BLUSH = '#ffb06b'
NONE = 'none'


def clamp(x):
    return max(0, min(1, x))


def ease(x):
    x = clamp(x)
    return x*x*(3.0-2.0*x)


def step(t, start, end):
    return ease((t-start)/(end-start))


def mix(x, y, t):
    return x + (y-x)*t


def xy(x, y):
    return f'{x:.2f} {y:.2f}'


def tr(x=0, y=0, s=1, a=0, sy=None):
    """Local point -> scale -> rotate (degrees) -> translate."""
    val = f'translate({xy(x,y)})' if x or y else ''
    if a:
        val += f' rotate({a:.3f})'
    if s != 1 or sy is not None:
        val += f' scale({s:.5f},{(sy if sy is not None else s):.5f})'
    return val


def around(x, y, a=0, s=1, sy=None):
    return tr(x, y, s, a, sy) + tr(-x, -y)


def polar(x, y, r, a):
    a = radians(a)
    return x+r*cos(a), y+r*sin(a)


def arc(x, y, r, a, b):
    return (f'M{xy(*polar(x,y,r,a))}A{r:.2f} {r:.2f} 0 '
            f'{int(abs(b-a)>180)} {int(b>a)} {xy(*polar(x,y,r,b))}')


def hex_rgb(c):
    return tuple(int(c[i:i+2], 16) for i in (1, 3, 5))


def tint(c1, c2, t):
    return '#%02x%02x%02x' % tuple(round(mix(x,y,clamp(t))) for x,y in zip(hex_rgb(c1),hex_rgb(c2)))


def stops(colors):
    ps = []
    for i, color in enumerate(colors):
        if isinstance(color, tuple):
            t, color, opacity = color
        else:
            t, opacity = i/(len(colors)-1), 1
        ps.append(f'<stop offset="{t:.5f}" stop-color="{color}" stop-opacity="{opacity:.4f}"/>')
    return ''.join(ps)


class Canvas:
    def __init__(self, w=1920, h=1080):
        self.w, self.h = w, h
        self.defs = {}
        self.items = []
        self.unique = 0
        self.linear('gold', [PEARL, '#ffdc8c', '#dd9947', '#ffe392', '#a8582c'], 'diag')
        self.linear('glint', [PEARL, GOLD, BRASS], 'diag')
        self.linear('copper', ['#ffd593', '#ef9750', '#974027'], 'diag')
        self.linear('ivory', ['#fffde7', '#fff2cc', '#efd6a5', '#c08759'])
        self.linear('porcelain', ['#fffde7', '#fff1c8', '#c7daba', '#65938e'], 'diag')
        self.linear('coral', ['#ffa55b', '#f77641', '#d43c27', '#94292b'], 'diag')
        self.linear('ember', ['#e8582b', '#ad3030', '#5c1b28'])
        self.linear('sea', ['#5dd5b8', '#219893', '#155d69', '#062a44'], 'diag')
        self.linear('spray', ['#fcf5cb', '#90ddbc', '#318e8d'], 'diag')
        self.linear('lacquer', ['#297f84', '#174a5d', '#103348', '#061b30'], 'diag')
        self.linear('glass', ['#8ce4cc', '#239698', '#14536b', '#06283f'], 'diag')
        self.linear('wood', ['#ac5935', '#6b342b', '#462132'])
        self.radial('aura', [(0,'#fff7c7',1), (.18,'#ffd16e',.78), (.55,'#ff8726',.28), (1,'#ff8d32',0)])
        self.radial('mist', [(0, CREAM,.87),(1,CREAM,0)])
        self.radial('halo', [(0, MINT,.75),(1,JADE,0)])
        self.radial('shade', [(0, '#000b19',.8),(.53,'#001327',.5),(1,'#001b2a',0)])

    def ident(self):
        self.unique += 1
        return 'd'+str(self.unique)

    @staticmethod
    def paint(c):
        return f'url(#{c[1:]})' if c.startswith('@') else c

    def linear(self, key, colors, d='v'):
        v = {'v': 'x2="0" y2="1"', 'h': 'x2="1" y2="0"', 'diag': 'x2="1" y2="1"',
             'rdiag': 'x1="1" y1="0" x2="0" y2="1"', 'up':'x2="0" y1="1" y2="0"'}[d]
        self.defs[key] = f'<linearGradient id="{key}" {v}>{stops(colors)}</linearGradient>'
        return '@'+key

    def radial(self, key, colors, cx=.5, cy=.5, r=.5):
        self.defs[key] = f'<radialGradient id="{key}" cx="{cx}" cy="{cy}" r="{r}">{stops(colors)}</radialGradient>'
        return '@'+key

    def clip(self, path):
        k = self.ident()
        self.defs[k] = f'<clipPath id="{k}"><path d="{path}"/></clipPath>'
        return k

    def symbol(self, key, draw):
        if key not in self.defs:
            items = self.items
            self.items = []
            draw()
            self.defs[key] = f'<g id="{key}">'+''.join(self.items)+'</g>'
            self.items = items

    def use(self, key, transform='', opacity=1):
        self.items.append(f'<use xlink:href="#{key}" transform="{transform}" opacity="{clamp(opacity):.4f}"/>')

    @contextmanager
    def g(self, transform='', opacity=1, clip=None, name=None):
        attrs = ''
        if transform:
            attrs += f' transform="{transform}"'
        if opacity < 1:
            attrs += f' opacity="{clamp(opacity):.4f}"'
        if clip:
            attrs += f' clip-path="url(#{clip})"'
        if name:
            attrs += f' id="{escape(name)}"'
        self.items.append('<g'+attrs+'>')
        yield
        self.items.append('</g>')

    def shape(self, geom, fill, stroke, sw, op, dash=None):
        if op <= 0:
            return
        data = f'<{geom} fill="{self.paint(fill)}"'
        if stroke and sw > 0:
            data += f' stroke="{self.paint(stroke)}" stroke-width="{sw:.3f}"'
        if op < 1:
            data += f' opacity="{op:.4f}"'
        if dash:
            data += f' stroke-dasharray="{dash}"'
        self.items.append(data+'/>')

    def p(self, d, fill='none', stroke=None, sw=1, op=1, dash=None):
        self.shape(f'path d="{d}"', fill, stroke, sw, op, dash)

    def l(self, d, stroke, sw=1, op=1, dash=None):
        self.p(d, 'none', stroke, sw, op, dash)

    def a(self, x, y, r, a, b, stroke, sw=1, op=1, dash=None):
        self.l(arc(x,y,r,a,b), stroke, sw, op, dash)

    def e(self, x, y, rx, ry, fill='none', stroke=None, sw=1, op=1, dash=None):
        self.shape(f'ellipse cx="{x:.3f}" cy="{y:.3f}" rx="{rx:.3f}" ry="{ry:.3f}"',fill,stroke,sw,op,dash)

    def c(self, x, y, r, fill='none', stroke=None, sw=1, op=1, dash=None):
        self.shape(f'circle cx="{x:.3f}" cy="{y:.3f}" r="{r:.3f}"', fill,stroke,sw,op,dash)

    def rect(self, x, y, w, h, fill='none', stroke=None, sw=1, op=1, rx=0):
        self.shape(f'rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" rx="{rx:.2f}"',fill,stroke,sw,op)

    def star(self, x, y, r, fill=CREAM, op=1, a=0, sharp=.18):
        d = []
        for i in range(4):
            ang = a + i*90
            d.append(('M' if not i else '')+xy(*polar(x,y,r,ang))+' Q'+xy(*polar(x,y,r*sharp,ang+45))+' ')
        self.p(''.join(d)+xy(*polar(x,y,r,a))+'Z',fill,op=op)

    def svg(self, width=None, height=None, title=None):
        width = width or self.w
        height = height or self.h
        return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'width="{width}" height="{height}" viewBox="0 0 {self.w} {self.h}" '
                'stroke-linecap="round" stroke-linejoin="round">'
                + ('<title>'+escape(title)+'</title>' if title else '')+
                '<defs>'+''.join(self.defs.values())+'</defs>'+''.join(self.items)+'</svg>')

    def raster(self, width=None, height=None, transparent=False):
        width, height = width or self.w, height or self.h
        return rasterizer().render(self.svg(width,height).encode(), width, height, transparent)


@lru_cache(maxsize=1)
def rasterizer():
    return Rasterizer()


class Rasterizer:
    """One temporary SVG handle and one ARGB32 target per frame."""
    def __init__(self):
        self.rsvg = ct.CDLL(find_library('rsvg-2') or 'librsvg-2.so.2')
        self.cairo = ct.CDLL(find_library('cairo') or 'libcairo.so.2')
        self.gobject = ct.CDLL(find_library('gobject-2.0') or 'libgobject-2.0.so.0')
        def signature(lib, fn, result, *args):
            cb = getattr(lib, fn)
            cb.argtypes, cb.restype = args, result
        p, i = ct.c_void_p, ct.c_int
        signature(self.rsvg, 'rsvg_handle_new_from_data', p, ct.c_char_p, ct.c_size_t, p)
        signature(self.rsvg, 'rsvg_handle_render_cairo', i, p, p)
        signature(self.gobject, 'g_object_unref', None, p)
        signature(self.cairo, 'cairo_image_surface_create_for_data', p, p, i, i, i, i)
        signature(self.cairo, 'cairo_create', p, p)
        signature(self.cairo, 'cairo_destroy', None, p)
        signature(self.cairo, 'cairo_surface_flush', None, p)
        signature(self.cairo, 'cairo_surface_destroy', None, p)

    def render(self, data, w, h, transparent):
        from PIL import Image
        import sys
        if sys.byteorder != 'little':
            raise RuntimeError('A little-endian Cairo ARGB32 target is required.')
        handle = self.rsvg.rsvg_handle_new_from_data(data,len(data),None)
        if not handle:
            raise ValueError('Could not parse the generated SVG')
        frame = ct.create_string_buffer(w*h*4)
        surface = self.cairo.cairo_image_surface_create_for_data(frame,0,w,h,4*w)
        ctx = self.cairo.cairo_create(surface)
        try:
            if not self.rsvg.rsvg_handle_render_cairo(handle, ctx):
                raise RuntimeError('SVG rasterization failed')
            self.cairo.cairo_surface_flush(surface)
            if transparent:
                return Image.frombytes('RGBa',(w,h),frame.raw,'raw','BGRa').convert('RGBA')
            return Image.frombytes('RGB',(w,h),frame.raw,'raw','BGRX')
        finally:
            self.cairo.cairo_destroy(ctx)
            self.cairo.cairo_surface_destroy(surface)
            self.gobject.g_object_unref(handle)
