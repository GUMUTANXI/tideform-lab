"""潮作工艺与模拟交易。design_ref 仅供本地服务核验设计授权。"""

import json

from . import assessments, constraints, orders, store
from ._common import atomic, choose, fields, identifier, sequence, snapshot
from .store import init

__all__ = ("init", "run", "design_ref")


def design_ref(db, *, assessment_id=None, order_id=None):
    """从不可变评估快照读取设计来源。仅做主键查找，不替调用方判断授权。"""
    if (assessment_id is None) == (order_id is None):
        raise ValueError("请仅提供评估编号或订单编号之一")
    if order_id is not None:
        row = db.execute(
            """SELECT a.n,a.snapshot FROM f_orders o
               JOIN f_assessments a ON a.n=o.assessment_n WHERE o.n=?""",
            (sequence("O", order_id),),
        ).fetchone()
    else:
        row = db.execute(
            "SELECT n,snapshot FROM f_assessments WHERE n=?", (sequence("A", assessment_id),),
        ).fetchone()
    if row is None:
        raise ValueError("找不到对应的工艺记录")
    record = json.loads(row["snapshot"])
    return {
        "design_id": record["design_id"], "design_title": record["design_title"],
        "kind": record["kind"], "assessment_id": identifier("A", row["n"]), "order_id": order_id,
    }


def _overview(db, cfg):
    records = assessments.all_records(db, cfg)
    transactions = orders.all_records(db, records)
    stats = {
        key: sum(order[key] for order in transactions)
        for key in ("paid_cents", "refunded_cents", "settled_cents", "escrow_cents")
    }
    stats["orders"] = len(transactions)
    stats["pending_review"] = sum(item["review_status"] == "pending" for item in records)
    cfg.pop("experience")
    return {
        **cfg, "assessments": records, "orders": transactions,
        "stats": stats, "changes": store.changes(db), "refund_policy": orders.REFUND_POLICY,
    }


def run(db, action, body):
    choose(action, ("overview", "benchmark", "assess", "review", "edit", "order", "step"), "工艺操作")
    if action in ("overview", "benchmark"):
        fields(body)
        if action == "benchmark":
            return constraints.benchmark(store.settings(db, baseline=True))
        with snapshot(db):
            return _overview(db, store.settings(db))
    with atomic(db):
        cfg = store.settings(db)
        if action == "assess":
            return assessments.assess(db, cfg, body)
        if action == "review":
            return assessments.review(db, cfg, body)
        if action == "edit":
            return store.edit(db, cfg, body)
        return orders.apply(db, cfg, action, body)
