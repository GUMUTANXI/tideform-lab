"""三类订单、退款争议、质检留痕与分成计算。"""

from datetime import date, datetime
from itertools import product
from unittest import TestCase

from forge._testkit import ForgeCase, buttons
from forge.orders import split_cents


class SplittingTests(TestCase):
    def test_largest_remainder_uses_integer_cents(self):
        shares = [
            {"party": "制造工坊", "bps": 7300},
            {"party": "设计师", "bps": 1850},
            {"party": "共创服务", "bps": 850},
        ]
        amounts = split_cents(89999, shares)
        self.assertEqual([p["amount_cents"] for p in amounts], [65699, 16650, 7650])
        self.assertEqual([p["rounding_cents"] for p in amounts], [0, 1, 1])
        self.assertNotIn("amount_cents", shares[0])
        for cents in (*range(1, 501), 10**16 + 3):
            result = split_cents(cents, shares)
            self.assertEqual(sum(p["amount_cents"] for p in result), cents)
            for item in result:
                self.assertIs(type(item["amount_cents"]), int)
                self.assertLess(abs(item["amount_cents"] * 10000 - cents * item["bps"]), 10000)

    def test_tie_breaks_by_declared_party_order(self):
        equal = [{"party": party, "bps": 5000} for party in ("乙", "甲")]
        self.assertEqual([p["amount_cents"] for p in split_cents(1, equal)], [1, 0])

    def test_invalid_payment_and_weights_are_rejected(self):
        single = [{"party": "甲", "bps": 10000}]
        for amount in (-1, 0, True, 1.0, "10"):
            with self.assertRaises(ValueError):
                split_cents(amount, single)
        for plan in (
            [], [None], {}, [{"party": "工坊", "bps": 9999}], [{"party": "工坊", "bps": 10000.0}],
            [{"party": "", "bps": 10000}], [{"party": "甲", "bps": 5000}] * 2,
            [{"party": "甲", "bps": 10001}, {"party": "乙", "bps": -1}],
        ):
            with self.assertRaises(ValueError):
                split_cents(11, plan)


