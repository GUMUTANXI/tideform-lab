"""Produce a crawlable bilingual page without a front-end runtime dependency."""

from html import escape


def showcase(page, origin):
    en = page["lang"] == "en"

    def local(zh, english):
        return english if en else zh

    def put(key):
        return escape(page[key])

    def menu(key):
        return "".join(
            f'<option value="{escape(row["id"])}">{escape(row["name"])}</option>'
            for row in page[key]
        )

    def path(lang, topic=None):
        topic = topic or page["focus"]
        return f"/export/{put('industry')}/{lang}" + (
            "/" + escape(topic) if topic != "sample" else ""
        )

    def url(lang):
        return escape(origin) + path(lang)

    parts = "".join(
        f"<article><span>0{j}</span><h3>{escape(row['title'])}</h3><p>{escape(row['text'])}</p></article>"
        for j, row in enumerate(page["sections"], 1)
    )
    links = "".join(
        f'<a aria-current="{"page" if t["id"] == page["focus"] else "false"}" href="{path(page["lang"], t["id"])}">{escape(t["name"])}</a>'
        for t in page["topics"]
    )
    key = escape(", ".join(page["keywords"]))
    return f"""<!doctype html>
<html lang="{local("zh-Hans", "en")}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{put("title")} · Tideform</title>
<meta name="description" content="{put("description")}">
<meta name="keywords" content="{key}">
<link rel="canonical" href="{url(page["lang"])}">
<link rel="alternate" hreflang="zh-Hans" href="{url("zh")}">
<link rel="alternate" hreflang="en" href="{url("en")}">
<link rel="alternate" hreflang="x-default" href="{url("en")}">
<meta property="og:title" content="{put("title")}">
<meta property="og:description" content="{put("description")}">
<meta property="og:url" content="{url(page["lang"])}">
<meta property="og:image" content="{escape(origin)}/web/img/{put("industry")}.jpg">
<meta property="og:type" content="website">
<link rel="icon" href="/web/img/sail.svg" type="image/svg+xml">
<link rel="stylesheet" href="/web/export.css"><script src="/web/export.js" defer></script></head>
<body>
<header><b><img src="/web/img/sail.svg" width="36" height="36" alt=""> Tideform</b>
<small>{local("工艺样册 · 演示", "MATERIAL STUDIES · DEMO")}</small>
<nav><a href="{path("en" if not en else "zh")}" hreflang="{local("en", "zh-Hans")}">{local("English", "简体中文")}</a>
<a href="#inquiry" class="button">{local("询盘", "Inquiry")} ↗</a></nav></header>
<main>
<section class="hero">
<div><label>{local("样品档案", "Sample collection")}　/　{put("industry").upper()}</label>
<h1>{put("product")}</h1><p>{put("scene")}</p><aside>{links}</aside>
<h2>{put("headline")}</h2>
<p>{put("summary")}</p><a class="button" href="#inquiry">{local("记录模拟意向", "Record sample interest")}　↓</a></div>
<figure><img src="/web/img/{put("industry")}.jpg" width="760" height="760" alt="{put("product")}"><figcaption>{local("自制概念效果图 · 无实际库存", "Concept visualization · No physical inventory")}</figcaption></figure>
</section>
<section class="articles">{parts}</section>
<section id="inquiry">
<div><label>{local("外贸模拟", "Local demonstration")}</label><h2>{local("记录需求", "Log a request")}</h2><p>{put("notice")}</p></div>
<form data-lang="{put("lang")}" data-industry="{put("industry")}">
<label>{local("目的市场", "Destination market")}<select name="market">{menu("markets")}</select></label>
<label>{local("主题", "Topic")}<select name="topic">{menu("topics")}</select></label>
<label>{local("数量", "Quantity")} ({put("unit")})<input name="quantity" min="1" max="100000" type="number" value="60" required></label>
<label class="check"><input type="checkbox" name="consent" required>
{local("同意仅在本机演练中记录匿名需求。", "I agree to save an anonymous request in this local demo.")}</label>
<button class="button" type="submit">{put("cta")}　↗</button>
<output aria-live="polite"></output></form>
</section></main>
<footer>TIDEFORM <span>{local("演示样册，不接收真实订单", "Sample catalog. No live orders.")}</span></footer>
</body></html>"""
