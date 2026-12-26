"""Local event-driven follow-up. The caller owns the SQLite transaction."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import re
import sqlite3

from .catalog import LANGUAGES, PROFILES, SHARED, TOPICS, choice

STAGES = {"new": "待跟进", "followed": "跟进中", "quoted": "已报价", "won": "已成交", "lost": "已失单"}
ACTIONS = {"follow": "记录跟进", "quote": "记录报价", "win": "记录成交", "lose": "标记失单"}
TRANSITIONS = {
    "new": {"follow": "followed", "lose": "lost"},
    "followed": {"quote": "quoted", "lose": "lost"},
    "quoted": {"win": "won", "lose": "lost"},
    "won": {},
    "lost": {},
}
TASKS = {
    "new": "核对需求并记录首次跟进",
    "followed": "补齐报价资料，提交人工核价",
    "quoted": "核对报价反馈，记录成交或失单",
    "won": "成交归档，转人工交接",
    "lost": "已归档，停止跟进",
}

_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS h_meta (name TEXT PRIMARY KEY)",
    """CREATE TABLE IF NOT EXISTS h_leads (
        id INTEGER PRIMARY KEY,
        industry TEXT NOT NULL,
        lang TEXT NOT NULL CHECK (lang IN ('zh', 'en')),
        market TEXT NOT NULL,
        topic TEXT NOT NULL CHECK (topic IN ('sample', 'quote', 'custom')),
        quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 100000),
        channel TEXT NOT NULL,
        request_hash TEXT,
        consent_at TEXT NOT NULL,
        seed INTEGER NOT NULL CHECK (seed IN (0, 1)),
        stage TEXT NOT NULL CHECK (stage IN ('new', 'followed', 'quoted', 'won', 'lost')),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        priority TEXT NOT NULL,
        hours INTEGER NOT NULL CHECK (hours BETWEEN 1 AND 720),
        role TEXT NOT NULL,
        product TEXT NOT NULL,
        unit TEXT NOT NULL,
        excerpt TEXT NOT NULL,
        quote_excerpt TEXT NOT NULL,
        version TEXT NOT NULL,
        UNIQUE (industry, request_hash)
    )""",
    "CREATE INDEX IF NOT EXISTS h_stage ON h_leads(industry, stage, id)",
    """CREATE TABLE IF NOT EXISTS h_events (
        id INTEGER PRIMARY KEY,
        lead_id INTEGER NOT NULL REFERENCES h_leads(id),
        from_stage TEXT,
        to_stage TEXT NOT NULL,
        action TEXT NOT NULL,
        at TEXT NOT NULL,
        actor TEXT NOT NULL,
        task TEXT NOT NULL,
        due_at TEXT,
        draft TEXT NOT NULL,
        doc_id TEXT,
        version TEXT NOT NULL,
        UNIQUE (lead_id, to_stage)
    )""",
)

_JOIN = """
    SELECT l.*, e.task, e.due_at, e.draft, e.doc_id
    FROM h_leads l JOIN h_events e ON l.id=e.lead_id AND l.stage=e.to_stage
"""


def _utc():
    return datetime.now(timezone.utc).replace(microsecond=0)


def _iso(dt):
    return dt.isoformat().replace("+00:00", "Z")


def _rows(db, sql, parameters):
    cursor = db.cursor()
    cursor.row_factory = sqlite3.Row
    return cursor.execute(sql, parameters)


def _integer(value, minimum, maximum, field):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{field}须为 {minimum} 至 {maximum} 的整数")
    return value


def _draft(lead, stage):
    """Return a draft and its catalog section. No sending capability."""
    zh = lead["lang"] == "zh"
    product = lead["product"]
    if stage == "new":
        quantity = lead["quantity"]
        unit = lead["unit"]
        topic = SHARED["topics"][lead["topic"]][lead["lang"]]
        intro = (
            f"已记录{product}需求，{topic}，数量 {quantity} {unit}。"
            if zh else f"{topic} for {product}. Quantity ({unit}) · {quantity}. "
        )
        return intro + lead["excerpt"], lead["topic"]
    if stage == "followed":
        intro = f"请核对{product}的询价资料。" if zh else f"Please review the details for {product}. "
        return intro + lead["quote_excerpt"], "quote"
    if stage == "quoted":
        return (
            f"请核对{product}的规格与报价记录，反馈是否需要调整。"
            if zh else f"Please check the specifications and quote for {product} and note any changes."
        ), None
    return "", None


def _schedule(db, lead_id, previous, action, now):
    lead = _rows(db, "SELECT * FROM h_leads WHERE id=?", (lead_id,)).fetchone()
    stage = lead["stage"]
    due = _iso(now + timedelta(hours=lead["hours"])) if TRANSITIONS[stage] else None
    draft, section = _draft(lead, stage)
    source = f"{lead['industry']}-{section}" if section else None
    actor = "自动建档" if previous is None else lead["role"]
    db.execute(
        """INSERT INTO h_events
           (lead_id, from_stage, to_stage, action, at, actor, task, due_at, draft, doc_id, version)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (lead_id, previous, stage, action, _iso(now), actor, TASKS[stage], due, draft, source, lead["version"]),
    )


