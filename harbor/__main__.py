"""Print an isolated, repeatable walkthrough without opening the host database."""

from contextlib import closing
import json
import sqlite3

from . import init, run
from .catalog import SCOPES


def walkthrough():
    with closing(sqlite3.connect(":memory:")) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        init(db)
        sectors = run(db, "overview", {})["industries"]
        examples = []
        for sector in sectors[:2]:
            industry = sector["id"]
            scope = {"industry": industry}
            docs = run(db, "overview", scope)["docs"]
            question = next(doc["question"] for doc in docs if doc["id"] == f"{industry}-sample")
            answer = run(db, "ask", {**scope, "question": question})
            zh = run(db, "site", {**scope, "lang": "zh"})
            en = run(db, "site", {**scope, "lang": "en"})
            data = {
                **scope, "lang": "en", "market": "EU", "topic": "sample",
                "quantity": 60, "consent": True, "request_id": f"demo-{industry}-60",
            }
            receipt = run(db, "inquire", data)
            repeat = run(db, "inquire", data)
            target = {**scope, "lead_id": receipt["lead_id"]}
            lead = run(db, "history", target)["lead"]
            for action in ("follow", "quote", "win"):
                run(db, "advance", {**target, "action": action})
            history = run(db, "history", target)
            metrics = run(db, "overview", scope)["metrics"]
            examples.append({
                "产品": zh["product"], "问题": question,
                "资料": [item["id"] for item in answer["citations"]], "摘录": answer["answer"],
                "页面标题": [zh["title"], en["title"]],
                "英文关键词": en["keywords"], "英文摘要": en["description"],
                "客户编号": lead["customer"], "重试回执相同": receipt == repeat,
                "数量": lead["quantity"], "优先级": lead["priority"],
                "跟进岗位": lead["role"], "本地草稿": lead["draft"],
                "阶段": [row["to_stage"] for row in history["events"]],
                "询盘数": metrics["leads"], "成交数": metrics["won"],
                "成交占比": f"{metrics['conversion']:.1f}%",
            })
        cross_sector = "只启用一个行业，未作比较"
        if len(sectors) > 1:
            alias = SCOPES[sectors[0]["id"]][0]
            cross_sector = run(db, "ask", {
                "industry": sectors[1]["id"], "question": f"{alias}打样要确认什么？",
            })["status"]
        return {
            "说明": "合成样例，仅在内存中复跑。所有跟进均为模拟。",
            "行业数": len(sectors),
            "跨行业查询": cross_sector,
            "同量询盘": examples,
        }


if __name__ == "__main__":
    print(json.dumps(walkthrough(), ensure_ascii=False, indent=2))
