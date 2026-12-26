"""Load two fixed local resources. Only texts cleared for this demo can be served."""

import json
import re
from pathlib import Path

LANGUAGES = ("zh", "en")
TOPICS = ("sample", "quote", "custom")
SECTIONS = ("scene", "sample", "custom", "quality", "quote")


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("配置存在重复字段")
    return result


def _require(condition):
    if not condition:
        raise ValueError("行业配置缺字段或值无效")


def _plain(value):
    return (
        isinstance(value, str) and 1 <= len(value) <= 500
        and value.strip() == value and value.isprintable()
        and not re.search(r"@|://|[<>]|www\.", value, re.I)
    )


def _labels(items):
    _require(isinstance(items, list) and items and all(map(_plain, items)))
    _require(len(items) == len(set(items)))


def _localized(item):
    _require(isinstance(item, dict) and all(_plain(item.get(lang)) for lang in LANGUAGES))


def validate(shared, profiles):
    """Reject malformed configuration before serving any content."""
    try:
        for key, expected in (
            ("markets", ("EU", "NA", "APAC", "OTHER")),
            ("topics", TOPICS),
            ("channels", ("site", "event", "referral")),
            ("sections", SECTIONS),
        ):
            _require(isinstance(shared[key], dict) and set(shared[key]) == set(expected))
            for option in shared[key].values():
                _localized(option)
                if key == "sections":
                    _labels(option["terms"])
        _localized(shared["notice"])
        _require(isinstance(profiles, list) and profiles)
        catalog = {}
        aliases = set()
        for item in profiles:
            key = item["id"]
            _require(re.fullmatch("[a-z][a-z0-9_]{1,23}", key) and key not in catalog)
            _require(item["review"] in ("hold", "demo_only"))
            for field in ("name", "version", "source", "rights"):
                _require(_plain(item[field]))
            _labels(item["aliases"])
            names = {name.casefold() for name in item["aliases"]}
            _require(names.isdisjoint(aliases))
            aliases.update(names)
            policy = item["policy"]
            _require(_plain(policy["role"]))
            for field in ("priority_qty", "priority_hours", "standard_hours"):
                _require(type(policy[field]) is int and policy[field] > 0)
            _require(policy["priority_hours"] <= policy["standard_hours"] <= 720)
            _require(policy["priority_qty"] <= 100_000)
            _localized(item["unit"])
            _localized(item["product"])
            _localized(item["headline"])
            for lang in LANGUAGES:
                _labels(item["keywords"][lang])
            _require(set(item["sections"]) == set(SECTIONS))
            for doc in item["sections"].values():
                _localized(doc)
                _require(_plain(doc["question"]))
                _labels(doc["terms"])
            if item["review"] == "demo_only":
                catalog[key] = item
        _require(catalog)
        return catalog
    except (TypeError, KeyError, AttributeError) as exc:
        raise ValueError("请核对行业配置的字段和类型") from exc


def _load():
    shared = json.loads(Path(__file__).with_name("shared.json").read_text("utf-8"), object_pairs_hook=_unique)
    items = json.loads(Path(__file__).with_name("catalog.json").read_text("utf-8"), object_pairs_hook=_unique)
    active = validate(shared, items)
    # Retain scope words for withheld profiles without indexing their content.
    scopes = {item["id"]: tuple(item["aliases"]) for item in items}
    return shared, active, scopes


SHARED, PROFILES, SCOPES = _load()


def choice(value, allowed, field):
    if not isinstance(value, str) or value not in allowed:
        raise ValueError(f"{field}无效")
    return value


def options(key, lang="zh"):
    return [{"id": code, "name": item[lang]} for code, item in SHARED[key].items()]


def directory():
    return [
        {"id": profile["id"], "name": profile["name"], "product": profile["product"]["zh"], "unit": profile["unit"]["zh"],
         "scene": profile["sections"]["scene"]["zh"]}
        for profile in PROFILES.values()
    ]


def document(profile, section, lang="zh"):
    doc = profile["sections"][section]
    return {
        "id": f"{profile['id']}-{section}",
        "title": SHARED["sections"][section][lang],
        "text": doc[lang],
        "source": profile["source"],
        "version": profile["version"],
        "question": doc["question"] if lang == "zh" else SHARED["sections"][section][lang],
    }


def site(profile, lang, focus):
    """Assemble a localized product page. Public pages never touch customer data."""
    choice(focus, TOPICS, "页面主题")
    product = profile["product"][lang]
    scene = profile["sections"]["scene"][lang]
    summary = profile["sections"][focus][lang]
    heading = SHARED["sections"][focus][lang]
    zh = lang == "zh"
    intro = summary.split("。" if zh else ". ", 1)[0].rstrip(".。")
    description = (f"{product} · {heading}。{intro}。" if zh
                   else f"{product} · {heading}. {intro}.")
    if len(description) > 160:
        short = description[:159] if zh else description[:159].rsplit(" ", 1)[0]
        description = short.rstrip("。., ，") + "…"
    return {
        "industry": profile["id"],
        "lang": lang,
        "focus": focus,
        "title": f"{product} · {heading}",
        "keywords": list(profile["keywords"][lang]),
        "description": description,
        "product": product,
        "unit": profile["unit"][lang],
        "headline": profile["headline"][lang],
        "summary": summary,
        "scene": scene,
        "sections": [
            {"title": SHARED["sections"][key][lang], "text": profile["sections"][key][lang]}
            for key in SECTIONS if key not in ("scene", focus)
        ],
        "cta": "记录模拟询盘" if zh else "Save demo inquiry",
        "notice": SHARED["notice"][lang],
        "markets": options("markets", lang),
        "topics": options("topics", lang),
        "version": profile["version"],
        "review": profile["review"],
    }
