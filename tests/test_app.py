"""手元に小さなサイトを立て、登録から巡回までを本物の Chrome で確かめる。"""
import re
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from app import create_app  # noqa: E402

PAGES = {
    "/good": '<title>Good</title><a href="/good#x">a</a><a href="mailto:a@example.com">m</a>',
    "/bad": '<title>Bad</title><a href="/none">x</a><a href="/private">p</a><script>throw new Error("boom")</script>',
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = PAGES.get(self.path, "").encode()
        self.send_response(200 if body else 403 if self.path == "/private" else 404)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        if self.command == "GET":
            self.wfile.write(body or b"error")

    do_HEAD = do_GET

    def log_message(self, *args):
        pass


@pytest.fixture
def base():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture
def app(tmp_path, monkeypatch):
    # .env のアカウントに左右されないよう、テスト用の値を決めておく
    monkeypatch.setenv("LOGIN_EMAIL", "demo@example.com")
    monkeypatch.setenv("LOGIN_PASSWORD", "demo1234")
    return create_app(tmp_path)


def token(client):
    return re.search(r'name="token" value="(\w+)"', client.get("/logout").text)[1]


def post(client, path, **data):
    return client.post(path, data={"token": token(client), **data}, follow_redirects=True)


@pytest.fixture
def client(app):
    c = app.test_client()
    post(c, "/", email="demo@example.com", password="demo1234")
    return c


def test_login_is_required(app):
    c = app.test_client()
    for path in ("/main", "/errors", "/status", "/shots/1.png"):
        assert c.get(path).status_code == 302
    assert "違います" in post(c, "/", email="demo@example.com", password="x").text
    assert c.get("/main").status_code == 302


def test_errors_page_before_crawl(client):
    assert "サイトが登録されていません" in client.get("/errors").text
    post(client, "/sites", url="https://example.com")
    assert "巡回すると" in client.get("/errors").text


def test_post_without_token_is_rejected(client):
    assert client.post("/sites", data={"url": "https://example.com"}).status_code == 400


def test_add_validation(app, client):
    for url in ("file:///etc/passwd", "javascript:alert(1)", "http://", "http://["):
        assert "から入力してください" in post(client, "/sites", url=url).text
    post(client, "/sites", url="https://example.com", wait="nan")
    assert "登録済み" in post(client, "/sites", url="https://example.com").text
    sites = app.extensions["sites"].all()
    assert [(s["name"], s["wait"]) for s in sites] == [("example.com", 2)]


def test_crawl(app, client, base):
    for path in ("/good", "/bad", "/missing"):
        post(client, "/sites", url=base + path, name=path, wait="0.5")
    post(client, "/sites", url="http://127.0.0.1:1/", name="down", wait="0")
    with socket.socket() as sock:  # 空いていて、誰も待ち受けていないポート
        sock.bind(("127.0.0.1", 0))
        closed = sock.getsockname()[1]
    post(client, "/sites", url=f"http://127.0.0.1:{closed}/", name="closed", wait="0")
    post(client, "/crawl")
    for _ in range(120):
        if not client.get("/status").json["running"]:
            break
        time.sleep(0.5)
    assert client.get("/status").json["error"] == ""

    good, bad, missing, down, closed = [s["result"] for s in app.extensions["sites"].all()]
    assert (good["state"], good["status"], good["links_checked"]) == ("ok", 200, 1)
    assert bad["state"] == "warn"
    assert any("boom" in e for e in bad["console_errors"])
    assert [l["url"] for l in bad["broken_links"]] == [base + "/none"]  # 403 は数えない
    assert (missing["state"], missing["status"]) == ("error", 404)
    assert down["state"] == "error" and down["error"]
    assert closed["state"] == "error" and closed["error"]

    assert client.get("/shots/1.png").data.startswith(b"\x89PNG")
    assert client.get("/shots/4.png").status_code == 404
    assert client.get("/main").text.count('class="card"') == 5
    assert client.get("/main?state=ok").text.count('class="card"') == 1
    assert client.get("/main?state=error").text.count('class="card"') == 3
    # エラー一覧には問題のあるサイトだけ、表示できないものから並ぶ
    page = client.get("/errors").text
    assert page.count('class="issue"') == 4
    assert page.index("/missing") < page.index(base + "/bad")
    assert ">Good<" not in page and base + "/good<" not in page
    assert "boom" in page and base + "/none" in page
    assert client.get("/errors?kind=links").text.count('class="issue"') == 1
    assert client.get("/errors?kind=open").text.count('class="issue"') == 3
    assert "boom" not in client.get("/errors?kind=links").text
    # エラー一覧から巡回すると、エラー一覧に戻る
    back = client.post("/crawl", data={"token": token(client), "site_id": 2, "back": "main.errors"})
    assert back.headers["Location"].endswith("/errors")
    for _ in range(60):
        if not client.get("/status").json["running"]:
            break
        time.sleep(0.5)

    post(client, "/sites/1/delete")
    assert len(app.extensions["sites"].all()) == 4
    assert not (app.config["SHOTS_DIR"] / "1.png").exists()
