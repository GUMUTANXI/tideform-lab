"""Minimal rights ledger for the local lab. No access to external systems."""

import json
import re
from datetime import datetime, timezone
from hashlib import sha256
from unicodedata import category, normalize

from .latent import DATA, KINDS, infer
from .material import PALETTES, design_grid
from .motifs import panel
from .vision import clean, encode, feature, fusion, guide, similarity

CONFIG = json.loads((DATA / "materials.json").read_text(encoding="utf-8"))
BASIC = ("title", "source", "scope", "review", "confirmed")
PARTS = ("jewelry", "wood")
ROLES = {"maker": "设计师", "client": "消费者"}


def fmt(obj):
    return json.dumps(
        obj, sort_keys=True, allow_nan=False, separators=(",", ":"), ensure_ascii=False
    )


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fields(input_, required, others=()):
    if not isinstance(input_, dict):
        raise ValueError("请求必须为 JSON 对象")
    missing = [f for f in required if f not in input_]
    if missing:
        raise ValueError("缺少必要字段 " + "、".join(missing))
    if set(input_) - set(required) - set(others):
        raise ValueError("包含多余字段")


def text(value, title, minimum=1, limit=120):
    if not isinstance(value, str):
        raise ValueError(title + "须为文字")
    val = normalize("NFKC", value).strip()
    if (
        not minimum <= len(val) <= limit
        or any(category(c)[0] == "C" for c in val)
        or not any(c.isalnum() for c in val)
    ):
        raise ValueError(f"{title}请填 {minimum} 到 {limit} 个有效字符（单行）")
    if re.search(
        r"(?:\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b|(?<!\d)1[3-9]\d{9}(?!\d)|\b\d{15,18}[xX]?\b)", val
    ):
        raise ValueError("请使用合成代号，不要提交个人资料")
    return val


def rights(info):
    if not isinstance(info, dict) or info.get("confirmed") is not True:
        raise ValueError("请确认来源、使用范围和内容审核")
    title = text(info.get("title"), "标题", 1, 48)
    source = text(info.get("source"), "授权来源", 2, 160)
    review = text(info.get("review"), "内容审核说明", 4, 180)
    scope = info.get("scope")
    if (
        not isinstance(scope, list)
        or any(not isinstance(s, str) or s not in CONFIG["permissions"] for s in scope)
        or "design" not in scope
        or len(set(scope)) != len(scope)
    ):
        raise ValueError("请确认使用范围，至少勾选站内参考与改绘")
    if source.lower() in {
        "未知",
        "待定",
        "待核验",
        "不详",
        "未授权",
        "unknown",
        "n/a",
        "none",
        "null",
        "test",
        "不清楚",
    }:
        raise ValueError("请提供可追溯的授权来源")
    return dict(title=title, source=source, scope=scope, review=review, confirmed=True)


def add_asset(db, metadata, im, origin, recipe=None, uid=None):
    good = rights(metadata)
    image = encode(im)
    value = dict(
        **good,
        origin=origin,
        recipe=recipe,
        feature=feature(im),
        sha256=sha256(image).hexdigest(),
        added=stamp(),
    )
    if db.execute(
        "SELECT 1 FROM tf_assets WHERE json_extract(info, '$.sha256')=?", (value["sha256"],)
    ).fetchone():
        raise ValueError("同图已经登记或停用，不可通过重复入库改写授权")
    if uid is None:
        uid = "U" + str(1 + db.execute("SELECT count(*) FROM tf_assets").fetchone()[0]).zfill(5)
    db.execute("INSERT INTO tf_assets(id,info,pixels) VALUES (?,?,?)", (uid, fmt(value), image))
    return brief(uid, value)


def entry(db, k):
    if not isinstance(k, str) or not re.fullmatch("[RU][0-9]{2,9}", k):
        raise ValueError("请先选择一项素材")
    row = db.execute("SELECT info,closed FROM tf_assets WHERE id=?", (k,)).fetchone()
    if not row:
        raise ValueError("素材不存在")
    if row["closed"]:
        raise ValueError("此素材已停用，关联设计不可继续使用")
    return json.loads(row["info"])


def brief(k, it, closure=None):
    return dict(
        id=k,
        **{name: it[name] for name in BASIC},
        origin=it["origin"],
        sha256=it["sha256"],
        added=it["added"],
        closed=closure,
        theme=it["recipe"]["theme"] if it.get("recipe") else None,
    )


def allowed(db, keys):
    active = set(CONFIG["permissions"])
    for rid in keys:
        active.intersection_update(entry(db, rid)["scope"])
    return sorted(active)


def add_design(
    db, author, title, kind, prompt, recipe, colors, palette, keys, seed, ratio, parent=None
):
    p = 1 + db.execute("SELECT COUNT(*) FROM tf_designs").fetchone()[0]
    key = "D" + str(p).zfill(4)
    info = dict(
        id=key,
        author=author,
        kind=kind,
        title=title,
        prompt=prompt,
        recipe=recipe,
        palette=palette,
        colors=colors,
        assets=keys,
        scope=allowed(db, keys),
        params=design_grid(kind, recipe["values"]),
        seed=seed,
        ratio=ratio,
        parent=parent,
        created=stamp(),
    )
    db.execute("INSERT INTO tf_designs(id,info) VALUES (?,?)", (key, fmt(info)))
    return info