def _register(db, profile, data, now, *, seed=False):
    if data.get("consent") is not True:
        raise ValueError("请确认同意保存模拟询盘")
    lang = choice(data.get("lang"), LANGUAGES, "语言")
    market = choice(data.get("market"), SHARED["markets"], "市场")
    topic = choice(data.get("topic"), TOPICS, "需求类型")
    channel = choice(data.get("channel", "site"), SHARED["channels"], "获客渠道")
    quantity = _integer(data.get("quantity"), 1, 100_000, "数量")
    digest = None
    if "request_id" in data:
        key = data["request_id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{8,64}", key):
            raise ValueError("重试标识格式无效")
        digest = sha256(key.encode("ascii")).hexdigest()

    policy = profile["policy"]
    priority = quantity >= policy["priority_qty"]
    hours = policy["priority_hours" if priority else "standard_hours"]
    stamp = _iso(now)
    payload = (lang, market, topic, quantity, channel)
    # Keep the decision, time allowance and approved excerpts with each lead.
    # Edits to a profile must not silently rewrite outstanding work.
    cursor = db.execute(
        """INSERT INTO h_leads
           (industry, lang, market, topic, quantity, channel, request_hash, consent_at, seed,
            stage, created_at, updated_at, priority, hours, role, product, unit, excerpt, quote_excerpt, version)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'new', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(industry, request_hash) DO NOTHING""",
        (profile["id"], *payload, digest, stamp, int(seed), stamp, stamp,
         "优先" if priority else "常规", hours, policy["role"], profile["product"][lang],
         profile["unit"][lang], profile["sections"][topic][lang], profile["sections"]["quote"][lang],
         profile["version"]),
    )
    if cursor.rowcount == 0:
        existing = _rows(
            db, """SELECT id, lang, market, topic, quantity, channel
                   FROM h_leads WHERE industry=? AND request_hash=?""", (profile["id"], digest)
        ).fetchone()
        if tuple(existing)[1:] != payload:
            raise ValueError("重试标识已用于另一条询盘")
        return existing["id"]
    lead_id = cursor.lastrowid
    _schedule(db, lead_id, None, "inquire", now)
    return lead_id


def inquire(db, profile, body):
    lead_id = _register(db, profile, body, _utc())
    return {
        "lead_id": lead_id,
        "receipt": f"R{lead_id:06d}",
        "message": (
            "模拟询盘已在本地记录，未发送消息。"
            if body["lang"] == "zh" else "Demo inquiry saved locally. No message was sent."
        ),
    }


def _get(db, industry, lead_id):
    _integer(lead_id, 1, 2**63 - 1, "询盘编号")
    row = _rows(db, _JOIN + " WHERE l.industry=? AND l.id=?", (industry, lead_id)).fetchone()
    if row is None:
        raise ValueError("当前行业没有这条询盘")
    return row


def _move(db, industry, lead_id, action, now):
    lead = _get(db, industry, lead_id)
    old = lead["stage"]
    choice(action, TRANSITIONS[old], "当前阶段的操作")
    stage = TRANSITIONS[old][action]
    update = db.execute(
        "UPDATE h_leads SET stage=?, updated_at=? WHERE id=? AND industry=? AND stage=?",
        (stage, _iso(now), lead_id, industry, old),
    )
    if update.rowcount != 1:
        raise ValueError("阶段已变化，请刷新后重试")
    _schedule(db, lead_id, old, action, now)


def _lead_view(row, stamp):
    fields = (
        "id", "industry", "lang", "market", "topic", "quantity", "channel", "stage", "priority",
        "role", "unit", "product", "task", "draft", "doc_id", "due_at", "created_at", "updated_at", "version",
    )
    lead = {key: row[key] for key in fields}
    lead["customer"] = f"C{row['id']:06d}"
    lead["receipt"] = f"R{row['id']:06d}"
    lead["stage_label"] = STAGES[row["stage"]]
    lead["overdue"] = row["due_at"] is not None and row["due_at"] <= stamp
    lead["seed"] = bool(row["seed"])
    for field in ("market", "topic", "channel"):
        lead[f"{field}_label"] = SHARED[f"{field}s"][row[field]]["zh"]
    lead["actions"] = [{"id": key, "label": ACTIONS[key]} for key in TRANSITIONS[row["stage"]]]
    return lead


