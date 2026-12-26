"""独立金标、参数联动、设备边界、近邻与工艺复核。"""

from decimal import Decimal
import json
from random import Random
from unittest.mock import mock_open, patch

import forge
from forge import catalog, constraints
from forge._testkit import ForgeCase


class GoldenTests(ForgeCase):
    def test_independent_golden_cases_match_exact_failure_ids(self):
        report = self.run_action("benchmark")
        self.assertEqual((report["passed"], report["total"]), (24, 24))
        self.assertEqual(sum(r["expected"] == "fail" for r in report["rows"]), 16)
        self.assertEqual({r["kind"] for r in report["rows"]}, {"jewelry", "wood"})
        for row in report["rows"]:
            with self.subTest(code=row["id"]):
                self.assertEqual(row["expected"], row["actual"])
                self.assertCountEqual(row["failed_ids"], row["actual_failed_ids"])
                self.assertTrue(row["reason"])
                self.assertTrue(row["matched"])

    def test_every_failed_sample_has_executable_repair(self):
        for row in self.seed["samples"]:
            with self.subTest(code=row["id"]):
                primary = self.assess(row["id"])
                self.assertEqual(row["expected"], primary["result"])
                self.assertCountEqual(row["failed_ids"], [c["id"] for c in primary["issues"]])
                if row["expected"] == "pass":
                    self.assertEqual(primary["params"], primary["suggested_params"])
                    self.assertEqual(primary["review_status"], "pending")
                    continue
                self.assertEqual(primary["review_status"], "blocked")
                for item in primary["issues"]:
                    self.assertTrue(item["fix"])
                    self.assertIn(str(item["actual"]), item["reason"])
                    self.assertIn(str(item["limit"]), item["reason"])
                repair = self.assess(row["id"], params=primary["suggested_params"])
                self.assertEqual(repair["result"], "pass")

    def test_factory_choice_can_change_result_but_not_override_a_rule(self):
        failed = self.assess("GJ03")
        self.assertEqual([i["source"] for i in failed["issues"]], ["machine"])
        self.assertEqual([f["id"] for f in failed["alternatives"]], ["J2"])
        self.assertEqual(self.assess("GJ03", factory_id="J2")["result"], "pass")
        self.assertEqual([i["id"] for i in self.assess("GJ06")["issues"]], ["RJ4"])
        self.assertEqual(self.assess("GJ06")["alternatives"], [])
        self.assertEqual(self.assess("GW04")["result"], "fail")
        self.assertEqual(self.assess("GW04")["alternatives"][0]["id"], "W2")
        self.assertEqual(self.assess("GW04", factory_id="W2")["result"], "pass")
        with self.assertRaises(ValueError):
            self.assess("GJ03", factory_id="W1")

    def test_exact_decimal_boundaries_and_negative_residuals(self):
        for code in ("GJ09", "GJ12", "GW10", "GW11"):
            self.assertEqual(self.assess(code)["result"], "pass")
        params = {**self.sample("GW01")["params"], "panel_mm": 3, "tenon_mm": 42, "depth_mm": 9}
        result = self.assess("GW01", params=params)
        actual = {item["id"]: item["actual"] for item in result["issues"]}
        self.assertEqual(actual["RW2"], -19.5)
        self.assertEqual(actual["RW7"], -6)
        self.assertEqual(result["suggested_params"]["panel_mm"], 30)
        self.assertEqual(result["suggested_params"]["tenon_mm"], 22)
        self.assertEqual(self.assess("GW01", params=result["suggested_params"])["result"], "pass")

    def test_repair_is_idempotent_across_seeded_grid(self):
        cfg = catalog.load()
        constraints.validate(cfg)
        rng = Random(2601)
        for kind, spec in cfg["kinds"].items():
            for shop in spec["factories"]:
                for _ in range(40):
                    params = {}
                    for field in spec["fields"]:
                        step = Decimal(str(field["step"]))
                        bounds = [int(Decimal(str(field[k])) / step) for k in ("min", "max")]
                        params[field["key"]] = float(step * rng.randint(*bounds))
                    old = constraints.evaluate(cfg, kind, shop["id"], params)
                    new = constraints.evaluate(cfg, kind, shop["id"], old["suggested_params"])
                    self.assertEqual(new["issues"], [])
                    self.assertEqual(new["params"], new["suggested_params"])
                    self.assertTrue(all(i["fix"] for i in old["issues"]))

    def test_neighbor_library_is_separate_and_discloses_its_domain(self):
        cfg = catalog.load()
        self.assertEqual(len(cfg["experience"]), 18)
        for record in cfg["experience"]:
            self.assertFalse(any(s["params"] == record["params"] for s in cfg["samples"]))
            code = "GJ01" if record["kind"] == "jewelry" else "GW01"
            model = self.assess(code, params=record["params"])["model"]
            self.assertEqual(len(model["neighbors"]), 3)
            self.assertEqual(model["neighbors"][0]["distance"], 0)
            self.assertEqual(model["neighbors"][0]["id"], record["id"])
            self.assertEqual(model["focus"], record["focus"])
            self.assertEqual(model["advice"], record["advice"])
        self.assertIn("length_mm", self.assess("GJ11")["model"]["outside_fields"])


