"""Local visual search and reference conditioning. No network or EXIF storage."""

from base64 import b64decode
from binascii import Error
from io import BytesIO

import numpy as np
from PIL import Image, ImageColor, ImageOps, UnidentifiedImageError

from .latent import AXES, KINDS, norm


def encode(image, fmt="PNG"):
    buf = BytesIO()
    image.save(buf, format=fmt, quality=94, subsampling=0)
    return buf.getvalue()


def clean(encoded):
    if not isinstance(encoded, str) or len(encoded) > 2_796_204:
        raise ValueError("图片限 2 MiB")
    try:
        data = b64decode(encoded, validate=True)
        if len(data) > 2_097_152:
            raise ValueError("图片限 2 MiB")
        with Image.open(BytesIO(data), formats=["PNG", "JPEG"]) as im:
            if min(im.size) < 48 or max(im.size) > 4096 or im.width * im.height > 4_194_304:
                raise ValueError("图片短边至少 48，长边至多 4096，总像素不超过 4194304")
            if getattr(im, "n_frames", 1) != 1:
                raise ValueError("仅接受单帧图片")
            im.verify()
        with Image.open(BytesIO(data), formats=["PNG", "JPEG"]) as im:
            source = ImageOps.exif_transpose(im).convert("RGBA")
            source.thumbnail((512, 512), Image.Resampling.LANCZOS)
            safe = Image.new("RGB", source.size, "#f1ece1")
            safe.paste(source, mask=source.getchannel("A"))
        return safe
    except (
        Image.DecompressionBombError,
        UnidentifiedImageError,
        Error,
        SyntaxError,
        OverflowError,
        EOFError,
        OSError,
        TypeError,
    ) as err:
        raise ValueError("图片解析失败，请使用有效的 PNG 或 JPEG") from err


def unit(vec):
    return vec / (np.linalg.norm(vec) + 1e-9)


def feature(im):
    # A visual descriptor independent of captions. Normalize light level,
    # pool local contrast and retain a coarse color distribution.
    im = ImageOps.pad(
        im.convert("RGB"), (96, 96), color=(236, 232, 225), method=Image.Resampling.LANCZOS
    )
    a = np.asarray(im, dtype=float) / 255
    luma = a @ np.array([0.299, 0.587, 0.114])
    gy, gx = np.gradient(luma)
    mag = np.hypot(gy, gx)

    def pool(img):
        return img.reshape(12, 8, 12, 8).mean(axis=(1, 3)).ravel()

    contrast = unit(pool(abs(luma - np.median(luma))))
    bins = np.histogramdd(a.reshape(-1, 3), bins=(4, 4, 4), range=[(0, 1)] * 3)[0]
    parts = (unit(pool(mag)) * 0.69, contrast * 0.63, unit(np.sqrt(bins.ravel())) * 0.35)
    desc = unit(np.hstack(parts))
    small = im.quantize(colors=12, method=Image.Quantize.MEDIANCUT)
    values = np.array(small.getpalette(), int).reshape(-1, 3)
    freq = sorted(small.getcolors(), reverse=True)
    paint = [values[i] for n, i in freq if n > 30]
    if not paint:
        paint = [values[freq[0][1]]]
    paint.sort(key=lambda v: v @ [0.299, 0.587, 0.114])
    c = [paint[round(i * (len(paint) - 1))].tolist() for i in (0, 0.64, 0.47, 0.86, 0.26, 1.0)]
    return dict(
        vector=desc.round(6).tolist(),
        ink=c,
        light=round(float(luma.mean()), 5),
        spread=round(float(luma.std()), 5),
        density=round(float((mag > 0.055).mean()), 5),
        weight=round(float(mag.mean()), 5),
    )


def fusion(base, palette, strength):
    if not palette or not strength:
        return base
    a = np.array([ImageColor.getrgb(s) for s in base], float)
    b = np.array(palette, float)
    # Preserve outline contrast when a reference is nearly monochrome.
    scale = 0.78 * strength * min(1.0, 0.16 + float(np.ptp(b, axis=0).mean()) / 130)
    rgb = np.uint8(np.rint(a * (1 - scale) + b * scale))
    return ["#%02x%02x%02x" % tuple(c) for c in rgb]


def similarity(f, g):
    return norm(np.asarray(f["vector"]) @ np.asarray(g["vector"]))


def guide(feat, anchors):
    ranks = sorted(((similarity(feat, a["feature"]), a) for a in anchors), key=lambda x: -x[0])
    weight = np.exp(17 * (np.array([r[0] for r in ranks]) - 1))
    weight = weight / weight.sum()
    themes = np.zeros(len(KINDS))
    params = np.zeros(len(AXES))
    for (_, a), w in zip(ranks, weight, strict=True):
        model = a["recipe"]
        themes[list(KINDS).index(model["theme"])] += w
        params += np.array([model["values"][k] for k in AXES]) * w
    for k, val in {
        "count": feat["density"] * 2.35,
        "lift": 0.26 + feat["spread"] * 1.35,
        "thick": feat["weight"] * 7,
        "spacing": 1.0 - feat["density"] * 2,
        "gold": feat["light"] * 1.32,
        "spark": feat["spread"] * 2.35,
    }.items():
        idx = AXES.index(k)
        params[idx] = params[idx] * 0.51 + 0.49 * norm(val)
    return dict(themes=themes.round(6).tolist(), axes=params.round(6).tolist())
