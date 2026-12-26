"""模拟 C2M 订单、工艺单、质检、收藏编号及资金托管流水。"""

from datetime import datetime, timedelta
import json
import re

from . import assessments
from ._common import choose, dumps, fields, identifier, phrase, sequence, utc
from .constraints import factory_for


_PRESALE_TARGET = 2
_EDITION_LIMIT = 12
REFUND_POLICY = "派单前可说明原因申请全额退款。派单后须先发起争议，处理期间暂停流转，可恢复原状态或全额退回。已结算的分成逐笔冲回。"
_STATUS = {
    "presale": "预售中", "placed": "待开工艺单", "ready": "待派单",
    "producing": "生产中", "qc_failed": "待返工", "qc_passed": "待发货",
    "shipped": "已发货", "settled": "已结算", "disputed": "争议处理中", "refunded": "已退款",
}
_LABEL = {
    "order": "下单并模拟托管", "release": "确认成团", "sheet": "生成工艺单",
    "dispatch": "工厂派单", "qc_pass": "质检通过", "qc_fail": "质检不合格",
    "rework": "安排返工", "ship": "模拟发货", "settle": "结算分成",
    "dispute": "发起争议", "refund": "全额退款", "resume": "解决并恢复",
}
_NOTE_REQUIRED = {"qc_fail", "rework", "dispute", "refund", "resume"}
_FORWARD = {
    "presale": ("release",), "placed": ("sheet",), "ready": ("dispatch",),
    "producing": ("qc_pass", "qc_fail"), "qc_failed": ("rework",),
    "qc_passed": ("ship",), "shipped": ("settle",), "settled": (),
    "disputed": ("resume", "refund"), "refunded": (),
}
_PRE_PRODUCTION = {"presale", "placed", "ready"}


def split_cents(amount, shares):
    """最大余数法，余数相同时按配置顺序补齐尾分。"""
    if type(amount) is not int or amount <= 0:
        raise ValueError("结算金额应为正整数分")
    if not isinstance(shares, (list, tuple)) or not shares or any(
        type(item) is not dict or type(item.get("bps")) is not int or item["bps"] <= 0
        or not isinstance(item.get("party"), str) or not item["party"].strip()
        for item in shares
    ):
        raise ValueError("分成对象或比例无效")
    if sum(item["bps"] for item in shares) != 10000:
        raise ValueError("分成比例合计须为一万基点")
    if len({item["party"] for item in shares}) != len(shares):
        raise ValueError("分成对象不能重复")
    parts = []
    remainders = []
    for item in shares:
        base, remainder = divmod(amount * item["bps"], 10000)
        parts.append({**item, "amount_cents": base, "rounding_cents": 0})
        remainders.append(remainder)
    extra = amount - sum(item["amount_cents"] for item in parts)
    for i in sorted(range(len(parts)), key=lambda i: -remainders[i])[:extra]:
        parts[i]["amount_cents"] += 1
        parts[i]["rounding_cents"] = 1
    return parts


def _campaign(db, assessment_n):
    release = db.execute("SELECT * FROM f_releases WHERE assessment_n=?", (assessment_n,)).fetchone()
    if release:
        return {
            "count": release["quantity"], "target": _PRESALE_TARGET,
            "opened": True, "released_at": release["at"], "disputes": 0,
        }
    counts = db.execute(
        """SELECT count(*) AS qty, count(CASE WHEN status='disputed' THEN 1 END) AS disputes
           FROM f_orders WHERE assessment_n=? AND mode='presale' AND status!='refunded'""",
        (assessment_n,),
    ).fetchone()
    return {
        "count": counts["qty"] - counts["disputes"], "target": _PRESALE_TARGET,
        "opened": False, "released_at": "", "disputes": counts["disputes"],
    }


def _available(status, assessment, presale):
    """界面按钮和后端迁移校验共用同一入口。"""
    hold = ""
    if status in _PRE_PRODUCTION:
        hold = assessment["hold_reason"]
        if not hold and status == "ready" and assessment["review_status"] != "approved":
            hold = "须由工艺师复核通过后派单"
        if not hold and status == "presale":
            if presale["disputes"]:
                hold = "成团前须先处理本批争议"
            elif presale["count"] < presale["target"]:
                hold = f"预售尚差 {presale['target'] - presale['count']} 件成团"
    allowed = [] if hold else list(_FORWARD[status])
    if status not in {"disputed", "refunded"}:
        allowed.append("dispute")
    if status in _PRE_PRODUCTION:
        allowed.append("refund")
    return [
        {"id": op, "label": _LABEL[op], "note_required": op in _NOTE_REQUIRED}
        for op in allowed
    ], hold


