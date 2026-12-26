"""Real HTTP checks, served from a fresh database with no external calls."""

import concurrent.futures
import http.client
import json
import re
import unittest
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

from scripts.browser_review import instance
from tests.test_rights import source


class LocalClient(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = instance()
        cls.origin = cls.app.__enter__()
        cls.port = urlsplit(cls.origin).port
        conn = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=15)
        conn.request("GET", "/")
        resp = conn.getresponse()
        cls.cookie = resp.getheader("Set-Cookie").split(";")[0]
        resp.read()
        conn.close()

    @classmethod
    def tearDownClass(cls):
        cls.app.__exit__(None, None, None)

    def request(self, path, data=None, status=200, headers=None, anonymous=False, head=False):
        base = {} if anonymous else {"Cookie": self.cookie}
        post = data is not None
        if post:
            base.update(
                {
                    "Origin": self.origin,
                    "Content-Type": "application/json",
                    "X-Tide-Action": "lab-v1",
                }
            )
            if not isinstance(data, bytes):
                data = json.dumps(data, ensure_ascii=False).encode("utf-8")
        base.update(headers or {})
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        try:
            conn.request("POST" if post else "HEAD" if head else "GET", path, data, base)
            r = conn.getresponse()
            b = r.read()
            self.assertEqual(r.status, status, (path, r.status, b[:160]))
            if "application/json" in r.getheader("Content-Type", "") and not head:
                return json.loads(b)
            return b, dict(r.getheaders())
        finally:
            conn.close()


