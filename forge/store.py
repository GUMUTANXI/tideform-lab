"""表名均以 f_ 开头。调用者提供启用外键与 sqlite3.Row 的连接并管理事务。"""

import json

from . import catalog
from ._common import choose, decimal, dumps, fields, number, phrase, utc
from .constraints import validate


_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS f_catalog (
        singleton INTEGER PRIMARY KEY CHECK(singleton=1),
        revision INTEGER NOT NULL CHECK(revision>=1),
        baseline TEXT NOT NULL,
        config TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS f_edits (
        revision INTEGER PRIMARY KEY,
        target TEXT NOT NULL CHECK(target IN ('rule','machine')),
        parameter_id TEXT NOT NULL,
        old_value TEXT NOT NULL,
        new_value TEXT NOT NULL,
        note TEXT NOT NULL,
        at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS f_assessments (
        n INTEGER PRIMARY KEY,
        snapshot TEXT NOT NULL,
        review_status TEXT NOT NULL CHECK(review_status IN ('pending','approved','rejected','blocked')),
        reviewer TEXT NOT NULL DEFAULT '',
        review_note TEXT NOT NULL DEFAULT '',
        reviewed_at TEXT NOT NULL DEFAULT ''
    )""",
    """CREATE TABLE IF NOT EXISTS f_orders (
        n INTEGER PRIMARY KEY,
        assessment_n INTEGER NOT NULL REFERENCES f_assessments(n),
        mode TEXT NOT NULL CHECK(mode IN ('custom','presale','limited')),
        quote TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN (
            'presale','placed','ready','producing','qc_failed','qc_passed',
            'shipped','settled','disputed','refunded'
        )),
        resume_status TEXT,
        sheet TEXT,
        dispatch TEXT,
        tracking_code TEXT,
        due_date TEXT NOT NULL,
        CHECK((status='disputed')=(resume_status IS NOT NULL)),
        CHECK(dispatch IS NULL OR sheet IS NOT NULL)
    )""",
    "CREATE INDEX IF NOT EXISTS f_campaign ON f_orders(assessment_n,mode,status)",
    """CREATE TABLE IF NOT EXISTS f_releases (
        assessment_n INTEGER PRIMARY KEY REFERENCES f_assessments(n),
        quantity INTEGER NOT NULL CHECK(quantity>=2),
        at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS f_editions (
        order_n INTEGER PRIMARY KEY REFERENCES f_orders(n),
        design_id TEXT NOT NULL,
        number INTEGER NOT NULL,
        total INTEGER NOT NULL CHECK(total>0 AND number BETWEEN 1 AND total),
        code TEXT NOT NULL UNIQUE,
        issued_at TEXT,
        revoked_at TEXT,
        UNIQUE(design_id,number)
    )""",
    """CREATE TABLE IF NOT EXISTS f_events (
        n INTEGER PRIMARY KEY,
        order_n INTEGER NOT NULL REFERENCES f_orders(n),
        at TEXT NOT NULL,
        op TEXT NOT NULL,
        label TEXT NOT NULL,
        note TEXT NOT NULL,
        status TEXT NOT NULL,
        details TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS f_timeline ON f_events(order_n,n)",
    """CREATE TABLE IF NOT EXISTS f_ledger (
        n INTEGER PRIMARY KEY,
        order_n INTEGER NOT NULL REFERENCES f_orders(n),
        at TEXT NOT NULL,
        code TEXT NOT NULL CHECK(code IN ('payment','share','refund','reversal')),
        label TEXT NOT NULL,
        party TEXT NOT NULL,
        amount_cents INTEGER NOT NULL CHECK(typeof(amount_cents)='integer'),
        CHECK(
            (code IN ('payment','reversal') AND amount_cents>=0)
            OR (code IN ('refund','share') AND amount_cents<=0)
        ),
        UNIQUE(order_n,code,party)
    )""",
    """CREATE TABLE IF NOT EXISTS f_requests (
        request_id TEXT PRIMARY KEY,
        payload TEXT NOT NULL,
        order_n INTEGER NOT NULL REFERENCES f_orders(n)
    )""",
)


def init(db):
    # 不使用 executescript，以免隐式提交外层工作。
    for sql in _SCHEMA:
        db.execute(sql)
    if db.execute("SELECT 1 FROM f_catalog WHERE singleton=1").fetchone() is None:
        cfg = catalog.load()
        validate(cfg)
        snapshot = dumps(cfg)
        db.execute(
            "INSERT OR IGNORE INTO f_catalog(singleton,revision,baseline,config) VALUES(1,1,?,?)",
            (snapshot, snapshot),
        )


def settings(db, *, baseline=False):
    row = db.execute("SELECT revision,config,baseline FROM f_catalog WHERE singleton=1").fetchone()
    if row is None:
        raise ValueError("请先初始化工艺配置")
    cfg = json.loads(row["baseline" if baseline else "config"])
    cfg["revision"] = 1 if baseline else row["revision"]
    return cfg


def edit(db, cfg, body):
    fields(body, ("target", "id", "value", "revision", "note"))
    target = choose(body["target"], ("rule", "machine"), "维护对象")
    if type(body["revision"]) is not int or body["revision"] != cfg["revision"]:
        raise ValueError("配置版本已变化，请刷新后重新核对")
    options = {item["id"]: item for item in cfg[target + "s"]}
    key = choose(body["id"], options, "参数编号")
    note = phrase(body["note"], "调整依据", 250)
    new = number(decimal(body["value"]))
    old = options[key]["value"]
    if new == old:
        raise ValueError("阈值未发生变化")
    options[key]["value"] = new
    validate(cfg)
    revision = cfg.pop("revision") + 1
    cursor = db.execute(
        "UPDATE f_catalog SET revision=?,config=? WHERE singleton=1 AND revision=?",
        (revision, dumps(cfg), revision - 1),
    )
    if cursor.rowcount != 1:
        raise ValueError("配置版本已变化，请刷新后重新核对")
    db.execute(
        """INSERT INTO f_edits(revision,target,parameter_id,old_value,new_value,note,at)
           VALUES(?,?,?,?,?,?,?)""",
        (revision, target, key, dumps(old), dumps(new), note, utc()),
    )
    return {"revision": revision, "parameter": options[key]}


def changes(db):
    return [
        {
            "revision": row["revision"], "target": row["target"], "id": row["parameter_id"],
            "old_value": json.loads(row["old_value"]), "new_value": json.loads(row["new_value"]),
            "note": row["note"], "at": row["at"],
        }
        for row in db.execute("SELECT * FROM f_edits ORDER BY revision DESC")
    ]
