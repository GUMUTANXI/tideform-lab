"""Rehearse blind review, a correction, non-commercial handoff and numbering."""

import json

from . import edition_preview, overview, payload


def rehearsal():
    report = overview()
    handoffs = []
    for key in report["winners"]:
        numbers = edition_preview(key)
        handoffs.append({
            "代号": key, "编号预览": [numbers[0], numbers[-1]],
            "模拟入库字段": payload(key),
        })
    return {
        "说明": report["notice"],
        "结果": [
            {"代号": row["id"], "作品": row["title"], "原分": row["original_score"],
             "复核后": row["score"], "顺位": row["rank"], "结论": row["status"]}
            for row in report["entries"]
        ],
        "交接预览": handoffs,
    }


if __name__ == "__main__":
    print(json.dumps(rehearsal(), ensure_ascii=False, indent=2))