class LocalAcceptance(LocalClient):
    def test_loopback_and_authentication(self):
        self.assertEqual(self.request("/health", anonymous=True)["status"], "ok")
        self.request("/api/studio/overview", {}, 403, anonymous=True)
        self.request("/api/harbor/overview", {}, 403, anonymous=True)
        self.request("/api/forge/overview", {}, 403, headers={"Origin": "https://external.invalid"})
        self.request("/api/forge/overview", {}, 403, headers={"X-Tide-Action": ""})
        self.request("/api/forge/overview", {}, 403, headers={"Sec-Fetch-Site": "cross-site"})
        self.request("/", status=403, headers={"Host": "demo.invalid"})
        self.request("/art/R01.png", status=403, anonymous=True)
        for a in (
            "/../server.py",
            "/web/../server.py",
            "/web/%2E%2E/server.py",
            "/local/lab.sqlite3",
            "/story/../studio/model.json",
            "/web/",
            "/manual/../README.md",
            "/art/invalid",
        ):
            self.request(a, status=404)

    def test_input_limits_and_unknown_fields(self):
        self.request("/api/studio/add", {"title": "不完整"}, 422)
        self.request("/api/studio/overview", {"arbitrary": "ignored?"}, 422)
        self.request("/api/studio/overview", b'{"offset":12,"offset":17}', 400)
        self.request("/api/studio/overview", b'{"offset":1e9999}', 400)
        self.request("/api/studio/overview", b'{"offset":NaN}', 400)
        self.request("/api/studio/overview", b'{"a":"\\ud800"}', 400)
        self.request("/api/studio/overview", b"{}", 415, headers={"Content-Type": "text/plain"})
        self.request("/api/forge/design_ref", {}, 422)
        self.request(
            "/api/forge/assess", {"factory_id": "J1", "params": {}, "design_id": "D1000"}, 422
        )
        self.request(
            "/api/harbor/inquire", {"consent": True, "channel": "event"}, 422, anonymous=True
        )

    def test_contest_scope_cannot_expand(self):
        a = self.request("/api/studio/contest", {"entry_id": "W01", "approve": True})["item"]
        self.assertEqual(a["scope"], ["design"])
        self.request(
            "/api/studio/contest",
            {"entry_id": "W01", "approve": True, "scope": ["wood", "design"]},
            422,
        )
        c = self.request(
            "/api/studio/generate",
            {
                "author": "client",
                "kind": "wood",
                "palette": "sand",
                "seed": 47,
                "asset_id": a["id"],
            },
        )
        d = c["designs"][0]
        self.request(
            "/api/forge/assess", dict(design_id=d["id"], factory_id="W1", params=d["params"]), 422
        )

    def test_public_metadata_and_routing(self):
        for kind in ("wood", "jewelry", "apparel", "wellness", "carving", "heritage"):
            for lang in ("zh", "en"):
                page = "/export/" + kind + "/" + lang
                for focus in ("", "/custom", "/quote"):
                    data, _ = self.request(page + focus, anonymous=True)
                    text = data.decode()
                    self.assertIn(
                        f'<link rel="canonical" href="{self.origin}{page + focus}">', text
                    )
                    self.assertIn(
                        f'<meta property="og:image" content="{self.origin}/web/img/{kind}.jpg">',
                        text,
                    )
                    self.assertIn('<meta name="description" content="', text)
                    self.assertIn('hreflang="zh-Hans"', text)
                    self.assertIn('hreflang="en"', text)
                    self.assertIn('name="consent" required', text)
                image, headers = self.request(f"/web/img/{kind}.jpg", anonymous=True)
                self.assertTrue(image.startswith(b"\xff\xd8"))
                self.assertEqual(headers["Content-Type"], "image/jpeg")

    def test_receipt_works_across_pages_but_not_across_industries(self):
        original = self.request("/api/harbor/overview", {"industry": "apparel"})
        hit = original["leads"][0]
        for ref in (hit["receipt"], hit["customer"].lower(), str(hit["id"])):
            request = dict(industry="apparel", limit=1, offset=100, record=ref)
            single = self.request("/api/harbor/overview", request)
            self.assertEqual(single["leads"], [hit])
            self.assertEqual(single["metrics"], original["metrics"])
            self.assertEqual(
                self.request("/api/harbor/overview", dict(request, industry="carving"))["leads"], []
            )
        self.request("/api/harbor/overview", dict(request, record="A0005"), 422)

    def test_public_to_internal(self):
        for kind, expected in (("jewelry", "常规"), ("wood", "优先")):
            body = dict(
                industry=kind,
                lang="en",
                market="EU",
                quantity=60,
                topic="sample",
                consent=True,
                request_id="intro-pieces-" + kind,
            )

            def post(payload):
                return self.request("/api/harbor/inquire", payload, anonymous=True)

            first = post(body)
            self.assertEqual(first, post(body))
            self.request("/api/harbor/inquire", dict(body, quantity=119), 422, anonymous=True)
            for change in ({"consent": False}, {"email": "not-collected"}, {"channel": "referral"}):
                self.request("/api/harbor/inquire", {**body, **change}, 422, anonymous=True)
            payload = {"industry": kind, "lead_id": first["lead_id"]}
            history = self.request("/api/harbor/history", payload)
            self.assertEqual(history["lead"]["channel"], "site")
            self.assertEqual(history["lead"]["priority"], expected)
            self.assertEqual(len(history["events"]), 1)
            for op in ("follow", "quote", "win"):
                result = self.request("/api/harbor/advance", dict(**payload, action=op))
            self.assertEqual(
                (result["lead"]["stage"], result["metrics"]["leads"], result["metrics"]["won"]),
                ("won", 4, 2),
            )
            self.assertEqual(len(self.request("/api/harbor/history", payload)["events"]), 4)

    def test_review_gate_and_retries(self):
        data = {
            "kind": "jewelry",
            "author": "maker",
            "prompt": "海浪",
            "seed": 2026,
            "palette": "lagoon",
        }
        d = self.request("/api/studio/generate", data)["designs"][0]
        self.request(
            "/api/forge/assess",
            {"params": d["params"], "design_id": d["id"], "factory_id": "J1", "kind": "wood"},
            422,
        )
        base = self.request("/api/forge/overview", {})["samples"][0]
        a = self.request(
            "/api/forge/assess",
            {"params": base["params"], "design_id": d["id"], "factory_id": "J1"},
        )["assessment"]
        self.assertEqual(a["design_title"], d["title"])
        req = {
            "assessment_id": a["id"],
            "mode": "custom",
            "note": "留白到边框",
            "request_id": "order-single",
        }
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
            results = list(pool.map(lambda _: self.request("/api/forge/order", req), range(5)))
        self.assertEqual(sum(not x["replayed"] for x in results), 1)
        order = results[0]["order"]
        step = dict(order_id=order["id"], op="sheet", request_id="step-single")
        self.request("/api/forge/step", step)
        dispatch = dict(step, op="dispatch", request_id="step-release")
        self.request("/api/forge/step", dispatch, 422)
        self.request(
            "/api/forge/review",
            dict(
                assessment_id=a["id"],
                decision="approve",
                reviewer="工艺审核",
                note="余壁及镶爪尺寸已确认",
            ),
        )
        r = self.request("/api/forge/step", dispatch)
        self.assertEqual(r["order"]["status"], "producing")
        self.assertTrue(self.request("/api/forge/step", dispatch)["replayed"])
        self.assertEqual(len(self.request("/api/forge/overview", {})["orders"]), 1)

    def test_images_and_origin(self):
        uid = self.request("/api/studio/add", source())["item"]["id"]
        raw, headers = self.request("/art/" + uid + ".png")
        self.assertEqual(headers["Content-Type"], "image/png")
        self.assertNotIn(b"strip-this", raw)
        for style, mime in (
            ("flat", "image/png"),
            ("thumb", "image/jpeg"),
            ("svg", "image/svg+xml"),
            ("product", "image/jpeg"),
        ):
            data, headers = self.request("/design/D0001/" + style)
            self.assertEqual(headers["Content-Type"], mime)
            self.assertGreater(len(data), 1000)
        self.request("/api/studio/retire", dict(asset_id=uid, reason="新演练中停止授权"))
        self.request("/art/" + uid + ".png", status=422)

    def test_video_seek(self):
        path = "/story/bay-lanterns.mp4"
        _, head = self.request(path, head=True)
        self.assertGreater(int(head["Content-Length"]), 1000)
        data, headers = self.request(path, status=206, headers={"Range": "bytes=0-31"})
        self.assertEqual(len(data), 32)
        self.assertIn(b"ftyp", data)
        self.assertIn("bytes 0-31/", headers["Content-Range"])
        self.request(path, status=416, headers={"Range": "bytes=500-40"})


