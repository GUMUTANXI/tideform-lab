"""Optional interactive acceptance replay. Uses a temporary database and local HTTP only."""

import argparse
import base64
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path

from server import LocalServer, prepare
from tests.test_rights import source


@contextmanager
def instance():
    with tempfile.TemporaryDirectory(prefix="tf-lab-") as folder:
        store = Path(folder) / "demo.sqlite3"
        prepare(store)
        with LocalServer("127.0.0.1", 0, store) as server:
            task = threading.Thread(target=server.serve_forever, daemon=True)
            task.start()
            try:
                yield f"http://127.0.0.1:{server.server_port}"
            finally:
                server.shutdown()
                task.join(3)


class LabUser:
    def __init__(self, page, host, out):
        self.p = page
        self.host = host
        self.out = out
        self.errors = []
        self.l = page.locator
        page.set_default_timeout(7800)
        page.on("pageerror", lambda exc: self.errors.append(str(exc)))
        page.on(
            "response",
            lambda r: self.errors.append(f"{r.status}: {r.url}") if r.status >= 400 else None,
        )
        page.goto(host + "/", wait_until="networkidle")
        self.l("#compose").wait_for()

    def fit(self, p=None):
        p = p or self.p
        measured = p.evaluate("[document.body.scrollWidth,innerWidth]")
        if measured[0] > measured[1] + 1:
            raise ValueError(f"Horizontal overflow on {p.url}: {measured}")
        if self.errors:
            raise RuntimeError(self.errors)

    def photograph(self, name, p=None):
        p = p or self.p
        p.evaluate("""async () => {
          await document.fonts.ready;
          await Promise.all([...document.images].filter(i=>i.loading!=='lazy').map(i=>i.decode()));
        }""")
        self.fit(p)
        if self.out:
            self.out.mkdir(exist_ok=True, parents=True)
            p.screenshot(
                path=self.out / (name + ".jpg"),
                quality=91,
                full_page=True,
                style="#toast{visibility:hidden} *{transition:none!important}",
            )

    def click(self, action, val=None):
        query = f'[data-do="{action}"]'
        if val is not None:
            query += f'[data-value="{val}"]'
        self.l(query + ":visible").first.click()

    def navigate(self, key, test):
        if self.p.viewport_size["width"] < 1021:
            self.click("menu")
        self.l('#rail nav a[href="#/' + key + '"]').click()
        self.l(test).first.wait_for()
        self.fit()

    def post(self, form, method, after=None):
        button = self.l(
            f'form[data-form="{form}"] button[type=submit], form[data-form="{form}"] button:not([type])'
        ).last
        with self.p.expect_response(lambda r: r.url.endswith("/api/" + method)) as call:
            button.click()
        res = call.value
        if res.status != 200:
            raise RuntimeError((method, res.status, res.text()))
        if after:
            self.l(after).first.wait_for()
        self.fit()
        return res.json()

    def review(self):
        self.click("review")
        self.l('input[name="reviewer"]').fill("工艺甲")
        self.l('select[name="decision"]').select_option("approve")
        self.l('#dialog textarea[name="note"]').fill("尺寸及量规核对通过")
        self.l("#dialog input[type=checkbox]").check()
        self.post("confirmReview", "forge/review")
        self.l("#dialog").wait_for(state="hidden")

    def step(self, op):
        self.click("step", op)
        self.l("#dialog input[type=checkbox]").evaluate_all("xs=>xs.forEach(x=>x.click())")
        self.l('#dialog textarea[name="note"]').fill("独立检查记录 " + op)
        result = self.post("next", "forge/step")["order"]
        self.l("#dialog").wait_for(state="hidden")
        self.p.wait_for_function(
            "value=>document.querySelector('.queue .record[aria-pressed=true] .badge')?.textContent===value",
            arg=result["status_label"],
        )
        return result

    def manufacture(self):
        self.click("assess")
        self.click("useExample", "GJ03")
        self.l('input[name="prong_mm"]').wait_for()
        self.p.wait_for_function(
            "()=>document.querySelector('input[name=prong_mm]')?.value==='0.48'"
        )
        bad = self.post("evaluate", "forge/assess", ".fault")["assessment"]
        assert bad["result"] == "fail" and bad["issues"][0]["id"] == "MJ13"
        self.photograph("assessment")
        self.click("fix")
        self.p.wait_for_function(
            "()=>document.querySelector('input[name=prong_mm]')?.value==='0.5'"
        )
        good = self.post("evaluate", "forge/assess", '[data-do="review"]')["assessment"]
        assert good["result"] == "pass"
        prong = self.l('input[name="prong_mm"]')
        prong.fill("0.48")
        assert self.l("#edit-notice").is_visible() and self.l("#old-result").is_visible()
        assert (
            self.l("[data-do=newOrder]").is_disabled() and self.l("[data-do=review]").is_disabled()
        )
        prong.fill("0.50")
        assert self.l("#edit-notice").is_hidden() and self.l("[data-do=newOrder]").is_enabled()
        self.click("newOrder")
        detail = self.l("#dialog .advice").inner_text()
        assert good["id"] in detail and "0.5 mm" in detail
        self.l('#dialog textarea[name="note"]').fill("背面不刻字，正面保留原纹样")
        o = self.post("placeOrder", "forge/order", '[data-do="step"][data-value="sheet"]')["order"]
        assert o["status"] == "placed" and o["amount_cents"] == 89999
        ready = self.step("sheet")
        assert (
            "复核" in ready["hold_reason"]
            and not self.l("[data-do=step][data-value=dispatch]").count()
        )
        self.review()
        for move in ("dispatch", "qc_fail", "rework", "qc_pass", "ship", "settle"):
            result = self.step(move)
        assert result["settled_cents"] == 89999 and result["escrow_cents"] == 0
        assert [n["amount_cents"] for n in result["splits"]] == [65699, 16650, 7650]
        self.photograph("order")
        self.step("dispute")
        returned = self.step("refund")
        assert returned["refunded_cents"] == 89999 and returned["settled_cents"] == 0
        print("PASS · GJ03 / second opinion / physical signoff gate / rework / split / refund")
        self.navigate("rules", "[data-do=benchmark]")
        self.click("target", "machine")
        self.click("edit", "MJ13")
        self.l('#dialog input[name="value"]').fill(".47")
        self.l('#dialog textarea[name="note"]').fill("合成量规校准记录")
        result = self.post("change", "forge/edit")
        assert result["revision"] == 2 and result["parameter"]["value"] == 0.47
        self.l("#dialog").wait_for(state="hidden")
        self.click("benchmark")
        self.l("#dialog h2").filter(has_text="24 / 24").wait_for()
        self.click("close")
        print("PASS · device edit v2 and initial 24/24 benchmark")

    def designs(self):
        self.navigate("studio", "#compose")
        self.click("role", "client")
        self.click("kind", "wood")
        self.click("palette", "sand")
        self.l("#prompt").fill("海浪 细线 空灵")
        self.click("assets")
        self.click("use", "R02")
        self.l("input[type=range]").fill("80")
        picks = self.post("make", "studio/generate")["designs"]
        assert (
            len(picks) == 3
            and sorted(picks[0]["assets"]) == ["R01", "R02"]
            and picks[0]["kind"] == "wood"
        )
        self.l(
            '[data-value="' + picks[0]["id"] + '"][data-do="variant"][aria-pressed=true]'
        ).wait_for()
        self.click("display", "flat")
        self.l(".displaybox.flat").wait_for()
        self.click("detail")
        self.l("#dialog").get_by_text("素材谱系").wait_for()
        self.fit()
        self.click("close")
        self.click("role", "maker")
        self.click("clearref")
        self.click("unbase")
        self.l("#prompt").fill("新月 桥影 水波 水平")
        drawings = self.post("make", "studio/generate")["designs"]
        assert len(drawings) == 3 and drawings[0]["recipe"]["theme"] == "arch"
        self.navigate("library", "[data-form=search]")
        self.click("upload")
        r = source()
        self.l("#dialog input[type=file]").set_input_files(
            dict(name="sample.png", mimeType="image/png", buffer=base64.b64decode(r["image"]))
        )
        for key in ("title", "source", "review"):
            self.l(f'#dialog [name="{key}"]').fill(r[key])
        self.l("#dialog button[type=submit]").click()
        assert self.l("#dialog input[name=confirmed]").evaluate("x=>!x.validity.valid")
        self.l("#dialog input[name=confirmed]").check()
        out = self.post("upload", "studio/add")["item"]
        self.l("#dialog").wait_for(state="hidden")
        assert out["scope"] == ["design"]
        self.l('select[name="asset_id"]').select_option(out["id"])
        result = self.post("search", "studio/search")
        assert result["items"][0]["similarity"] == 100
        self.click("use", out["id"])
        picks = self.post("make", "studio/generate")["designs"]
        self.l(
            '[data-value="' + picks[0]["id"] + '"][data-do="variant"][aria-pressed=true]'
        ).wait_for()
        assert picks[0]["scope"] == ["design"] and self.l('[data-do="assess"]').count() == 0
        self.click("variant", picks[1]["id"])
        self.l("#compose .base").wait_for()
        extended = self.post("make", "studio/generate")["designs"][0]
        assert extended["parent"] == picks[1]["id"] and extended["scope"] == ["design"]
        assert out["id"] in extended["assets"]
        self.l(
            '[data-do="variant"][data-value="' + extended["id"] + '"][aria-pressed=true]'
        ).wait_for()
        self.click("variant", "D0005")
        self.click("role", "client")
        self.click("role", "maker")
        locked = self.post("make", "studio/generate")["designs"][0]
        assert (
            locked["parent"] == "D0005"
            and locked["scope"] == ["design"]
            and locked["assets"] == ["R05"]
        )
        self.l(
            '[data-do="variant"][data-value="' + locked["id"] + '"][aria-pressed=true]'
        ).wait_for()
        assert self.l('[data-do="assess"]').count() == 0
        print("PASS · reference-only variation / designer and client retain original scope")
        print(
            "PASS · two design roles / reference / picture search / required approval / sampling gate"
        )

    def sales(self):
        self.navigate("site", "#siteopen")
        self.click("industry", "wood")
        self.l('#siteopen[href="/export/wood/en"]').wait_for()
        with self.p.context.expect_page() as new:
            self.l("#siteopen").click()
        site = new.value
        site.wait_for_load_state()
        assert (
            site.locator("link[rel=canonical]").get_attribute("href")
            == self.host + "/export/wood/en"
        )
        assert site.locator("link[hreflang]").count() == 3
        self.photograph("sample-site", site)
        assert site.locator('[name="quantity"]').input_value() == "60"
        site.locator('[name="consent"]').check()
        with site.expect_response("**/api/harbor/inquire") as call:
            site.locator('button[type="submit"]').click()
        lead = call.value.json()
        assert lead["receipt"] in site.locator("output").inner_text()
        site.close()
        self.click("crm")
        self.l(
            '[data-do="lead"][data-value="' + str(lead["lead_id"]) + '"][aria-pressed=true]'
        ).wait_for()
        self.l('[data-form="searchClient"] input').fill(lead["receipt"])
        with self.p.expect_response("**/api/harbor/overview") as search:
            self.l('[data-form="searchClient"] button').click()
        self.p.wait_for_function("()=>document.querySelectorAll('[data-do=lead]').length===1")
        assert search.value.json()["leads"][0]["receipt"] == lead["receipt"]
        for move in ("follow", "quote", "win"):
            self.click("leadMove", move)
            with self.p.expect_response("**/api/harbor/advance") as req:
                self.click("confirmMove", move)
            body = req.value.json()
            self.l("#dialog").wait_for(state="hidden")
        assert (
            body["lead"]["stage"] == "won"
            and body["metrics"]["won"] == 2
            and body["metrics"]["leads"] == 4
        )
        self.click("leadHistory")
        self.l("#dialog ol li").first.wait_for()
        assert self.l("#dialog ol li").count() == 4
        self.click("close")
        self.click("tab", "docs")
        self.l('[name="question"]').fill("同批木料应该怎么做小色板？")
        response = self.post("ask", "harbor/ask", ".answer blockquote")
        assert response["status"] == "answered" and response["citations"][0]["id"].startswith(
            "wood-"
        )
        self.photograph("harbor")
        print(
            "PASS · live English site / metadata / 60-unit request / follow / quote / win / knowledge"
        )

    def media(self):
        self.navigate("film", "#episode")
        self.photograph("episode")
        self.click("cue", "13")
        self.p.wait_for_function("()=>document.querySelector('video').currentTime>34.3")
        self.l("#episode").evaluate("v=>v.pause()")
        self.click("filmTab", "assets")
        self.click("group", "sight")
        self.l(".prop").first.wait_for()
        self.p.wait_for_function("()=>document.querySelectorAll('.prop').length===3")
        assert self.l(".prop").count() == 3
        self.navigate("festival", "[data-do=permit]")
        self.click("permit", "J01")
        with self.p.expect_response("**/api/studio/contest") as r:
            self.click("enter")
        asset = r.value.json()["item"]
        assert asset["scope"] == ["design"]
        self.l("#dialog").wait_for(state="hidden")
        self.l("#workarea").get_by_text("已登记 " + asset["id"]).first.wait_for()
        self.fit()
        print("PASS · film seek / asset filter / contest clearance")


def run(browser, width, out):
    with instance() as host:
        page = browser.new_page(
            viewport={"width": width, "height": 930 if width >= 800 else 815}, locale="zh-CN"
        )
        try:
            tester = LabUser(page, host, out)
            tester.photograph("studio")
            tester.manufacture()
            tester.designs()
            tester.sales()
            tester.media()
            print("PASS · viewport", width)
        except Exception:
            if out:
                out.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=out / "error.jpg", full_page=True)
            raise
        finally:
            page.close()


def main():
    from playwright.sync_api import sync_playwright

    cli = argparse.ArgumentParser()
    cli.add_argument("--chromium")
    cli.add_argument("--out", type=Path)
    cli.add_argument("--widths", type=int, nargs="+", default=[1366, 390, 320])
    args = cli.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium, headless=True)
        try:
            for width in args.widths:
                run(browser, width, args.out / str(width) if args.out else None)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
