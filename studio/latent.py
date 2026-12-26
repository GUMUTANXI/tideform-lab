"""A small conditional motif model, trained on the synthetic priors in train.py."""

import json
import math
import re
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent
KINDS = {
    "tide": (
        "潮汐",
        "海水 海浪 潮汐 海湾 波涛 浪花 潮线 水面 湾灯 涌浪 霞光 海 风浪 月升 水波 汐 涌 tide wave ocean bay sea",
    ),
    "bloom": (
        "花瓣",
        "花瓣 莲花 牡丹 花朵 茶花 芙蓉 莲瓣 菊 花 植物 盛开 玉兰 lotus petal bloom flower rose leaf",
    ),
    "orbit": (
        "星芒",
        "星星 太阳 星芒 航标 星辰 罗盘 放射 北斗 方位 棱镜 星 环 轨道 sun orbit spark star compass prism celestial",
    ),
    "ridge": (
        "叠嶂",
        "群山 山脉 山谷 叠嶂 山峰 岩石 石林 山 云雾 远岫 风景 山水 peaks mountain ridge fog landscape",
    ),
    "shell": (
        "贝扇",
        "海螺 贝壳 折扇 扇形 鱼尾 扇贝 贝 银杏 扇 螺 叶 鳞 scallop gingko ginkgo shell fan scale",
    ),
    "arch": (
        "拱桥",
        "连廊 古桥 拱桥 回廊 桥影 门窗 窗格 廊 桥 门 拱 灯塔 arch gate bridge window portico",
    ),
}
MODS = {
    "fine": "细腻 细线 轻 盈 纤细 薄 绣 fine delicate thin light",
    "bold": "粗犷 厚 重 粗线 大胆 bold strong thick broad",
    "quiet": "简约 留白 宁静 简洁 安静 少 极简 quiet calm minimal simple",
    "busy": "繁复 层次 密集 多层 繁密 丰富 华丽 dense ornate layered lavish",
    "move": "飞扬 旋转 旋涡 动感 流动 翻卷 翻涌 弯曲 流线 flowing energy spinning dynamic swirl",
    "still": "水平 平缓 规整 平静 平行 对称 straight still mirror flat serene",
    "high": "高耸 挺拔 峻峭 上扬 高 浪尖 高潮 tall steep high peak",
    "low": "低平 低矮 下沉 扁平 矮 低 low shallow wide",
    "open": "疏朗 空灵 透气 轻盈 空旷 镂空 airy open sparse hollow",
    "glow": "金色 华彩 描金 金线 金边 金箔 暖金 金 黄金 gold gilded golden bronze",
    "moon": "月亮 月牙 明月 日出 落日 朝阳 夕阳 新月 太阳 月 sun moon dawn crescent sunset",
    "dust": "星点 珠光 闪烁 星尘 点点 颗粒 碎金 水珠 speckle dew dots dust sparkling",
}
AXES = (
    "count",
    "lift",
    "curl",
    "tilt",
    "spacing",
    "thick",
    "pupil",
    "spread",
    "gold",
    "spark",
    "drift",
    "edge",
)


def norm(s):
    return max(0.0, min(1.0, float(s)))


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def matches(text, patterns):
    score = 0.0
    for word in patterns.split():
        if word.isascii():
            found = re.search(r"(?<![a-z])" + word + "(?:s|ed|ing)?(?![a-z])", text)
        else:
            found = word in text
        if found:
            score += 1.4 if len(word) > 1 else 0.48
    return score


def cues(text):
    text = text.lower()
    w = np.array([matches(text, keys) for _, keys in KINDS.values()])
    w = w / w.sum() if w.sum() else np.zeros(len(w))
    mods = np.array([min(1, matches(text, keys) * 1.2) for keys in MODS.values()])
    return w, mods


@lru_cache(maxsize=1)
def weights():
    params = json.loads((DATA / "model.json").read_text())
    if (
        params["axes"] != list(AXES)
        or params["themes"] != list(KINDS)
        or params["modifiers"] != list(MODS)
    ):
        raise ValueError("参数文件与设计词表不匹配")
    return [np.array(a, dtype=np.float64) for a in params["layers"]]


def forward(x, params):
    w, b, v, c = params
    return 1 / (1 + np.exp(-(np.tanh(x @ w + b) @ v + c)))


def infer(text, seed, *, theme=None, reference=None, ratio=0.0):
    text_weights, modifiers = cues(text)
    mix = text_weights.copy()
    if theme:
        mix = np.eye(len(KINDS))[list(KINDS).index(theme)]
    if reference:
        ref = np.array(reference["themes"], float)
        mix = mix * (1 - ratio) + ref * (ratio if mix.sum() else 1)
    if mix.sum() < 0.001:
        mix[0] = 1.0
    mix /= mix.sum()
    # Keep three alternatives recognizably related, but let the seed move proportions.
    vector = bytes.fromhex(digest(str(seed) + ":" + text))
    noise = np.array(
        [int.from_bytes(vector[2 * i : 2 * i + 2], "little") / 32767.5 - 1 for i in range(4)]
    )
    h = np.hstack([mix, modifiers, noise])
    values = forward(h, weights())
    if reference and ratio:
        values = values * (1 - ratio * 0.55) + np.array(reference["axes"]) * ratio * 0.55
    result = dict(zip(AXES, (round(norm(t), 5) for t in values), strict=True))
    return dict(
        theme=list(KINDS)[int(mix.argmax())],
        values=result,
        keywords=[key for key, weight in zip(MODS, modifiers, strict=True) if weight > 0],
        blend={k: round(float(p), 4) for k, p in zip(KINDS, mix, strict=True) if p > 0.001},
        version="tide-mlp-1",
    )


def heading(v):
    return math.pi * (v - 0.5) * 0.48
