"""重试、故障恢复和竞争写入。并发用例使用临时库及相互独立的连接。"""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest.mock import patch

import forge
from forge import orders
from forge._testkit import ForgeCase, connection
from forge.verify import report


class TransactionTests(ForgeCase):
    def test_internal_design_lookup_uses_the_correct_snapshot(self):
        self.assess("GJ01", design_id="other")
        assessment = self.assess("GW01", design_id="design-wood")
        order = self.order(assessment)
        expected = {
            "design_id": "design-wood", "design_title": assessment["design_title"], "kind": "wood",
            "assessment_id": assessment["id"], "order_id": None,
        }
        self.assertEqual(forge.design_ref(self.db, assessment_id=assessment["id"]), expected)
        linked = forge.design_ref(self.db, order_id=order["id"])
        self.assertEqual(linked, {**expected, "order_id": order["id"]})
        for query in (
            {}, {"order_id": order["id"], "assessment_id": assessment["id"]},
            {"assessment_id": "A99999"}, {"order_id": "O99999"}, {"order_id": assessment["id"]},
        ):
            with self.assertRaises(ValueError):
                forge.design_ref(self.db, **query)
        with self.assertRaises(ValueError):
            self.run_action("design_ref", order_id=order["id"])

    def test_verification_is_reproducible_and_uses_a_separate_database(self):
        result = report()
        self.assertEqual(result, report())
        self.assertEqual(result["工艺基准"], {"总样本": 24, "一致": 24, "可做": 8, "需调整": 16})
        self.assertEqual(result["定制"]["分成金额分"], [65699, 16650, 7650])
        self.assertEqual(result["模拟台账"], {
            "订单数": 4, "收款分": 439978, "分成分": 129999,
            "退款分": 89999, "托管分": 219980, "平衡": True,
        })
        self.assertEqual(self.run_action("overview"), self.seed)

    def test_order_replay_returns_current_state_without_charging_twice(self):
        approved = self.review(self.assess())
        body = {
            "assessment_id": approved["id"], "mode": "custom", "note": "留白花瓣",
            "request_id": "same-order",
        }
        first = self.run_action("order", **body)
        self.assertFalse(first["replayed"])
        second = self.run_action("order", **body)
        self.assertTrue(second["replayed"])
        self.assertEqual(second["order"], first["order"])
        complete = self.move(first["order"], "sheet", "dispatch", "qc_pass", "ship", "settle")
        after = self.run_action("order", **body)
        self.assertEqual(after["order"], complete)
        self.assertEqual(len(complete["ledger"]), 4)
        self.assertEqual(self.run_action("overview")["stats"]["paid_cents"], 89999)
        with self.assertRaisesRegex(ValueError, "提交编号"):
            self.run_action("order", **{**body, "note": "内容改变"})
        with self.assertRaisesRegex(ValueError, "提交编号"):
            self.step(complete, "dispute", request_id="same-order")

    def test_step_replay_matches_original_only(self):
        awaiting = self.order(self.assess())
        body = {
            "order_id": awaiting["id"], "op": "refund", "note": "已取消",
            "request_id": "refund-once",
        }
        first = self.run_action("step", **body)
        second = self.run_action("step", **body)
        self.assertEqual(second["order"], first["order"])
        self.assertEqual(len(second["order"]["events"]), 2)
        self.assertTrue(second["replayed"])
        with self.assertRaisesRegex(ValueError, "提交编号"):
            self.run_action("step", **{**body, "op": "resume"})

    def test_fault_mid_settlement_rolls_back_only_the_failed_command(self):
        order = self.move(self.order(self.review(self.assess())), "sheet", "dispatch", "qc_pass", "ship")
        original = orders._post
        posted = []

        def inject(db, n, at, code, party, amount):
            original(db, n, at, code, party, amount)
            posted.append(amount)
            if len(posted) == 2:
                raise ValueError("模拟中断")

        with patch.object(orders, "_post", inject), self.assertRaisesRegex(ValueError, "模拟中断"):
            self.step(order, "settle", request_id="payout-retry")
        self.assertEqual(len(posted), 2)
        self.assertEqual(self.latest(order), order)
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(self.db.execute(
            "SELECT count(*) FROM f_requests WHERE request_id=?", ("payout-retry",)
        ).fetchone()[0], 0)
        completed = self.step(order, "settle", request_id="payout-retry")
        self.assertEqual(completed["settled_cents"], order["amount_cents"])
        self.assertEqual(len(completed["ledger"]), 4)

    def test_aggregate_mismatch_aborts_and_keeps_status(self):
        first = self.order(self.assess())
        original = orders._post

        def alter(db, n, at, code, party, amount):
            original(db, n, at, code, party, amount + 1)

        with patch.object(orders, "_post", alter), self.assertRaisesRegex(ValueError, "未平衡"):
            self.step(first, "refund")
        self.assertEqual(self.latest(first), first)

    def test_parent_rollback_includes_changes_even_after_reinit(self):
        self.db.execute("BEGIN")
        self.order(self.review(self.assess()))
        self.edit("rule", "RJ2", 0.85)
        forge.init(self.db)
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(self.run_action("overview")["revision"], 2)
        self.db.rollback()
        self.assertEqual(self.run_action("overview"), self.seed)
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])


