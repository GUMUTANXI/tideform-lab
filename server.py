"""Local-first HTTP adapter. One trusted operator, synthetic transactions only."""

import argparse
import json
import mimetypes
import re
import secrets
import sqlite3
import sys
import threading
from contextlib import closing, contextmanager
from functools import lru_cache
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import designkit
import forge
import harbor
from studio import rights
from studio.material import still
from studio.motifs import panel
from studio.site import showcase
from studio.vision import encode

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
BODY_LIMIT = 2_860_000
DRAW_LIMIT = threading.BoundedSemaphore(2)
PAGES = {
    "story": [
        "assets/poster.jpg",
        "assets/zhaowan.svg",
        "assets/tinghui.svg",
        "assets/tide-lock.svg",
        "assets/inlay.png",
        "assets/tinghui-signal.svg",
        "assets/zhaowan-signal.svg",
        "assets/tinghui-reach.svg",
        "assets/zhaowan-reach.svg",
        "assets/lantern.svg",
        "assets/ear-petal.svg",
        "assets/open-ring.svg",
        "assets/packet.svg",
        "assets/board.jpg",
        "assets/zhaowan-guide.jpg",
        "assets/tinghui-guide.jpg",
        "bay-lanterns.mp4",
        "subtitles.zh.srt",
        "subtitles.en.srt",
        "episode.json",
    ]
}
READS = {"overview", "search", "ask", "site", "history", "benchmark"}