class WorkflowTests(ForgeCase):
    def test_custom_order_gates_quality_and_settlement(self):
        design = self.assess()
        order = self.order(design, note="花瓣留白，保留主石托座")
        self.assertEqual(order["status"], "placed")
        self.assertEqual(order["escrow_cents"], 89999)
        self.assertEqual(order["amount_cents"], order["paid_cents"])
        self.assertEqual(len(order["quality"]), 3)
        due = date.fromisoformat(order["due_date"])
        created = datetime.fromisoformat(order["created_at"]).date()
        self.assertEqual((due - created).days, 7)
        self.assertIsNone(order["sheet"])
        with self.assertRaises(ValueError):
            self.step(order, "dispatch")
        before = self.step(order, "sheet")
        self.assertNotIn("dispatch", buttons(before))
        self.assertEqual(before["sheet"]["params"], design["params"])
        self.assertEqual(before["sheet"]["quality"], order["quality"])
        self.assertEqual(before["sheet"]["note"], order["note"])
        route = before["sheet"]["operations"]
        self.assertEqual([p["process"] for p in route], ["铸造", "錾刻", "镶嵌"])
        self.assertCountEqual(
            [c["id"] for op in route for c in op["criteria"]], [c["id"] for c in design["checks"]],
        )
        with self.assertRaisesRegex(ValueError, "复核"):
            self.step(before, "dispatch")
        approval = self.review(design)
        self.assertIn("dispatch", buttons(self.latest(before)))
        order = self.step(before, "dispatch")
        self.assertEqual(order["dispatch"]["reviewer"], approval["reviewer"])
        self.assertEqual(order["dispatch"]["sheet_id"], before["sheet"]["id"])
        self.assertEqual(order["dispatch"]["factory_id"], approval["factory_id"])
        self.assertEqual(order["status"], "producing")
        with self.assertRaises(ValueError):
            self.step(order, "ship")
        with self.assertRaises(ValueError):
            self.step(order, "qc_fail", note="")
        order = self.step(order, "qc_fail", note="吊环附近有毛刺")
        self.assertEqual(order["status"], "qc_failed")
        self.assertEqual(buttons(order), {"rework", "dispute"})
        self.assertFalse(order["events"][-1]["details"]["all_passed"])
        with self.assertRaises(ValueError):
            self.step(order, "qc_pass")
        order = self.step(order, "rework", note="复磨边角")
        order = self.step(order, "qc_pass", note="重新核验完成")
        self.assertTrue(order["events"][-1]["details"]["all_passed"])
        self.assertEqual(order["events"][-1]["details"]["quality"], order["quality"])
        with self.assertRaises(ValueError):
            self.step(order, "settle")
        order = self.step(order, "ship")
        self.assertTrue(order["tracking_code"])
        order = self.step(order, "settle")
        self.assertEqual(order["status"], "settled")
        self.assertEqual(order["settled_cents"], 89999)
        self.assertEqual(order["escrow_cents"], 0)
        self.assertEqual(
            [e["op"] for e in order["events"]],
            ["order", "sheet", "dispatch", "qc_fail", "rework", "qc_pass", "ship", "settle"],
        )
        self.assertEqual(
            [entry["amount_cents"] for entry in order["ledger"]], [89999, -65699, -16650, -7650],
        )
        with self.assertRaises(ValueError):
            self.step(order, "settle")
        self.assertEqual(self.latest(order)["ledger"], order["ledger"])

    def test_all_product_and_mode_combinations_can_settle(self):
        for code, mode in product(("GJ01", "GW01"), ("custom", "presale", "limited")):
            with self.subTest(code=code, mode=mode):
                assessment = self.review(self.assess(code))
                order = self.order(assessment, mode)
                if mode == "presale":
                    self.order(assessment, mode)
                    order = self.step(order, "release")
                with self.assertRaises(ValueError):
                    self.step(order, "dispatch")
                order = self.move(order, "sheet", "dispatch", "qc_pass", "ship", "settle")
                self.assertEqual(order["amount_cents"], self.seed["kinds"][assessment["kind"]]["prices"][mode])
                self.assertEqual(order["settled_cents"], order["amount_cents"])
                self.assertEqual(order["escrow_cents"], 0)
                self.assertEqual(sum(e["amount_cents"] for e in order["ledger"]), 0)
                self.assertEqual(sum(p["bps"] for p in order["splits"]), 10000)
                self.assertEqual(order["mode"], mode)
                if code == "GW01":
                    self.assertEqual([p["process"] for p in order["sheet"]["operations"]], [
                        "榫卯", "雕刻", "表面处理",
                    ])
        counts = self.run_action("overview")["stats"]
        self.assertEqual(counts["orders"], 8)
        self.assertEqual(counts["paid_cents"], counts["settled_cents"] + counts["escrow_cents"])

    def test_untrusted_price_and_state_fields_cannot_be_supplied(self):
        assessment = self.assess()
        for body in (
            {"note": "   "}, {"amount_cents": 1}, {"status": "settled"},
            {"price": 90}, {"splits": []}, {"quality": []}, {"factory_id": "J2"},
            {"due_date": "2030-01-01"}, {"mode": "fake"}, {"request_id": ""},
            {"request_id": "too long " * 12}, {"request_id": []}, {"note": "字" * 501},
        ):
            with self.subTest(keys=list(body)), self.assertRaises(ValueError):
                self.order(assessment, **body)
        self.assertEqual(self.run_action("overview")["orders"], [])
        order = self.order(assessment)
        for body in ({"op": "order"}, {"op": "__class__"}, {"op": "ship"}, {"op": None}):
            with self.assertRaises(ValueError):
                self.step(order, **body)
        with self.assertRaises(ValueError):
            self.step(order, "sheet", status="settled")
        self.assertEqual(self.latest(order)["events"], order["events"])

    def test_wrong_identifiers_never_resolve(self):
        pending = self.assess()
        order = self.order(pending)
        for bad in ("O1", "A00001", "O000001", "O99999", "O00000", "", 0, None):
            with self.subTest(code=bad), self.assertRaises(ValueError):
                self.step(order, "sheet", order_id=bad)
        with self.assertRaises(ValueError):
            self.order(pending, assessment_id="A99999")