class Documentation(LocalClient):
    def test_in_app_reading_and_examples(self):
        for doc in [
            "README",
            "docs/API",
            "docs/ACCEPTANCE",
            "docs/DESIGN",
            "docs/DEPLOY",
            "docs/NOTICE",
            "forge/README",
            "harbor/FDE",
            "harbor/PROFILE",
            "story/character-bible",
            "story/README",
            "story/storyboard",
            "story/verification",
            "story/rights/review",
            "story/rights/products",
            "story/rights/license",
            "designkit/README",
            "designkit/OPERATIONS",
            "designkit/HANDOFF",
            "designkit/FORMS",
        ]:
            raw, head = self.request("/manual/" + doc + ".md")
            self.assertEqual(head["Content-Type"], "text/plain; charset=utf-8")
            self.assertTrue(raw.decode().lstrip().startswith("#"))
        guide = self.request("/manual/docs/API.md")[0].decode()
        params = json.loads(re.search(r"--data '([^']+)'", guide)[1])
        result = self.request("/api/forge/assess", params)["assessment"]
        self.assertEqual([x["id"] for x in result["issues"]], ["MJ13"])
        self.assertEqual(result["suggested_params"]["prong_mm"], 0.5)
        self.assertIn("J2", [x["id"] for x in result["alternatives"]])
        seed, inquiry = [json.loads(v) for v in re.findall(r"`{3}json\n(.*?)\n`{3}", guide, re.S)]
        created = self.request("/api/studio/generate", seed)["designs"]
        self.assertEqual(len(created), 3)
        self.assertTrue(
            all(r["kind"] == "wood" and sorted(r["assets"]) == ["R01", "R02"] for r in created)
        )
        receipt = self.request("/api/harbor/inquire", inquiry, anonymous=True)
        self.assertRegex(receipt["receipt"], r"^R\d+$")

    def test_supplied_master_and_poster(self):
        story = Path(__file__).resolve().parents[1] / "story"
        with (story / "bay-lanterns.mp4").open("rb") as stream:
            digest = sha256()
            for block in iter(lambda: stream.read(1048576), b""):
                digest.update(block)
        self.assertEqual(
            digest.hexdigest(), "168701d34a0276ac8049a9f10d6916b9e67c674dfb6a6188b9df61e435b630ea"
        )
        self.assertTrue(self.request("/story/assets/poster.jpg")[0].startswith(b"\xff\xd8"))


class InquiryMatrix(LocalClient):
    def test_six_profiles_two_languages_three_topics(self):
        created = set()
        events = 0
        for industry in ("wood", "jewelry", "apparel", "wellness", "carving", "heritage"):
            for lang in ("zh", "en"):
                for topic in ("sample", "quote", "custom"):
                    with self.subTest(industry=industry, lang=lang, topic=topic):
                        page, _ = self.request(f"/export/{industry}/{lang}/{topic}", anonymous=True)
                        self.assertIn(f'data-industry="{industry}"'.encode(), page)
                        b = dict(
                            industry=industry,
                            lang=lang,
                            topic=topic,
                            market="EU",
                            consent=True,
                            quantity=60,
                            request_id=f"matrix-{industry}-{lang}-{topic}",
                        )
                        first = self.request("/api/harbor/inquire", b, anonymous=True)
                        self.assertEqual(
                            self.request("/api/harbor/inquire", b, anonymous=True), first
                        )
                        created.add(first["receipt"])
                        result = self.request(
                            "/api/harbor/overview", dict(industry=industry, record=first["receipt"])
                        )
                        self.assertEqual([r["id"] for r in result["leads"]], [first["lead_id"]])
                        target = dict(industry=industry, lead_id=first["lead_id"])
                        for action in ("follow", "quote", "win"):
                            self.request("/api/harbor/advance", dict(target, action=action))
                        log = self.request("/api/harbor/history", target)
                        self.assertEqual(log["lead"]["stage"], "won")
                        events += len(log["events"])
        self.assertEqual((len(created), events), (36, 144))


if __name__ == "__main__":
    unittest.main()
