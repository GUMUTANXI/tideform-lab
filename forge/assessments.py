"""初判快照与一次性工艺复核。复核不改写原始输入或判据。"""

import json

from ._common import choose, dumps, fields, identifier, phrase, sequence, utc
from .constraints import evaluate


def _view(row, cfg):
    assessment = json.loads(row["snapshot"])
    assessment.update(
        id=identifier("A", row["n"]),
        review_status=row["review_status"], reviewer=row["reviewer"],
        review_note=row["review_note"], reviewed_at=row["reviewed_at"],
        current_revision=cfg["revision"],
    )
    hold = ""
    if assessment["result"] == "fail":
        hold = "工艺初判未通过，请调整后重新评估"
    elif row["review_status"] == "rejected":
        hold = "工艺师已退回，请修改设计并重新评估"
    elif assessment["revision"] != cfg["revision"]:
        current = evaluate(cfg, assessment["kind"], assessment["factory_id"], assessment["params"])
        if current["result"] == "fail":
            hold = "现行阈值已不满足，请重新评估"
    assessment.update(hold_reason=hold, orderable=not hold)
    return assessment


def get(db, cfg, assessment_id):
    n = sequence("A", assessment_id)
    row = db.execute("SELECT * FROM f_assessments WHERE n=?", (n,)).fetchone()
    if not row:
        raise ValueError("找不到该工艺评估")
    return _view(row, cfg)


def all_records(db, cfg):
    rows = db.execute("SELECT * FROM f_assessments ORDER BY n DESC")
    return [_view(row, cfg) for row in rows]


def assess(db, cfg, body):
    fields(body, ("design_id", "design_title", "kind", "factory_id", "params"))
    design_id = phrase(body["design_id"], "设计编号", 128)
    title = phrase(body["design_title"], "设计名称", 120)
    snapshot = evaluate(cfg, body["kind"], body["factory_id"], body["params"])
    snapshot.update(
        design_id=design_id, design_title=title, revision=cfg["revision"], created_at=utc(),
    )
    status = "pending" if snapshot["result"] == "pass" else "blocked"
    cursor = db.execute(
        "INSERT INTO f_assessments(snapshot,review_status) VALUES(?,?)",
        (dumps(snapshot), status),
    )
    return {"assessment": get(db, cfg, identifier("A", cursor.lastrowid))}


def review(db, cfg, body):
    fields(body, ("assessment_id", "decision", "reviewer", "note"))
    decision = choose(body["decision"], ("approve", "reject"), "复核结论")
    reviewer = phrase(body["reviewer"], "工艺师代号", 40)
    note = phrase(body["note"], "复核意见", 500)
    record = get(db, cfg, body["assessment_id"])
    if record["review_status"] != "pending":
        raise ValueError("仅待复核的评估可以签署意见")
    if decision == "approve" and record["hold_reason"]:
        raise ValueError(record["hold_reason"])
    status = "approved" if decision == "approve" else "rejected"
    cursor = db.execute(
        """UPDATE f_assessments SET review_status=?,reviewer=?,review_note=?,reviewed_at=?
           WHERE n=? AND review_status='pending'""",
        (status, reviewer, note, utc(), sequence("A", record["id"])),
    )
    if cursor.rowcount != 1:
        raise ValueError("复核记录已变化，请刷新后核对")
    return {"assessment": get(db, cfg, record["id"])}
