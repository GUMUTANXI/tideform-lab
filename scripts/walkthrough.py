"""Embed only reviewed local images and generated test rows. No external resources."""

import base64
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCREENS = [
    ("studio", "共创工作台", "选择原款改绘，参考图的使用范围随设计保留。"),
    ("assessment", "工艺初判", "J1 夹具要求镶爪至少厚 0.50 mm，0.48 mm 的 GJ03 需要调整。"),
    ("order", "定制台账", "读一笔返工、复检、发货及分成后的演练订单。"),
    ("industries", "六类样品", "珠宝、木作、鞋服、收纳、石刻、手编六个行业的合成样册。"),
    ("sample-site", "英文样册", "木作样册按主题生成中英文页面。提交后用回执号在企业服务中查找。"),
    ("harbor", "企业服务", "知识问答引用条目，模拟询盘自动分配给合适岗位。"),
    ("episode", "湾灯剧场", "正片及角色档案随仓库提供。此处为剧场界面截图。"),
    ("studio-mobile", "手机竖屏", "390 像素宽的工作台界面。"),
]


def embed(path):
    mime = "svg+xml" if path.suffix == ".svg" else "jpeg"
    return f"data:image/{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def assemble(records):
    import json

    page = (ROOT / "scripts/tour.html").read_text("utf-8")
    cards = [
        dict(label=label, text=text, image=embed(ROOT / "docs/evidence" / (name + ".jpg")))
        for name, label, text in SCREENS
    ]
    return (
        page.replace("@LOGO@", embed(ROOT / "web/img/sail.svg"))
        .replace("@SCREENS@", json.dumps(cards, ensure_ascii=False).replace("<", r"\u003c"))
        .replace("@RECORDS@", records.replace("<", r"\u003c"))
    )
