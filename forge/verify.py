"""在独立内存库重放三类订单并输出不含系统时钟的验收记录。"""

from contextlib import closing
from itertools import count
import json
import sqlite3

from . import init, run


def _exercise(db):
    ids = count(1)

    def call(action, **body):
        if action in {"order", "step"} and "request_id" not in body:
            body["request_id"] = f"verify-{next(ids)}"
        return run(db, action, body)

    def assess(sample, params):
        return call(
            "assess", design_id=f"DEMO-{sample['id']}", design_title=sample["title"],
            kind=sample["kind"], factory_id=sample["factory_id"], params=params,
        )["assessment"]

    def approve(assessment):
        call(
            "review", assessment_id=assessment["id"], decision="approve",
            reviewer="复核岗甲", note="已核对尺寸与设备余量",
        )

    def steps(order, *ops):
        for op in ops:
            order = call("step", order_id=order["id"], op=op, note="模拟验收记录")["order"]
        return order

    benchmark = call("benchmark")
    samples = {row["id"]: row for row in benchmark["rows"]}
    positive = sum(row["expected"] == "pass" for row in benchmark["rows"])
    original = samples["GJ03"]
    first = assess(original, original["params"])
    repaired = assess(original, first["suggested_params"])
    custom = {
        "assessment_id": repaired["id"], "mode": "custom", "note": "保留花瓣留白",
        "request_id": "one-custom-order",
    }
    placed = call("order", **custom)["order"]
    retried = call("order", **custom)
    sheet = steps(placed, "sheet")
    blocked = not any(a["id"] == "dispatch" for a in sheet["actions"])
    approve(repaired)
    settled = steps(sheet, "dispatch", "qc_fail", "rework", "qc_pass", "ship", "settle")
    refunded = steps(settled, "dispute", "refund")

    wood = samples["GW01"]
    assessed = assess(wood, wood["params"])
    approve(assessed)
    preorder = {"assessment_id": assessed["id"], "mode": "presale"}
    call("order", **preorder)
    group = steps(call("order", **preorder)["order"], "release")

    reserved = call("order", assessment_id=repaired["id"], mode="limited")["order"]
    edition = steps(reserved, "sheet", "dispatch", "qc_pass", "ship", "settle")["edition"]
    stats = call("overview")["stats"]
    balanced = stats["paid_cents"] == sum(
        stats[key] for key in ("settled_cents", "refunded_cents", "escrow_cents")
    )
    return {
        "工艺基准": {
            "总样本": benchmark["total"], "一致": benchmark["passed"],
            "可做": positive, "需调整": benchmark["total"] - positive,
        },
        "修复示例": {
            "样例": original["id"], "阻断项": [c["id"] for c in first["issues"]],
            "原爪厚毫米": first["params"]["prong_mm"], "建议爪厚毫米": repaired["params"]["prong_mm"],
            "复测": repaired["result"],
        },
        "定制": {
            "识别重复提交": retried["replayed"], "复核前禁止派单": blocked,
            "结算前后步骤": [event["op"] for event in refunded["events"]],
            "分成金额分": [p["amount_cents"] for p in settled["splits"]],
            "退款后净分成分": refunded["settled_cents"], "退款金额分": refunded["refunded_cents"],
        },
        "预售": {"成团件数": group["presale"]["count"], "状态": group["status_label"]},
        "联名": {"编号": edition["number"], "总量": edition["total"], "状态": edition["status"]},
        "模拟台账": {
            "订单数": stats["orders"], "收款分": stats["paid_cents"], "分成分": stats["settled_cents"],
            "退款分": stats["refunded_cents"], "托管分": stats["escrow_cents"], "平衡": balanced,
        },
    }


def report():
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            init(db)
            return _exercise(db)


if __name__ == "__main__":
    result = report()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["工艺基准"]["总样本"] != result["工艺基准"]["一致"] or not result["模拟台账"]["平衡"]:
        raise SystemExit("请核对工艺基准或模拟台账")