def get_design(db, key, manufacture=False):
    if not isinstance(key, str) or not re.fullmatch("D[0-9]{4,10}", key):
        raise ValueError("设计编号无效")
    record = db.execute("SELECT info FROM tf_designs WHERE id=?", (key,)).fetchone()
    if not record:
        raise ValueError("设计不存在")
    item = json.loads(record[0])
    scope = allowed(db, item["assets"])
    if "design" not in scope or (manufacture and item["kind"] not in scope):
        raise ValueError("现有授权不含此产品打样，请换用获准素材")
    return item


def init(db):
    db.execute(
        "CREATE TABLE IF NOT EXISTS tf_assets(id TEXT PRIMARY KEY,info TEXT NOT NULL,pixels BLOB NOT NULL,closed TEXT)"
    )
    db.execute("CREATE TABLE IF NOT EXISTS tf_designs(id TEXT PRIMARY KEY,info TEXT NOT NULL)")
    db.execute(
        "CREATE TABLE IF NOT EXISTS tf_entries(id TEXT PRIMARY KEY,asset TEXT NOT NULL REFERENCES tf_assets(id))"
    )
    if db.execute("SELECT count(*) FROM tf_assets").fetchone()[0]:
        return
    if sorted(CONFIG["permissions"]) != ["design", "jewelry", "wood"]:
        raise ValueError("缺少必要授权字段")
    for seed in CONFIG["origins"]:
        recipe = infer(seed["prompt"], seed["seed"])
        colors = PALETTES[seed["palette"]][1]
        im = panel(recipe).image(352, colors)
        add_asset(db, seed, im, "图谱", recipe, seed["id"])
        add_design(
            db,
            "maker",
            seed["title"],
            seed["kind"],
            seed["prompt"],
            recipe,
            colors,
            seed["palette"],
            [seed["id"]],
            seed["seed"],
            0,
        )
    if not db.execute("SELECT count(*) FROM tf_assets").fetchone()[0]:
        raise ValueError("初始图谱不能为空")


def reference(db, record):
    anchors = [
        json.loads(a[0])
        for a in db.execute(
            "SELECT info FROM tf_assets WHERE id LIKE 'R%' AND closed IS NULL ORDER BY id"
        )
    ]
    if not anchors:
        raise ValueError("缺少自制风格锚点")
    return guide(record["feature"], anchors)


def licenced(db, body):
    fields(body, BASIC + ("image",))
    good = rights(body)
    im = clean(body["image"])
    return {"item": add_asset(db, good, im, "本地入库")}


def match(db, body):
    fields(body, [], ("q", "asset_id", "kind"))
    term = text(body["q"], "检索词", 1, 70).lower() if body.get("q") != "" and "q" in body else ""
    ref = entry(db, body["asset_id"]) if body.get("asset_id") not in (None, "") else None
    kind = body.get("kind", "")
    if kind and kind not in PARTS:
        raise ValueError("不支持此种工艺")
    result = []
    for row in db.execute("SELECT id,info,closed FROM tf_assets ORDER BY rowid DESC"):
        item = json.loads(row["info"])
        if row["closed"] and (term or ref or kind):
            continue
        if kind and kind not in item["scope"]:
            continue
        name = brief(row["id"], item, json.loads(row["closed"]) if row["closed"] else None)
        words = " ".join(
            [
                name["title"],
                name["source"],
                name["id"],
                name["review"],
                *KINDS.get(name["theme"], ()),
            ]
        ).lower()
        tokens = term.split()
        ratio = sum(t in words for t in tokens) / len(tokens) if tokens else 0
        if term and not ratio:
            continue
        score = similarity(item["feature"], ref["feature"]) if ref else 0.0
        result.append(
            dict(
                **name,
                similarity=round(score * 100, 1) if ref else None,
                rank=0.73 * score + 0.27 * ratio,
            )
        )
    result.sort(key=lambda x: -x["rank"])
    return dict(items=result)


def retire(db, body):
    fields(body, ("asset_id", "reason"))
    k = body["asset_id"]
    if not isinstance(k, str) or not k.startswith("U"):
        raise ValueError("只支持停用本地新增素材")
    entry(db, k)
    reason = text(body["reason"], "停用原因", 4, 160)
    db.execute(
        "UPDATE tf_assets SET closed=? WHERE id=?", (fmt(dict(at=stamp(), reason=reason)), k)
    )
    return {"closed": k}


def permitted(body, key, default, choices, error):
    value = body.get(key, default)
    if not isinstance(value, str) or value not in choices:
        raise ValueError(error)
    return value


