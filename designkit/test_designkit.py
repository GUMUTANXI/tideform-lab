"""Reproducible offline examples. Scenarios only change in-memory copies."""

from copy import deepcopy
import json
import unittest
from unittest.mock import patch

import designkit
from designkit.__main__ import rehearsal


class CompetitionCases(unittest.TestCase):
    def setUp(self):
        self.event, self.entries = designkit._load()
        self.rows = {row["id"]: row for row in self.entries}

    def report(self):
        return designkit._evaluate(self.event, self.entries)

    def result(self, code):
        return next(row for row in self.report()["entries"] if row["id"] == code)

    def test_full_rehearsal_and_baseline(self):
        report = designkit.overview()
        self.assertEqual(report, json.loads(json.dumps(report, allow_nan=False)))
        self.assertEqual(sum(row["weight"] for row in report["criteria"]), 100)
        self.assertEqual(report["winners"], ["J01", "W01"])
        self.assertEqual([row["edition"] for row in report["tracks"]], [12, 8])
        expected = {
            "J01": (87.3, 1, "拟入库"), "J02": (82.2, 2, "候补"),
            "J03": (91.2, None, "工艺待改"), "J04": (84.8, None, "待签样"),
            "W01": (84.7, 1, "拟入库"), "W02": (83.3, 2, "候补"),
            "W03": (None, None, "材料待补"), "W04": (69.0, None, "未达门槛"),
        }
        actual = {r["id"]: (r["score"], r["rank"], r["status"]) for r in report["entries"]}
        self.assertEqual(actual, expected)
        self.assertEqual(rehearsal(), rehearsal())
        self.assertEqual([r["代号"] for r in rehearsal()["交接预览"]], report["winners"])

    def test_appeal_reorders_track_without_altering_cards(self):
        before = deepcopy(self.entries)
        resolved = self.result("W01")
        self.assertEqual((resolved["original_score"], resolved["score"]), (82.7, 84.7))
        self.assertTrue(resolved["spread"])
        self.assertEqual(self.entries, before)
        self.rows["W01"]["appeal"] = {"state": "none"}
        self.assertEqual(self.report()["winners"], ["J01", "W02"])
        self.assertEqual(self.result("W01")["score"], 82.7)

    def test_unresolved_case_freezes_only_affected_track(self):
        for code in ("W03", "W04", "W01"):
            original = self.rows[code]["appeal"]
            self.rows[code]["appeal"] = {"state": "pending"}
            self.assertEqual(self.report()["winners"], ["J01"])
            self.assertEqual(self.result(code)["status"], "待复核")
            self.assertEqual(self.result("W02")["status"], "暂缓定奖")
            with patch("designkit._load", return_value=(self.event, self.entries)):
                with self.assertRaises(ValueError):
                    designkit.payload("W01")
            self.rows[code]["appeal"] = original
        self.rows["J02"]["cards_revision"] = "v2"
        self.assertEqual(self.report()["winners"], ["W01"])
        self.assertEqual(self.result("J02")["status"], "待复核")
        self.assertIsNone(self.result("J02")["score"])

    def test_spread_review_applies_before_and_after_appeal(self):
        for code in ("W01", "W04"):
            original = self.rows[code].pop("spread_review")
            self.assertEqual(self.report()["winners"], ["J01"])
            self.assertEqual(self.result(code)["status"], "待复核")
            self.rows[code]["spread_review"] = original

    def test_correction_requires_independent_consistent_evidence(self):
        original = deepcopy(self.rows["W01"])
        cases = (
            ("appeal", "reviewer", "R1"), ("appeal", "reviewer", "V1"),
            ("appeal", "state", "rejected"), ("appeal", "note", ""),
            ("correction", "before", 4), ("correction", "after", 8),
            ("correction", "judge", "R4"), ("correction", "criterion", "extra"),
            ("sealed_card", "revision", "v1"), ("sealed_card", "scores", [8, 8, 9, 8, 9]),
        )
        for section, field, value in cases:
            row = self.rows["W01"]
            row.update(deepcopy(original))
            part = row["appeal"]["correction"] if section == "correction" else row[section]
            part[field] = value
            with self.subTest(section=section, field=field, value=value), self.assertRaises(ValueError):
                self.report()

    def test_recusal_independent_cards_and_scale(self):
        entry = self.rows["J01"]
        before = deepcopy(entry["cards"])
        for change in ("conflict", "unknown", "missing", "blank", "boolean", "too_high"):
            cards = deepcopy(before)
            if change == "conflict":
                cards["R2"] = cards.pop("R4")
            if change == "unknown":
                cards["R8"] = cards.pop("R4")
            if change == "missing":
                cards.pop("R4")
            if change == "blank":
                cards["R4"].pop()
            if change == "boolean":
                cards["R4"][0] = True
            if change == "too_high":
                cards["R4"][1] = 11
            entry["cards"] = cards
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.report()

    def test_score_and_craft_thresholds_and_ties(self):
        def cards(key, points):
            row = self.rows[key]
            row["cards"] = {judge: list(points) for judge in row["cards"]}

        cards("J01", [8, 7, 7, 9, 7])
        self.assertEqual((self.result("J01")["score"], self.result("J01")["rank"]), (75.0, 2))
        cards("J01", [10, 6, 10, 10, 10])
        self.assertEqual(self.result("J01")["status"], "未达门槛")
        cards("J01", [9, 7, 8, 8, 8])
        cards("J02", [7, 9, 8, 8, 8])
        self.assertEqual(self.report()["winners"], ["J02", "W01"])
        cards("J01", [9, 8, 6, 8, 8])
        cards("J02", [8, 8, 8, 8, 8])
        self.assertEqual(self.report()["winners"], ["J01", "W01"])
        cards("J01", [8, 8, 8, 8, 8])
        self.assertEqual(self.report()["winners"], ["W01"])
        for key in ("J01", "J02"):
            self.assertIsNone(self.result(key)["rank"])
            self.assertEqual(self.result(key)["status"], "暂缓定奖")

    def test_rights_fail_closed_before_scoring_or_transfer(self):
        row = self.rows["J01"]
        original = row["rights"]
        for change in (
            {"source": "  "}, {"source": "<outside>"}, {"ai_note": ""}, {"reviewed": 1},
            {"revision": "v1"}, {"scope": []}, {"scope": ["design", "jewelry"]},
            {"scope": ["wood"]}, {"commercial": True}, {"commercial": None},
        ):
            with self.subTest(change=change):
                row["rights"] = {**original, **change}
                result = self.result("J01")
                self.assertIsNone(result["score"])
                self.assertFalse(result["eligible"])
                with patch("designkit._load", return_value=(self.event, self.entries)):
                    with self.assertRaises(ValueError):
                        designkit.payload("J01")

    def test_human_review_and_matching_sample_version_required(self):
        row = self.rows["J01"]
        for category, change in (
            ("craft", {"initial_revision": "v2"}), ("craft", {"human": "hold"}),
            ("craft", {"revision": "v1"}), ("craft", {"note": ""}),
            ("sample", {"revision": "v1"}), ("sample", {"decision": "pending"}),
        ):
            old = row[category]
            row[category] = {**old, **change}
            with self.subTest(category=category, change=change):
                self.assertFalse(self.result("J01")["eligible"])
                self.assertEqual(self.report()["winners"], ["J02", "W01"])
            row[category] = old

    def test_export_scope_and_numbering_cannot_be_expanded_by_caller(self):
        all_numbers = set()
        for code, count in (("J01", 12), ("W01", 8)):
            body = designkit.payload(code)
            self.assertEqual(set(body), {"title", "source", "scope", "review", "confirmed"})
            self.assertIs(body["confirmed"], True)
            self.assertEqual(body["scope"], ["design"])
            for field in ("title", "source", "review"):
                self.assertIn("模拟", body[field])
                self.assertIn("不可商用", body[field])
            body["scope"].append("wood")
            self.assertEqual(designkit.payload(code)["scope"], ["design"])
            numbers = designkit.edition_preview(code)
            self.assertEqual(numbers, designkit.edition_preview(code))
            self.assertEqual(len(numbers), count)
            self.assertEqual(numbers[-1], f"{code}-v2-{count:03d}/{count:03d}")
            all_numbers.update(numbers)
        self.assertEqual(len(all_numbers), 20)
        for code in ("J02", "J03", "J04", "W02", "W03", "W04", "X99", None, []):
            with self.subTest(code=code):
                with self.assertRaises(ValueError):
                    designkit.payload(code)
                with self.assertRaises(ValueError):
                    designkit.edition_preview(code)

    def test_invalid_configuration_is_not_silently_repaired(self):
        for option in ("weight", "mode", "notice", "limit", "reviewer", "code", "specimen", "columns"):
            event, rows = designkit._load()
            if option == "weight":
                event["criteria"][1]["weight"] += 1
            if option == "mode":
                event["mode"] = "other"
            if option == "notice":
                event["notice"] = "未标记限制"
            if option == "limit":
                event["tracks"][0]["edition"] = 0
            if option == "reviewer":
                event["reviewers"][0] = "R1"
            if option == "code":
                rows[0]["id"] = rows[1]["id"]
            if option == "specimen":
                rows[0]["sample"]["id"] = rows[1]["sample"]["id"]
            if option == "columns":
                event["criteria"].reverse()
            with self.subTest(option=option), self.assertRaises(ValueError):
                designkit._evaluate(event, rows)
        with self.assertRaises(ValueError):
            designkit._unique([("R1", []), ("R1", [])])


if __name__ == "__main__":
    unittest.main()