class MaintenanceTests(ForgeCase):
    def test_init_preserves_thresholds_and_audit(self):
        first = self.edit("machine", "MJ13", 0.47)
        self.assertEqual(first["revision"], 2)
        self.assertEqual(self.assess("GJ03")["result"], "pass")
        self.edit("rule", "RJ3", 0.49, revision=2)
        self.assertEqual([c["id"] for c in self.assess("GJ03")["issues"]], ["RJ3"])
        forge.init(self.db)
        active = self.run_action("overview")
        self.assertEqual(active["revision"], 3)
        self.assertEqual([r["id"] for r in active["changes"]], ["RJ3", "MJ13"])
        self.assertEqual(active["changes"][0]["old_value"], 0.45)
        self.assertEqual(active["changes"][0]["new_value"], 0.49)
        self.assertEqual(next(m for m in active["machines"] if m["id"] == "MJ13")["value"], 0.47)
        self.assertEqual(self.run_action("benchmark")["passed"], 24)

    def test_reject_infeasible_values_and_racing_updates(self):
        for target, key, value in (
            ("rule", "RJ2", 0.8), ("rule", "RW8", 11.5), ("rule", "RW2", 20),
            ("rule", "RJ2", 0.865), ("rule", "RJ2", -1), ("machine", "MW19", 7.9),
            ("machine", "MJ11", 105), ("rule", "MJ11", 9), ("arbitrary", "RJ2", 1),
        ):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.edit(target, key, value)
        self.assertEqual(self.run_action("overview")["changes"], [])
        self.edit("rule", "RJ2", 1.1)
        with self.assertRaisesRegex(ValueError, "版本"):
            self.edit("rule", "RJ3", 0.52)
        self.assertEqual(self.run_action("overview")["revision"], 2)

    def test_new_unsafe_limits_hold_an_old_order_without_rewriting_snapshot(self):
        reviewed = self.review(self.assess())
        order = self.step(self.order(reviewed), "sheet")
        self.edit("rule", "RJ2", 1.3)
        current = self.run_action("overview")
        prior = current["assessments"][0]
        self.assertEqual(prior["revision"], 1)
        self.assertEqual(prior["checks"], reviewed["checks"])
        self.assertFalse(prior["orderable"])
        with self.assertRaisesRegex(ValueError, "现行阈值"):
            self.step(order, "dispatch")
        with self.assertRaises(ValueError):
            self.order(prior)
        self.assertEqual(self.step(order, "refund")["status"], "refunded")
        self.assertEqual(self.assess()["result"], "fail")

    def test_csv_import_rejects_missing_columns_and_unsafe_reference(self):
        original = catalog._rows

        def swapped(name, *args):
            for row in original(name, *args):
                if name == "machines" and row["工厂编号"] == "J1":
                    row["参照规则"] = "RW3"
                yield row

        with patch.object(catalog, "_rows", swapped), self.assertRaisesRegex(ValueError, "工艺配置"):
            catalog.load()
        with patch.object(catalog.Path, "open", mock_open(read_data="类别,字段\n")), self.assertRaises(ValueError):
            catalog.load()
        with patch.object(catalog.Path, "open", side_effect=OSError("detail")), self.assertRaises(ValueError) as error:
            catalog.load()
        self.assertNotIn("detail", str(error.exception))

    def test_no_extra_input_unsafe_numbers_or_missing_dimensions(self):
        params = self.sample("GJ01")["params"]
        for invalid in ("NaN", "1e2", True, None, 0, -2, 0.801, float("inf"), float("nan"), [], {}):
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                self.assess(params={**params, "wall_mm": invalid})
        for partial in ({}, dict(params, bonus=1), None, []):
            with self.assertRaises(ValueError):
                self.assess(params=partial)
        for bad_body in ({"result": "pass"}, {"review_status": "approved"}, {"design_id": ""}):
            with self.assertRaises(ValueError):
                self.assess(**bad_body)
        self.assertEqual(self.run_action("overview")["assessments"], [])

    def test_public_api_is_explicit_and_serializable(self):
        for action, body in (
            ("__dict__", {}), ("init", {}), ("", {}), (None, {}), ("overview", []),
            ("overview", {"anything": True}), ("benchmark", {"samples": []}),
        ):
            with self.assertRaises(ValueError):
                forge.run(self.db, action, body)
        self.assess()
        self.assess("GW09")
        view = self.run_action("overview")
        self.assertNotIn("experience", view)
        json.dumps(view, ensure_ascii=False, allow_nan=False)


class ReviewTests(ForgeCase):
    def test_cannot_approve_or_order_failed_result(self):
        bad = self.assess("GW02")
        with self.assertRaises(ValueError):
            self.review(bad)
        with self.assertRaises(ValueError):
            self.order(bad)

    def test_signed_review_is_single_use_and_keeps_rejection_reason(self):
        new = self.assess()
        old_order = self.order(new)
        rejected = self.review(new, "reject")
        self.assertEqual(rejected["review_status"], "rejected")
        self.assertTrue(rejected["reviewed_at"])
        self.assertTrue(rejected["review_note"])
        with self.assertRaises(ValueError):
            self.review(rejected)
        with self.assertRaises(ValueError):
            self.order(rejected)
        with self.assertRaises(ValueError):
            self.step(old_order, "sheet")
        self.assertEqual(self.step(old_order, "refund")["status"], "refunded")
        self.assertEqual(self.run_action("overview")["stats"]["pending_review"], 0)

    def test_review_requires_identity_reason_and_active_constraints(self):
        pending = self.assess()
        for reviewer, note in (("", "完成"), ("复核岗", "   ")):
            with self.assertRaises(ValueError):
                self.run_action(
                    "review", assessment_id=pending["id"], reviewer=reviewer, note=note,
                    decision="approve",
                )
        self.edit("machine", "MJ12", 1.3)
        with self.assertRaises(ValueError):
            self.review(pending)
        self.assertEqual(self.review(pending, "reject")["review_status"], "rejected")