def _edition(db, order, quote):
    row = db.execute("SELECT * FROM f_editions WHERE order_n=?", (order["n"],)).fetchone()
    if not row:
        return None
    archive = None
    if row["issued_at"]:
        # 只使用下单、开单与派单时留存的内容，不从现行规则反推历史证书。
        archive = {
            "code": row["code"], "issued_at": row["issued_at"], "revoked_at": row["revoked_at"],
            "number": row["number"], "total": row["total"],
            "design_id": quote["design_id"], "design_title": quote["design_title"],
            "order_id": identifier("O", order["n"]), "assessment_id": quote["assessment_id"],
            "sheet_id": json.loads(order["sheet"])["id"], "factory_name": quote["factory_name"],
            "creator_role": quote["splits"][1]["party"], "quality": quote["quality"],
            "reviewer": json.loads(order["dispatch"])["reviewer"], "simulated": True,
        }
    return {
        "number": row["number"], "total": row["total"], "code": row["code"],
        "status": "已注销" if row["revoked_at"] else ("已归档" if row["issued_at"] else "已锁号"),
        "issued_at": row["issued_at"], "revoked_at": row["revoked_at"], "archive": archive,
    }


def _view(db, row, assessment):
    n, status, mode = row["n"], row["status"], row["mode"]
    quote = json.loads(row["quote"])
    presale = _campaign(db, row["assessment_n"]) if mode == "presale" else None
    actions, hold = _available(status, assessment, presale)
    events = []
    for event in db.execute(
        "SELECT at,op,label,note,status,details FROM f_events WHERE order_n=? ORDER BY n", (n,)
    ):
        events.append({**dict(event), "details": json.loads(event["details"])})
    ledger = [
        dict(item) for item in db.execute(
            """SELECT at,code,label,party,amount_cents FROM f_ledger
               WHERE order_n=? ORDER BY n""", (n,)
        )
    ]
    totals = {
        code: sum(item["amount_cents"] for item in ledger if item["code"] == code)
        for code in ("payment", "refund", "share", "reversal")
    }
    return {
        **quote, "id": identifier("O", n), "status": status, "status_label": _STATUS[status],
        "review_status": assessment["review_status"], "hold_reason": hold,
        "resume_status": row["resume_status"], "due_date": row["due_date"],
        "edition": _edition(db, row, quote) if mode == "limited" else None, "presale": presale,
        "sheet": json.loads(row["sheet"]) if row["sheet"] else None,
        "dispatch": json.loads(row["dispatch"]) if row["dispatch"] else None,
        "tracking_code": row["tracking_code"] or "",
        "actions": actions, "events": events, "ledger": ledger,
        "paid_cents": totals["payment"], "refunded_cents": -totals["refund"],
        "settled_cents": -totals["share"] - totals["reversal"],
        "escrow_cents": sum(totals.values()),
    }


def all_records(db, records):
    by_id = {a["id"]: a for a in records}
    return [
        _view(db, row, by_id[identifier("A", row["assessment_n"])])
        for row in db.execute("SELECT * FROM f_orders ORDER BY n DESC")
    ]


def _record(db, n, op, status, note, at, details):
    db.execute(
        """INSERT INTO f_events(order_n,at,op,label,note,status,details)
           VALUES (?,?,?,?,?,?,?)""",
        (n, at, op, _LABEL[op], note, status, dumps(details)),
    )


def _post(db, n, at, code, party, amount):
    labels = {
        "payment": "模拟托管收款", "share": "分成支出",
        "refund": "退回委托方", "reversal": "撤回已结分成",
    }
    db.execute(
        """INSERT INTO f_ledger(order_n,at,code,label,party,amount_cents)
           VALUES (?,?,?,?,?,?)""",
        (n, at, code, labels[code], party, amount),
    )


def _deadline(at, lead_days):
    return (datetime.fromisoformat(at).date() + timedelta(days=lead_days)).isoformat()


