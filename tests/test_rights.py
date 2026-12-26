import sqlite3
import unittest
from base64 import b64encode
from io import BytesIO
from xml.etree import ElementTree as ET

from PIL import Image, PngImagePlugin

import forge
import harbor
from server import handle, render
from studio import rights as lib
from studio.latent import KINDS, infer
from studio.motifs import panel
from studio.vision import clean, encode


def source():
    out = BytesIO()
    info = PngImagePlugin.PngInfo()
    info.add_text("Author", "strip-this")
    image = Image.new("RGB", (420, 280), "#153b42")
    image.paste("#efe4b1", (263, 53, 365, 213))
    image.save(out, format="PNG", pnginfo=info)
    return dict(
        title="合成试布",
        source="本地自制图谱 17",
        review="核过无人物与真实工艺声明",
        scope=["design", "jewelry"],
        confirmed=True,
        image=b64encode(out.getvalue()).decode(),
    )


class Lab(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = sqlite3.connect(":memory:")
        cls.seed.row_factory = sqlite3.Row
        cls.seed.execute("PRAGMA foreign_keys=ON")
        with cls.seed:
            lib.init(cls.seed)
            forge.init(cls.seed)
            harbor.init(cls.seed)
        cls.sample = source()

    @classmethod
    def tearDownClass(cls):
        cls.seed.close()

    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.seed.backup(self.db)
        self.addCleanup(self.db.close)

    def studio(self, action, **kwargs):
        return handle(self.db, "studio", action, kwargs)

    def fab(self, action, **kwargs):
        return handle(self.db, "forge", action, kwargs)

    def test_scope_required_before_pixels(self):
        for key in lib.BASIC:
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.studio("add", **{k: v for k, v in self.sample.items() if k != key})
        for key, val in [
            ("scope", []),
            ("scope", "design"),
            ("scope", ["design", "grant"]),
            ("scope", ["design", "design"]),
            ("scope", ["wood"]),
            ("scope", [[]]),
            ("confirmed", 1),
            ("confirmed", "是"),
            ("confirmed", False),
            ("source", "未知"),
            ("source", "  "),
            ("review", "此项\n空"),
            ("source", "\u200d"),
        ]:
            with self.subTest(key=key, val=val), self.assertRaises(ValueError):
                self.studio("add", **{**self.sample, key: val})
        self.assertEqual(len(self.studio("overview")["assets"]), 6)

    def test_file_validation(self):
        for data in (
            "ZZZZZZ***",
            None,
            b64encode(b"<svg/>").decode(),
            "a" * 2796205,
            b64encode(encode(Image.new("RGB", (44, 72)))).decode(),
            b64encode(encode(Image.new("RGB", (2222, 2142)))).decode(),
        ):
            with self.assertRaises(ValueError):
                clean(data)

    def test_admit_strip_and_retire(self):
        asset = self.studio("add", **self.sample)["item"]
        self.assertEqual(asset["scope"], ["design", "jewelry"])
        blob = self.db.execute(
            "SELECT pixels FROM tf_assets WHERE id=?", (asset["id"],)
        ).fetchone()[0]
        self.assertNotIn(b"strip-this", blob)
        image = Image.open(BytesIO(blob))
        self.assertNotIn("Author", image.info)
        self.assertEqual(image.size, (420, 280))
        self.studio("retire", asset_id=asset["id"], reason="演练许可停止")
        with self.assertRaises(ValueError):
            lib.entry(self.db, asset["id"])
        with self.assertRaises(ValueError):
            self.studio("add", **self.sample)
        with self.assertRaises(ValueError):
            self.studio("retire", asset_id="R01", reason="尝试更改演示基准")

    def test_multimodal(self):
        asset = self.studio("add", **self.sample)["item"]
        hits = self.studio("search", asset_id=asset["id"])["items"]
        self.assertEqual(hits[0]["id"], asset["id"])
        self.assertAlmostEqual(hits[0]["similarity"], 100)
        rows = self.studio("search", q="海浪", kind="wood", asset_id="R04")["items"]
        self.assertEqual([r["id"] for r in rows], ["R01"])
        self.assertEqual(self.studio("search", q="贝壳", kind="wood")["items"], [])

    def test_visual_retrieval_without_self_match_or_text(self):
        # Re-render at alternate sizes and encodings. Search the six anchors only.
        seen = 0
        for item in lib.CONFIG["origins"]:
            recipe = infer(item["prompt"], item["seed"])
            palette = lib.PALETTES[item["palette"]][1]
            for size, encoding in ((117, "PNG"), (180, "JPEG"), (253, "JPEG"), (436, "PNG")):
                with self.subTest(source=item["id"], size=size):
                    pixels = panel(recipe).image(size, palette)
                    payload = {**self.sample, "image": b64encode(encode(pixels, encoding)).decode()}
                    query = self.studio("add", **payload)["item"]
                    candidates = [
                        x
                        for x in self.studio("search", asset_id=query["id"])["items"]
                        if x["id"].startswith("R")
                    ]
                    self.assertEqual(len(candidates), 6)
                    self.assertNotEqual(candidates[0]["sha256"], query["sha256"])
                    self.assertEqual(candidates[0]["id"], item["id"])
                    seen += 1
        self.assertEqual(seen, 24)

    def test_licensed_reference_works_without_prompt(self):
        uid = self.studio("add", **self.sample)["item"]["id"]
        job = dict(
            author="maker", kind="jewelry", seed=207, palette="lagoon", ratio=0.8, asset_id=uid
        )
        picks = self.studio("generate", **job)["designs"]
        self.assertEqual(len(picks), 3)
        self.assertEqual(len({p["recipe"]["values"]["count"] for p in picks}), 3)
        self.assertEqual(picks[0]["assets"], [uid])
        self.assertNotEqual(picks[0]["colors"], lib.PALETTES["lagoon"][1])
        self.assertEqual(picks[0]["recipe"], self.studio("generate", **job)["designs"][0]["recipe"])

    def test_forbid_fake_roles_and_empty_requests(self):
        info = dict(author="maker", kind="wood", seed=103, palette="iris")
        for bad in (
            {},
            {"prompt": "纹样", "author": "robot"},
            {"prompt": "潮线", "seed": True},
            {"prompt": "薄", "author": "client"},
            {"asset_id": "R01", "ratio": 2},
            {"asset_id": "R03", "scope": ["wood"]},
            {"prompt": "纹样", "kind": "other"},
            {"base": "D0001", "ratio": 0.3},
            {"prompt": "鱼", "theme": "error"},
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.studio("generate", **{**info, **bad})

    def test_parent_lineage_cannot_be_erased(self):
        payload = dict(
            author="client",
            kind="wood",
            seed=999,
            palette="chestnut",
            base="D0003",
            asset_id="R04",
            ratio=0.5,
        )
        child = self.studio("generate", **payload)["designs"][1]
        self.assertEqual(child["scope"], ["design"])
        new = self.studio("generate", **{**payload, "base": child["id"], "asset_id": "R02"})[
            "designs"
        ][0]
        self.assertEqual(new["assets"], ["R03", "R04", "R02"])
        self.assertEqual(new["scope"], ["design"])
        with self.assertRaisesRegex(ValueError, "授权"):
            self.fab("assess", design_id=new["id"], factory_id="W1", params=new["params"])
        with self.assertRaises(ValueError):
            self.fab("assess", design_id="D0006", factory_id="J1", params={}, kind="jewelry")

    def test_license_pause_blocks_work_still_allows_refund(self):
        uid = self.studio("add", **self.sample)["item"]["id"]
        d = self.studio(
            "generate", author="maker", seed=85, kind="jewelry", palette="sand", asset_id=uid
        )["designs"][0]
        valid = lib.get_design(self.db, "D0001")["params"]
        a = self.fab("assess", design_id=d["id"], params=valid, factory_id="J1")["assessment"]
        self.fab(
            "review",
            assessment_id=a["id"],
            decision="approve",
            reviewer="样件岗",
            note="尺寸与图纸审核通过",
        )
        o = self.fab(
            "order", assessment_id=a["id"], mode="custom", note="模拟吊坠", request_id="T001"
        )["order"]
        self.fab("step", order_id=o["id"], op="sheet", request_id="T002")
        self.studio("retire", asset_id=uid, reason="约定范围调整")
        with self.assertRaises(ValueError):
            lib.get_design(self.db, d["id"])
        with self.assertRaises(ValueError):
            self.fab("step", order_id=o["id"], op="dispatch", request_id="T003")
        with self.assertRaises(ValueError):
            self.fab("order", assessment_id=a["id"], mode="limited", request_id="T004")
        actions = self.fab("overview")["orders"][0]["actions"]
        self.assertEqual({a["id"] for a in actions}, {"dispute", "refund"})
        self.fab("step", order_id=o["id"], op="dispute", request_id="T005", note="撤回授权")
        o = self.fab("step", order_id=o["id"], op="refund", request_id="T006", note="同意退款")[
            "order"
        ]
        self.assertEqual((o["status"], o["escrow_cents"]), ("refunded", 0))

    def test_contest_clearance(self):
        case = self.studio("contest", entry_id="J01", approve=True)
        repeat = self.studio("contest", entry_id="J01", approve=True)
        self.assertEqual(case["item"]["id"], repeat["item"]["id"])
        self.assertEqual(case["item"]["scope"], ["design"])
        self.assertTrue(repeat["replayed"])
        for key, ok in [("J01", False), ("J02", True), ("W01", "yes")]:
            with self.assertRaises(ValueError):
                self.studio("contest", entry_id=key, approve=ok)

    def test_svg_escapes_names(self):
        item = lib.get_design(self.db, "D0001")
        item["title"] = '<script>alert("x")</script>'
        mime, art = render(lib.fmt(item), "svg")
        self.assertEqual(mime, "image/svg+xml")
        ET.fromstring(art)
        self.assertIn(b"&lt;script&gt;", art)
        self.assertNotIn(b"<script>", art)
        self.assertNotIn(b"href=", art)

    def test_all_families_raster_and_svg(self):
        found = set()
        for text, theme in zip(
            ["tall wave", "玉兰花瓣", "北斗星芒", "山谷石林", "scallop", "bridge"],
            KINDS,
            strict=True,
        ):
            item = infer(text, 193)
            self.assertEqual(item["theme"], theme)
            art = panel(item)
            found.add(art.image(146).tobytes())
            ET.fromstring(art.svg(text))
            self.assertTrue(all(0 <= a <= 1 for a in item["values"].values()))
        self.assertEqual(len(found), 6)