def _metrics(db, industry, stamp):
    counts = {key: 0 for key in STAGES}
    markets = dict.fromkeys(SHARED["markets"], 0)
    channels = dict.fromkeys(SHARED["channels"], 0)
    overdue = pending = 0
    rows = _rows(db, """
        SELECT l.stage, l.market, l.channel, COUNT(*) AS n, COUNT(e.due_at) AS pending,
               SUM(CASE WHEN e.due_at <= ? THEN 1 ELSE 0 END) AS overdue
        FROM h_leads l JOIN h_events e ON l.id=e.lead_id AND l.stage=e.to_stage
        WHERE l.industry=? GROUP BY l.stage, l.market, l.channel
    """, (stamp, industry))
    for row in rows:
        counts[row["stage"]] += row["n"]
        markets[row["market"]] += row["n"]
        channels[row["channel"]] += row["n"]
        pending += row["pending"]
        overdue += row["overdue"]
    total = sum(counts.values())
    won, lost = counts["won"], counts["lost"]
    return {
        "leads": total, "open": total - won - lost, "won": won, "lost": lost,
        "pending": pending, "overdue": overdue,
        "conversion": round(100 * won / total, 1) if total else 0.0,
        "by_market": markets, "by_channel": channels, "by_stage": counts,
    }


def queue(db, profile, body):
    industry = profile["id"]
    stamp = _iso(_utc())
    limit = _integer(body.get("limit", 30), 1, 100, "每页条数")
    offset = _integer(body.get("offset", 0), 0, 2**63 - 1, "起始位置")
    metrics = _metrics(db, industry, stamp)
    ref = body.get("record", "")
    if not isinstance(ref, str) or (ref and not re.fullmatch("[rRcC]?[0-9]{1,11}", ref)):
        raise ValueError("输入回执号、客户编号或相应的数字部分")
    if ref:
        number = int(ref.lstrip("rRcC"))
        rows = _rows(db, _JOIN + " WHERE l.industry=? AND l.id=?", (industry, number))
    else:
        rows = _rows(db, _JOIN + """
            WHERE l.industry=? ORDER BY e.due_at IS NULL, e.due_at, l.id DESC LIMIT ? OFFSET ?
        """, (industry, limit, offset))
    policy = profile["policy"]
    return {
        "leads": [_lead_view(row, stamp) for row in rows],
        "limit": limit, "offset": offset, "metrics": metrics,
        "workflow": {
            "name": "询盘分派与跟进",
            "summary": (
                f"{policy['role']}接单。数量达到 {policy['priority_qty']} {profile['unit']['zh']}时"
                f"优先处理，每步 {policy['priority_hours']} 小时，常规每步 {policy['standard_hours']} 小时。"
                "只生成本地草稿。"
            ),
            "steps": ["同意后建档", "按数量分派", "生成跟进草稿", "人工核价", "结果归档"],
            "pending": metrics["pending"], "overdue": metrics["overdue"],
        },
    }


def advance(db, profile, body):
    industry = profile["id"]
    now = _utc()
    lead_id = body.get("lead_id")
    _move(db, industry, lead_id, body.get("action"), now)
    return {
        "lead": _lead_view(_get(db, industry, lead_id), _iso(now)),
        "metrics": _metrics(db, industry, _iso(now)),
    }


def history(db, profile, body):
    row = _get(db, profile["id"], body.get("lead_id"))
    events = _rows(db, """
        SELECT from_stage, to_stage, action, at, actor, task, due_at, draft, doc_id, version
        FROM h_events WHERE lead_id=? ORDER BY id
    """, (row["id"],))
    return {"lead": _lead_view(row, _iso(_utc())), "events": [dict(event) for event in events]}


def init(db):
    for statement in _SCHEMA:
        db.execute(statement)
    now = _utc()
    for profile in PROFILES.values():
        key = profile["id"]
        if db.execute("INSERT OR IGNORE INTO h_meta(name) VALUES (?)", ("seed-v1-" + key,)).rowcount == 0:
            continue
        threshold = profile["policy"]["priority_qty"]
        examples = (
            ("zh", "APAC", "quote", "event", threshold, 6, ("follow", "quote", "win")),
            ("en", "NA", "custom", "referral", max(1, threshold // 2), 4, ("follow",)),
            ("zh", "EU", "sample", "site", threshold, 0, ()),
        )
        for lang, market, topic, channel, amount, days, actions in examples:
            when = now - timedelta(days=days)
            lead_id = _register(db, profile, {
                "lang": lang, "market": market, "topic": topic, "channel": channel,
                "quantity": amount, "consent": True,
            }, when, seed=True)
            for action in actions:
                when += timedelta(hours=1)
                _move(db, key, lead_id, action, when)