def _place(db, cfg, body, note, at):
    assessment = assessments.get(db, cfg, body["assessment_id"])
    if not assessment["orderable"]:
        raise ValueError(assessment["hold_reason"])
    assessment_n = sequence("A", assessment["id"])
    modes = {item["id"]: item for item in cfg["modes"]}
    mode = choose(body["mode"], modes, "订单模式")
    if mode == "presale" and _campaign(db, assessment_n)["opened"]:
        raise ValueError("该批已成团，请为新一批创建工艺评估")
    if mode == "limited":
        count = db.execute(
            "SELECT count(*) FROM f_editions WHERE design_id=?", (assessment["design_id"],)
        ).fetchone()[0]
        if count >= _EDITION_LIMIT:
            raise ValueError("该设计的限量编号已用完")
    product = cfg["kinds"][assessment["kind"]]
    factory = factory_for(cfg, assessment["kind"], assessment["factory_id"])
    amount = product["prices"][mode]
    status = "presale" if mode == "presale" else "placed"
    lead = factory["lead_days"]
    quote = {
        "assessment_id": assessment["id"], "design_id": assessment["design_id"],
        "design_title": assessment["design_title"], "kind": assessment["kind"],
        "factory_id": factory["id"], "factory_name": factory["name"],
        "lead_days": lead, "note": note, "mode": mode, "mode_label": modes[mode]["label"],
        "amount_cents": amount, "splits": split_cents(amount, modes[mode]["shares"]),
        "quality": product["quality"], "created_at": at, "revision": assessment["revision"],
        "refund_policy": REFUND_POLICY,
    }
    due_date = _deadline(at, lead)
    cursor = db.execute(
        """INSERT INTO f_orders(assessment_n,mode,quote,status,due_date)
           VALUES(?,?,?,?,?)""",
        (assessment_n, mode, dumps(quote), status, due_date),
    )
    n = cursor.lastrowid
    details = {"amount_cents": amount, "due_date": due_date, "provisional": mode == "presale"}
    if mode == "limited":
        serial = count + 1
        code = f"TF-{identifier('C', n)}-{serial:02d}"
        db.execute(
            """INSERT INTO f_editions(order_n,design_id,number,total,code)
               VALUES(?,?,?,?,?)""",
            (n, assessment["design_id"], serial, _EDITION_LIMIT, code),
        )
        details["edition_code"] = code
    _post(db, n, at, "payment", "委托方", amount)
    _record(db, n, "order", status, note, at, details)
    return n


def _release(db, row, presale, note, at):
    """一笔确认覆盖同一评估内全部未退款的预售单。"""
    assessment_n = row["assessment_n"]
    pending = db.execute(
        """SELECT n,quote FROM f_orders
           WHERE assessment_n=? AND mode='presale' AND status='presale' ORDER BY n""",
        (assessment_n,),
    ).fetchall()
    if len(pending) != presale["count"] or len(pending) < _PRESALE_TARGET:
        raise ValueError("预售数量有变化，请刷新核对")
    db.execute(
        "INSERT INTO f_releases(assessment_n,quantity,at) VALUES(?,?,?)",
        (assessment_n, len(pending), at),
    )
    for item in pending:
        due_date = _deadline(at, json.loads(item["quote"])["lead_days"])
        db.execute(
            "UPDATE f_orders SET status='placed', due_date=? WHERE n=?",
            (due_date, item["n"]),
        )
        _record(db, item["n"], "release", "placed", note, at, {
            "quantity": len(pending), "due_date": due_date,
        })


def _sheet(order, assessment, at):
    process_order = {
        "jewelry": ("铸造", "錾刻", "镶嵌"),
        "wood": ("榫卯", "雕刻", "表面处理"),
    }[order["kind"]]
    operations = []
    sequence_of_work = dict.fromkeys([*process_order, *(c["process"] for c in assessment["checks"])])
    for process in sequence_of_work:
        operands = [
            {k: check[k] for k in ("id", "source", "device", "label", "actual", "op", "limit", "unit")}
            for check in assessment["checks"] if check["process"] == process
        ]
        if operands:
            operations.append({"process": process, "criteria": operands})
    return {
        "id": identifier("S", sequence("O", order["id"])), "created_at": at,
        "order_id": order["id"], "assessment_id": assessment["id"], "revision": assessment["revision"],
        "design_id": order["design_id"], "design_title": order["design_title"],
        "kind": order["kind"], "params": assessment["params"], "factory_id": order["factory_id"],
        "factory_name": order["factory_name"], "operations": operations, "note": order["note"],
        "quality": order["quality"], "due_date": order["due_date"],
        "edition_code": order["edition"]["code"] if order["edition"] else "",
    }


def _order_and_assessment(db, cfg, n):
    row = db.execute("SELECT * FROM f_orders WHERE n=?", (n,)).fetchone()
    if row is None:
        raise ValueError("找不到该订单")
    assessment = assessments.get(db, cfg, identifier("A", row["assessment_n"]))
    return row, assessment, _view(db, row, assessment)