class ConcurrencyTests(ForgeCase):
    @contextmanager
    def _fork_database(self):
        self.db.commit()
        with TemporaryDirectory(prefix="forge-replay-") as directory:
            path = Path(directory) / "concurrency.sqlite"
            with closing(connection(path)) as copy:
                self.db.backup(copy)
                yield path, copy
                self.assertEqual(copy.execute("PRAGMA foreign_key_check").fetchall(), [])

    def _race(self, path, action, requests):
        barrier = Barrier(len(requests))

        def send(payload):
            with closing(connection(path)) as db:
                barrier.wait(timeout=15)
                try:
                    with db:
                        return forge.run(db, action, payload)
                except ValueError as exc:
                    return {"error": str(exc)}

        with ThreadPoolExecutor(max_workers=len(requests)) as workers:
            return list(workers.map(send, requests))

    def test_retried_order_with_parallel_connections_posts_one_payment(self):
        assessment = self.review(self.assess())
        payload = {
            "assessment_id": assessment["id"], "request_id": "identical",
            "mode": "custom", "note": "同一委托",
        }
        with self._fork_database() as (path, db):
            results = self._race(path, "order", [payload] * 6)
            self.assertEqual(sum(r["replayed"] for r in results), 5)
            view = forge.run(db, "overview", {})
            self.assertEqual(view["stats"]["orders"], 1)
            self.assertEqual(view["stats"]["paid_cents"], 89999)
            self.assertEqual(len(view["orders"][0]["ledger"]), 1)

    def test_competing_settlements_with_distinct_ids_post_each_share_once(self):
        order = self.move(self.order(self.review(self.assess())), "sheet", "dispatch", "qc_pass", "ship")
        requests = [
            {"order_id": order["id"], "request_id": f"settlement-{i}", "op": "settle"}
            for i in range(5)
        ]
        with self._fork_database() as (path, db):
            results = self._race(path, "step", requests)
            self.assertEqual(sum("error" in r for r in results), 4)
            final = forge.run(db, "overview", {})["orders"][0]
            self.assertEqual(len(final["ledger"]), 4)
            self.assertEqual(final["settled_cents"], 89999)

    def test_only_one_buyer_gets_the_last_serial_number(self):
        assessment = self.review(self.assess())
        for _ in range(11):
            self.order(assessment, "limited")
        requests = [
            {"assessment_id": assessment["id"], "request_id": f"run-{i}", "mode": "limited"}
            for i in range(5)
        ]
        with self._fork_database() as (path, db):
            results = self._race(path, "order", requests)
            self.assertEqual(sum("error" in r for r in results), 4)
            view = forge.run(db, "overview", {})
            self.assertEqual(view["stats"]["orders"], 12)
            self.assertEqual(view["stats"]["paid_cents"], 129999 * 12)
            self.assertEqual(view["orders"][0]["edition"]["number"], 12)