class PresaleAndCollectionTests(ForgeCase):
    def test_presale_group_is_scoped_to_one_assessment_and_released_once(self):
        a = self.review(self.assess())
        b = self.review(self.assess())
        first = self.order(a, "presale", note="")
        other = self.order(b, "presale", note="")
        self.assertEqual(first["presale"]["target"], 2)
        self.assertNotIn("release", buttons(first))
        with self.assertRaises(ValueError):
            self.step(first, "sheet")
        with self.assertRaisesRegex(ValueError, "尚差"):
            self.step(first, "release")
        second = self.order(a, "presale")
        self.assertEqual(second["presale"]["count"], 2)
        self.assertIn("release", buttons(second))
        self.step(first, "dispute")
        with self.assertRaisesRegex(ValueError, "争议"):
            self.step(second, "release")
        self.step(first, "refund")
        self.assertEqual(self.latest(second)["presale"]["count"], 1)
        third = self.order(a, "presale")
        released = self.step(third, "release")
        self.assertTrue(released["presale"]["opened"])
        self.assertEqual(self.latest(second)["status"], "placed")
        self.assertEqual(self.latest(first)["status"], "refunded")
        self.assertEqual(self.latest(other)["status"], "presale")
        self.assertEqual(self.latest(second)["events"][-1]["op"], "release")
        with self.assertRaises(ValueError):
            self.order(a, "presale")
        with self.assertRaises(ValueError):
            self.step(second, "release")
        self.assertEqual(self.step(second, "sheet")["status"], "ready")

    def test_numbered_collection_retains_canceled_numbers_across_reassessment(self):
        a = self.review(self.assess())
        one = self.order(a, "limited")
        self.assertEqual(one["edition"]["number"], 1)
        self.assertEqual(one["edition"]["total"], 12)
        self.assertEqual(one["edition"]["status"], "已锁号")
        self.assertIsNone(one["edition"]["archive"])
        issued = self.move(one, "sheet", "dispatch", "qc_pass", "ship", "settle")
        self.assertEqual(issued["edition"]["status"], "已归档")
        self.assertTrue(issued["edition"]["issued_at"])
        self.assertEqual(issued["sheet"]["edition_code"], issued["edition"]["code"])
        archive = issued["edition"]["archive"]
        self.assertEqual(archive["design_title"], issued["design_title"])
        self.assertEqual(archive["sheet_id"], issued["sheet"]["id"])
        self.assertEqual(archive["reviewer"], a["reviewer"])
        self.assertEqual(archive["creator_role"], "联名艺术家")
        self.edit("rule", "RJ2", 1.3)
        self.assertEqual(self.latest(issued)["edition"]["archive"], archive)
        self.edit("rule", "RJ2", 0.8, revision=2)
        refunded = self.move(issued, "dispute", "refund")
        self.assertEqual(refunded["edition"]["status"], "已注销")
        self.assertTrue(refunded["edition"]["revoked_at"])
        self.assertTrue(refunded["edition"]["archive"]["revoked_at"])
        self.assertEqual(refunded["edition"]["issued_at"], issued["edition"]["issued_at"])
        self.assertEqual(refunded["edition"]["code"], issued["edition"]["code"])
        a2 = self.review(self.assess())
        others = [self.order(a2, "limited") for _ in range(11)]
        self.assertEqual([o["edition"]["number"] for o in others], list(range(2, 13)))
        with self.assertRaisesRegex(ValueError, "编号已用完"):
            self.order(a, "limited")
        self.assertEqual(len(self.run_action("overview")["orders"]), 12)
        new = self.order(self.assess(design_id="another"), "limited")
        self.assertEqual(new["edition"]["number"], 1)
        self.assertNotEqual(new["edition"]["code"], one["edition"]["code"])


class RefundTests(ForgeCase):
    def test_immediate_refund_keeps_a_complete_ledger(self):
        order = self.order(self.assess())
        with self.assertRaises(ValueError):
            self.step(order, "refund", note="")
        refunded = self.step(order, "refund", note="复核前撤销委托")
        self.assertEqual([x["amount_cents"] for x in refunded["ledger"]], [89999, -89999])
        self.assertEqual(refunded["actions"], [])
        self.assertEqual(refunded["settled_cents"], 0)
        self.assertEqual(refunded["escrow_cents"], 0)
        self.assertEqual(refunded["refunded_cents"], 89999)
        with self.assertRaises(ValueError):
            self.step(order, "refund")
        self.assertEqual(len(self.latest(order)["ledger"]), 2)

    def test_dispute_blocks_progress_and_restores_exact_state(self):
        order = self.order(self.review(self.assess("GW01")))
        for op in ("sheet", "dispatch", "qc_fail", "rework", "qc_pass", "ship", "settle"):
            with self.subTest(at=order["status"]):
                frozen = self.step(order, "dispute", note="复查工艺要求")
                self.assertEqual(frozen["resume_status"], order["status"])
                self.assertEqual(buttons(frozen), {"resume", "refund"})
                with self.assertRaises(ValueError):
                    self.step(frozen, op)
                with self.assertRaises(ValueError):
                    self.step(frozen, "resume", note=" ")
                resumed = self.step(frozen, "resume", note="双方同意继续")
                self.assertEqual(resumed["status"], order["status"])
                self.assertEqual(resumed["ledger"], order["ledger"])
                order = self.step(resumed, op)
        self.assertEqual(order["status"], "settled")

    def test_post_dispatch_refund_requires_dispute(self):
        order = self.move(self.order(self.review(self.assess())), "sheet", "dispatch")
        with self.assertRaises(ValueError):
            self.step(order, "refund")
        refunded = self.move(order, "dispute", "refund")
        self.assertEqual([x["code"] for x in refunded["ledger"]], ["payment", "refund"])

    def test_post_settlement_dispute_reverses_each_share_before_refund(self):
        order = self.move(self.order(self.review(self.assess())), "sheet", "dispatch", "qc_pass", "ship", "settle")
        frozen = self.step(order, "dispute")
        self.assertEqual(frozen["settled_cents"], 89999)
        final = self.step(frozen, "refund", note="质检复核后确认退还")
        entries = final["ledger"]
        self.assertEqual(
            [e["code"] for e in entries],
            ["payment", "share", "share", "share", "reversal", "reversal", "reversal", "refund"],
        )
        for i in range(3):
            self.assertEqual(entries[1 + i]["party"], entries[4 + i]["party"])
            self.assertEqual(entries[1 + i]["amount_cents"], -entries[4 + i]["amount_cents"])
        self.assertEqual(sum(e["amount_cents"] for e in entries), 0)
        stats = self.run_action("overview")["stats"]
        self.assertEqual((stats["refunded_cents"], stats["paid_cents"]), (89999, 89999))
        self.assertEqual((stats["settled_cents"], stats["escrow_cents"]), (0, 0))