def generate(db, body):
    fields(
        body,
        ("kind", "palette", "author", "seed"),
        ("prompt", "title", "base", "asset_id", "ratio", "theme"),
    )
    kind = permitted(body, "kind", None, PARTS, "产品不匹配")
    palette = permitted(body, "palette", None, PALETTES, "配色不匹配")
    role = permitted(body, "author", None, ROLES, "创作角色不匹配")
    parent = body.get("base") or None
    base = get_design(db, parent) if parent else None
    ks = list(base["assets"]) if base else []
    prompt = body.get("prompt", "")
    if not isinstance(prompt, str):
        raise ValueError("请填写文字提示或选择参考图")
    prompt = text(prompt, "提示词", 1, 260) if prompt.strip() else ""
    refkey = body.get("asset_id")
    record = entry(db, refkey) if refkey not in ("", None) else None
    if role == "client" and not (base or record):
        raise ValueError("参与定制请先选定原款或参考图")
    if not (prompt or record or base):
        raise ValueError("文字提示和参考图至少提供一项")
    if record and refkey not in ks:
        ks.append(refkey)
    if len(ks) > 20:
        raise ValueError("已关联 20 份素材，请先核对授权")
    seed = body["seed"]
    if type(seed) is not int or not 0 <= seed <= 99_999_997:
        raise ValueError("种子必须为 0 至 99999997 的整数")
    strength = body.get("ratio", 0.5 if record else 0)
    if (
        type(strength) not in (int, float)
        or not 0 <= strength <= 1
        or (not record and strength != 0)
    ):
        raise ValueError("参考强度应为 0 至 1，无参考图请填 0")
    if not prompt and record and not strength:
        raise ValueError("仅用参考图创作时强度应大于 0")
    theme = permitted(body, "theme", "", [*KINDS, ""], "请核对系列")
    if not prompt and base and not record:
        prompt = base["prompt"]
    if not theme and base:
        theme = base["recipe"]["theme"]
    title = text(body["title"], "款名", 1, 28) if body.get("title") else None
    ref = reference(db, record) if record else None
    colors = fusion(PALETTES[palette][1], record["feature"]["ink"] if record else None, strength)
    drawings = []
    for n in range(3):
        recipe = infer(prompt, seed + n, reference=ref, ratio=strength, theme=theme or None)
        if base:
            for k, current in recipe["values"].items():
                original = base["recipe"]["values"][k]
                recipe["values"][k] = round(original * 0.34 + current * 0.66, 5)
        name = (
            (title or KINDS[recipe["theme"]][0] + " · " + PALETTES[palette][0]) + " 0" + str(n + 1)
        )
        drawings.append(
            add_design(
                db,
                role,
                name,
                kind,
                prompt,
                recipe,
                colors,
                palette,
                ks,
                seed + n,
                strength,
                parent,
            )
        )
    return {"designs": drawings}


def contest(db, body):
    from designkit import payload

    fields(body, ("entry_id", "approve"))
    if body["approve"] is not True:
        raise ValueError("请先核对模拟签样与演示授权")
    key = body["entry_id"]
    if not isinstance(key, str):
        raise ValueError("作品编号无效")
    info = payload(key)
    row = db.execute("SELECT asset FROM tf_entries WHERE id=?", (key,)).fetchone()
    if row:
        return {"item": brief(row[0], entry(db, row[0])), "replayed": True}
    prompt, seed, pal = {
        "J01": ("花瓣 对称 弯曲 细腻", 341, "lagoon"),
        "W01": ("花瓣 窗格 旋转", 693, "chestnut"),
    }[key]
    recipe = infer(prompt, seed)
    im = panel(recipe).image(352, PALETTES[pal][1])
    record = add_asset(db, info, im, "赛事模拟", recipe)
    db.execute("INSERT INTO tf_entries VALUES (?,?)", (key, record["id"]))
    return {"item": record, "replayed": False}


def overview(db, body):
    fields(body, [], ("limit", "offset"))
    n = body.get("limit", 30)
    start = body.get("offset", 0)
    if (
        type(n) is not int
        or not 1 <= n <= 120
        or type(start) is not int
        or not 0 <= start <= 1_000_000
    ):
        raise ValueError("分页范围不正确")
    assets = match(db, {})["items"]
    unavailable = {a["id"] for a in assets if a["closed"]}
    designs = []
    for row in db.execute(
        "SELECT info FROM tf_designs ORDER BY rowid DESC LIMIT ? OFFSET ?", (n, start)
    ):
        d = json.loads(row[0])
        d["inactive"] = bool(unavailable.intersection(d["assets"]))
        designs.append(d)
    return dict(
        assets=assets,
        designs=designs,
        count=db.execute("SELECT COUNT(*) FROM tf_designs").fetchone()[0],
        palettes=PALETTES,
        permissions=CONFIG["permissions"],
        boundary=CONFIG["boundary"],
        roles=ROLES,
        themes={k: v[0] for k, v in KINDS.items()},
    )


def run(db, action, body):
    f = {
        "overview": overview,
        "add": licenced,
        "retire": retire,
        "search": match,
        "generate": generate,
        "contest": contest,
    }.get(action)
    if f is None:
        raise ValueError("没有此创作操作")
    return f(db, body)
