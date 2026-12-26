"""测试夹具。测试库只装入随包的合成记录。"""

from itertools import count
import sqlite3
import unittest

import forge


def connection(path=":memory:"):
    db = sqlite3.connect(path, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


class ForgeCase(unittest.TestCase):
    def setUp(self):
        self.db = connection()
        self.addCleanup(self.db.close)
        forge.init(self.db)
        self.db.commit()
        self.ids = count(1)
        self.seed = self.run_action("overview")

    def run_action(self, name, **body):
        return forge.run(self.db, name, body)

    def sample(self, code):
        return next(row for row in self.seed["samples"] if row["id"] == code)

    def assess(self, code="GJ01", **replace):
        sample = self.sample(code)
        body = {
            "design_id": "D-" + sample["kind"], "design_title": sample["title"],
            "kind": sample["kind"], "factory_id": sample["factory_id"],
            "params": sample["params"],
        }
        body.update(replace)
        return self.run_action("assess", **body)["assessment"]

    def review(self, assessment, decision="approve"):
        return self.run_action(
            "review", assessment_id=assessment["id"], decision=decision,
            reviewer="复核岗甲", note="已核对工艺余量与夹具",
        )["assessment"]

    def edit(self, target, key, value, revision=1):
        return self.run_action(
            "edit", target=target, id=key, value=value, revision=revision, note="试件尺寸复测",
        )

    def order(self, assessment, mode="custom", **replace):
        body = {
            "mode": mode, "assessment_id": assessment["id"], "note": "保留潮线弧度",
            "request_id": f"create-{next(self.ids)}",
        }
        body.update(replace)
        return self.run_action("order", **body)["order"]

    def step(self, order, op, **replace):
        body = {
            "order_id": order["id"], "op": op, "request_id": f"step-{next(self.ids)}",
            "note": "已核对记录",
        }
        body.update(replace)
        return self.run_action("step", **body)["order"]

    def move(self, order, *ops):
        for op in ops:
            order = self.step(order, op)
        return order

    def latest(self, order):
        return next(o for o in self.run_action("overview")["orders"] if o["id"] == order["id"])


def buttons(order):
    return {action["id"] for action in order["actions"]}