@contextmanager
def connect(path, write=False):
    with closing(sqlite3.connect(path, timeout=12, isolation_level=None)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        try:
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise


def prepare(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with connect(path, True) as db:
        rights.init(db)
        forge.init(db)
        harbor.init(db)


def workshop(db, action, payload):
    if action == "assess":
        rights.fields(payload, ("design_id", "factory_id", "params"))
        design = rights.get_design(db, payload["design_id"], True)
        payload = {**payload, "kind": design["kind"], "design_title": design["title"]}
    elif action in ("order", "review", "step"):
        # Always check the original lineage inside the same locked transaction.
        # Open disputes and unwind payments even after a license has been withdrawn.
        ref = forge.design_ref(
            db,
            **(
                {"order_id": payload.get("order_id")}
                if action == "step"
                else {"assessment_id": payload.get("assessment_id")}
            ),
        )
        if action != "step" or payload.get("op") not in ("dispute", "refund"):
            item = rights.get_design(db, ref["design_id"], True)
            if item["kind"] != ref["kind"]:
                raise ValueError("设计品类变更，需重新评估")
    result = forge.run(db, action, payload)
    if action == "overview":
        blocked = set()
        for row in result["assessments"]:
            try:
                rights.get_design(db, row["design_id"], True)
            except ValueError as exc:
                row.update(hold_reason=str(exc), orderable=False)
                blocked.add(row["id"])
        for order in result["orders"]:
            if order["assessment_id"] in blocked:
                order.update(
                    hold_reason="素材已停用，请处理争议或退款",
                    actions=[a for a in order["actions"] if a["id"] in ("dispute", "refund")],
                )
    return result


def handle(db, module, action, body):
    if not isinstance(body, dict):
        raise ValueError("请求必须为 JSON 对象")
    if module == "studio":
        return rights.run(db, action, body)
    if module == "forge":
        return workshop(db, action, body)
    if module == "harbor":
        if action == "inquire":
            rights.fields(
                body, ("industry", "lang", "market", "topic", "quantity", "consent", "request_id")
            )
            return harbor.run(db, action, {**body, "channel": "site"})
        if action in ("overview", "site", "ask", "history", "advance"):
            return harbor.run(db, action, body)
    if module == "festival" and action == "overview":
        rights.fields(body, ())
        data = designkit.overview()
        data["permits"] = {k: designkit.payload(k) for k in data["winners"]}
        data["registrations"] = {r[0]: r[1] for r in db.execute("SELECT id,asset FROM tf_entries")}
        return data
    raise ValueError("未定义的接口")


@lru_cache(maxsize=42)
def render(data, style):
    design = json.loads(data)
    spec = design["recipe"]
    colors = design["colors"]
    with DRAW_LIMIT:
        if style == "svg":
            return "image/svg+xml", panel(spec).svg(
                design["title"] + " · 仅供概念演示", colors
            ).encode()
        if style == "flat":
            return "image/png", encode(panel(spec).image(812, colors))
        if style == "thumb":
            return "image/jpeg", encode(panel(spec).image(238, colors), "JPEG")
        if style == "product":
            return "image/jpeg", encode(still(spec, colors, design["kind"]), "JPEG")
        raise ValueError("没有这种预览")


def unique(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("存在重复字段")
    return values


def number(s):
    val = float(s)
    if not -1e12 < val < 1e12:
        raise ValueError("数值异常")
    return val


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 32

    def __init__(self, host, port, db):
        self.store = db
        self.token = secrets.token_urlsafe(32)
        super().__init__((host, port), Lab)


class Lab(BaseHTTPRequestHandler):
    server_version = "Tideform/1"
    sys_version = ""

    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def log_message(self, *args):
        return

    def reply(self, status, data, mime, *, extra=None, full=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(full if full is not None else len(data)))
        self.send_header("Cache-Control", "private, no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' blob:; style-src 'self' 'unsafe-inline'; script-src 'self'; object-src 'none'; connect-src 'self'; media-src 'self'; base-uri 'none'; frame-ancestors 'self'; form-action 'self'",
        )
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def json(self, result, status=200):
        return self.reply(status, rights.fmt(result).encode(), "application/json; charset=utf-8")

    def fail(self, status, reason):
        return self.json({"error": reason}, status)

    def host(self):
        hosts = self.headers.get_all("Host", [])
        if len(hosts) != 1:
            return None
        if not re.fullmatch(r"(?:127\.0\.0\.1|localhost|\[::1\])(?::\d{1,5})?", hosts[0]):
            return None
        return "http://" + hosts[0]

    def member(self):
        jar = SimpleCookie()
        try:
            jar.load(self.headers.get("Cookie", ""))
        except CookieError:
            return False
        entry = jar.get("tf_local")
        return bool(
            entry
            and entry.value.isascii()
            and secrets.compare_digest(entry.value, self.server.token)
        )

    def guard(self, write):
        here = self.host()
        if not here:
            return False
        if self.headers.get("Sec-Fetch-Site", "none") not in ("none", "same-origin"):
            return False
        if write:
            if self.headers.get_all("Origin", []) != [here]:
                return False
            if self.headers.get("X-Tide-Action") != "lab-v1":
                return False
        return True

    def file(self, path, *, admin=False, mime=None):
        if not path.is_file() or path.is_symlink():
            return self.fail(404, "文件不存在")
        total = path.stat().st_size
        start, end = 0, total - 1
        extra = {}
        mime = mime or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if mime.startswith("text/"):
            mime += "; charset=utf-8"
        if admin:
            extra["Set-Cookie"] = f"tf_local={self.server.token}; HttpOnly; SameSite=Strict; Path=/"
        status = 200
        if mime == "video/mp4":
            extra["Accept-Ranges"] = "bytes"
            if self.headers.get("Range"):
                match = re.fullmatch(r"bytes=(\d{1,12})-(\d{0,12})", self.headers["Range"])
                if not match:
                    return self.reply(416, b"", mime, extra={"Content-Range": f"bytes */{total}"})
                start = int(match[1])
                if match[2]:
                    end = min(end, int(match[2]))
                if start > end:
                    return self.reply(416, b"", mime, extra={"Content-Range": f"bytes */{total}"})
                status = 206
                extra["Content-Range"] = f"bytes {start}-{end}/{total}"
        size = end - start + 1
        if self.command == "HEAD":
            return self.reply(status, b"", mime, extra=extra, full=size)
        if mime != "video/mp4":
            return self.reply(status, path.read_bytes(), mime, extra=extra)
        self.reply(status, b"", mime, extra=extra, full=size)
        with path.open("rb") as f:
            f.seek(start)
            while size > 0:
                chunk = f.read(min(size, 128 * 1024))
                if not chunk:
                    break
                self.wfile.write(chunk)
                size -= len(chunk)

    def fetch(self):
        path = urlsplit(self.path).path
        if path == "/health":
            return self.json({"status": "ok"})
        if path == "/":
            return self.file(WEB / "index.html", admin=True)
        if re.fullmatch(r"/web/(?:img/)?[a-zA-Z0-9_-]+\.(?:css|js|png|jpg|svg|webp)", path):
            return self.file(ROOT / path[1:])
        if path.startswith("/story/") and path[7:] in PAGES["story"]:
            return self.file(ROOT / path[1:])
        if route := re.fullmatch(r"/export/([a-z]{3,16})/(en|zh)(?:/(quote|sample|custom))?", path):
            with connect(self.server.store) as db:
                page = harbor.run(
                    db, "site", dict(industry=route[1], lang=route[2], focus=route[3] or "sample")
                )
            return self.reply(200, showcase(page, self.host()).encode(), "text/html; charset=utf-8")
        if not self.member():
            return self.fail(403, "请从本机工作台进入")
        if route := re.fullmatch(
            r"/manual/((?:(?:docs|forge|story|story/rights|designkit|harbor|studio)/)?[a-zA-Z0-9_-]+\.md)",
            path,
        ):
            return self.file(ROOT / route[1], mime="text/plain")
        if m := re.fullmatch(r"/art/([UR]\d{2,9})\.png", path):
            with connect(self.server.store) as db:
                rights.entry(db, m[1])
                png = db.execute("SELECT pixels FROM tf_assets WHERE id=?", (m[1],)).fetchone()[0]
            return self.reply(200, png, "image/png")
        if m := re.fullmatch(r"/design/(D\d{4,10})/(product|flat|svg|thumb)", path):
            with connect(self.server.store) as db:
                item = rights.get_design(db, m[1])
            mime, data = render(rights.fmt(item), m[2])
            extra = (
                {"Content-Disposition": f'attachment; filename="{m[1]}-concept.svg"'}
                if m[2] == "svg"
                else {}
            )
            return self.reply(200, data, mime, extra=extra)
        return self.fail(404, "没有这个页面")

    def mutate(self):
        path = urlsplit(self.path).path
        route = re.fullmatch(r"/api/(forge|studio|harbor|festival)/([a-z_]+)", path)
        if not route:
            return self.fail(404, "没有这个接口")
        if path != "/api/harbor/inquire" and not self.member():
            return self.fail(403, "请先打开工作台")
        if self.headers.get_content_type() != "application/json":
            return self.fail(415, "请发送 JSON")
        length = self.headers.get_all("Content-Length", [])
        if (
            self.headers.get("Transfer-Encoding")
            or len(length) != 1
            or not re.fullmatch(r"\d{1,7}", length[0])
        ):
            return self.fail(400, "请求长度无效")
        n = int(length[0])
        if n > BODY_LIMIT:
            return self.fail(413, "图片及授权资料超出限制")
        try:
            body = json.loads(
                self.rfile.read(n).decode("utf-8"),
                object_pairs_hook=unique,
                parse_float=number,
                parse_constant=number,
            )
            rights.fmt(body).encode()
        except (ValueError, RecursionError, UnicodeError):
            return self.fail(400, "请核对 JSON 格式与数值，避免重复字段")
        with connect(self.server.store, route[2] not in READS) as db:
            result = handle(db, route[1], route[2], body)
        return self.json(result)

    def serve(self, write):
        try:
            if not self.guard(write):
                return self.fail(403, "仅允许从本机同源页面访问")
            return self.mutate() if write else self.fetch()
        except (ConnectionError, TimeoutError):
            return
        except ValueError as exc:
            return self.fail(422, str(exc))
        except sqlite3.OperationalError:
            return self.fail(503, "本地数据暂不可用，请稍后重试")
        except Exception as exc:
            print("request failed", type(exc).__name__, file=sys.stderr)
            return self.fail(500, "内部处理失败，请检查本地数据或重试")

    def do_POST(self):
        self.serve(True)

    def do_GET(self):
        self.serve(False)

    do_HEAD = do_GET


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--db", default="local/lab.sqlite3")
    p.add_argument("--port", type=int, default=8126)
    p.add_argument("--container", action="store_true", help="container only, publish to loopback")
    opts = p.parse_args()
    prepare(opts.db)
    with LocalServer("0.0.0.0" if opts.container else "127.0.0.1", opts.port, opts.db) as host:
        print(f"潮作 · http://127.0.0.1:{host.server_port}/", flush=True)
        try:
            host.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