def _step(db, cfg, body, note, at):
    n = sequence("O", body["order_id"])
    row, assessment, order = _order_and_assessment(db, cfg, n)
    op = choose(body["op"], _LABEL, "订单操作")
    if op not in {a["id"] for a in order["actions"]}:
        raise ValueError(order["hold_reason"] or "当前订单状态不允许该操作")
    if op in _NOTE_REQUIRED and not note:
        raise ValueError("请填写操作说明")
    if op == "release":
        _release(db, row, order["presale"], note, at)
        return n

    state = {
        "sheet": "ready", "dispatch": "producing", "qc_pass": "qc_passed",
        "qc_fail": "qc_failed", "rework": "producing", "ship": "shipped",
        "settle": "settled", "dispute": "disputed", "refund": "refunded",
        "resume": row["resume_status"],
    }[op]
    resume = row["status"] if op == "dispute" else None
    details = {}
    if op == "sheet":
        document = _sheet(order, assessment, at)
        db.execute("UPDATE f_orders SET sheet=? WHERE n=?", (dumps(document), n))
        details = {"sheet_id": document["id"], "revision": document["revision"]}
    elif op == "dispatch":
        if not row["sheet"] or assessment["review_status"] != "approved":
            raise ValueError("派单前须完成工艺单和复核")
        details = {
            "id": identifier("P", n), "sheet_id": order["sheet"]["id"],
            "factory_id": order["factory_id"], "factory_name": order["factory_name"],
            "reviewer": assessment["reviewer"], "reviewed_at": assessment["reviewed_at"],
            "review_note": assessment["review_note"], "checked_revision": cfg["revision"],
            "dispatched_at": at,
        }
        db.execute("UPDATE f_orders SET dispatch=? WHERE n=?", (dumps(details), n))
    elif op in {"qc_pass", "qc_fail"}:
        details = {"quality": order["quality"], "all_passed": op == "qc_pass"}
    elif op == "ship":
        tracking = "TF-" + identifier("T", n)
        db.execute("UPDATE f_orders SET tracking_code=? WHERE n=?", (tracking, n))
        db.execute("UPDATE f_editions SET issued_at=? WHERE order_n=?", (at, n))
        details = {"tracking_code": tracking}
        if order["edition"]:
            details["edition_code"] = order["edition"]["code"]
    elif op == "settle":
        for split in order["splits"]:
            _post(db, n, at, "share", split["party"], -split["amount_cents"])
        details = {"amount_cents": order["amount_cents"], "splits": order["splits"]}
    elif op == "refund":
        if order["settled_cents"]:
            for split in order["splits"]:
                _post(db, n, at, "reversal", split["party"], split["amount_cents"])
        _post(db, n, at, "refund", "委托方", -order["amount_cents"])
        db.execute("UPDATE f_editions SET revoked_at=? WHERE order_n=?", (at, n))
        details = {"amount_cents": order["amount_cents"], "reversed_cents": order["settled_cents"]}
    elif op == "dispute":
        details = {"paused_status": resume}
    elif op == "resume":
        details = {"restored_status": state}

    db.execute(
        "UPDATE f_orders SET status=?,resume_status=? WHERE n=?",
        (state, resume, n),
    )
    _record(db, n, op, state, note, at, details)
    return n


def _balanced(order):
    """资金恒等式与状态都要成立，失败时由外层保存点回滚。"""
    amount = order["amount_cents"]
    effective = order["resume_status"] or order["status"]
    net_refund = amount if effective == "refunded" else 0
    net_settlement = amount if effective == "settled" else 0
    if (
        order["paid_cents"] != amount or order["settled_cents"] != net_settlement
        or order["refunded_cents"] != net_refund
        or order["escrow_cents"] != amount - net_refund - net_settlement
    ):
        raise ValueError("模拟台账未平衡，操作已撤回")


def apply(db, cfg, action, body):
    required = ("assessment_id", "mode") if action == "order" else ("order_id", "op")
    fields(body, (*required, "request_id"), ("note",))
    request_id = body["request_id"]
    if type(request_id) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,95}", request_id):
        raise ValueError("请提供有效的唯一提交编号")
    custom = action == "order" and body.get("mode") == "custom"
    note = phrase(body.get("note", ""), "定制说明" if custom else "操作说明", 500, required=custom)
    if any(type(body[key]) is not str or len(body[key]) > 50 for key in required):
        raise ValueError("请核对订单参数")
    payload = dumps([action, *(body[key] for key in required), note])
    prior = db.execute("SELECT * FROM f_requests WHERE request_id=?", (request_id,)).fetchone()
    if prior:
        if prior["payload"] != payload:
            raise ValueError("提交编号已用于其他内容，请核对原单")
        n = prior["order_n"]
    else:
        at = utc()
        if action == "order":
            n = _place(db, cfg, body, note, at)
        else:
            n = _step(db, cfg, body, note, at)
        db.execute(
            "INSERT INTO f_requests(request_id,payload,order_n) VALUES(?,?,?)",
            (request_id, payload, n),
        )
    _, _, result = _order_and_assessment(db, cfg, n)
    _balanced(result)
    return {"order": result, "replayed": prior is not None}
