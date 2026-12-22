import math
import re
import secrets
from functools import wraps
from urllib.parse import urlsplit

from flask import (Blueprint, abort, current_app, flash, jsonify, redirect,
                   render_template, request, send_from_directory, session, url_for)

from crawler import job
from model.models import User

main = Blueprint("main", __name__)

STATE_LABELS = {"ok": "正常", "warn": "注意", "error": "表示できない", "none": "未巡回"}


def state_of(site):
    return site["result"]["state"] if site["result"] else "none"


def store():
    return current_app.extensions["sites"]


@main.before_request
def check_token():
    """フォームの送信は、セッションのトークンと一致するものだけ受け付ける。"""
    session.setdefault("token", secrets.token_hex(16))
    if request.method == "POST":
        sent = request.form.get("token", "")
        if not secrets.compare_digest(sent.encode(), session["token"].encode()):
            abort(400)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "loginUser" not in session:
            return redirect(url_for("main.index"))
        return view(*args, **kwargs)
    return wrapped


@main.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        if "loginUser" in session:
            return redirect(url_for("main.sites"))
        return render_template("index.html")

    login_info = User.get_login_info()
    if (request.form.get("email") == login_info.email
            and request.form.get("password") == login_info.password):
        session["loginUser"] = login_info.email
        return redirect(url_for("main.sites"))
    flash("メールアドレスかパスワードが違います。")
    return redirect(url_for("main.index"))


@main.route("/main")
@login_required
def sites():
    # 状態を先に読む。逆順だと、間に巡回が終わったとき古い結果のまま表示が止まる
    status = job.status()
    all_sites = store().all()
    selected = request.args.get("state")
    if selected not in STATE_LABELS:
        selected = None
    return render_template(
        "sites.html",
        sites=[s for s in all_sites if selected in (None, state_of(s))],
        total=len(all_sites),
        counts={key: sum(state_of(s) == key for s in all_sites) for key in STATE_LABELS},
        labels=STATE_LABELS,
        selected=selected,
        last_checked=max((s["result"]["checked_at"] for s in all_sites if s["result"]), default=""),
        status=status,
    )


ISSUE_LABELS = {"open": "表示できない", "console": "エラーログ", "links": "リンク切れ"}


def issues_of(site):
    """サイトの直近の結果にある問題の種類を返す。"""
    r = site["result"]
    if not r:
        return set()
    found = set()
    if r["error"] or r["status"] >= 400:
        found.add("open")
    if r["console_errors"]:
        found.add("console")
    if r["broken_links"]:
        found.add("links")
    return found


@main.route("/errors")
@login_required
def errors():
    status = job.status()
    all_sites = store().all()
    # 表示できないサイトを先に、同じ状態の中では登録順に並べる
    entries = sorted(
        ((s, kinds) for s in all_sites if (kinds := issues_of(s))),
        key=lambda e: state_of(e[0]) != "error")
    selected = request.args.get("kind")
    if selected not in ISSUE_LABELS:
        selected = None
    return render_template(
        "errors.html",
        entries=[(s, k) for s, k in entries if selected in (None, *k)],
        problem_total=len(entries),
        counts={key: sum(key in k for _, k in entries) for key in ISSUE_LABELS},
        issue_labels=ISSUE_LABELS,
        labels=STATE_LABELS,
        selected=selected,
        total=len(all_sites),
        checked=sum(bool(s["result"]) for s in all_sites),
        last_checked=max((s["result"]["checked_at"] for s in all_sites if s["result"]), default=""),
        status=status,
    )


@main.route("/sites", methods=["POST"])
@login_required
def add_site():
    url = request.form.get("url", "").strip()
    try:
        parts = urlsplit(url)
        valid = parts.scheme in ("http", "https") and bool(parts.hostname)
    except ValueError:
        valid = False
    try:
        wait = float(request.form.get("wait") or 2)
    except ValueError:
        wait = 2
    wait = min(max(wait, 0), 30) if math.isfinite(wait) else 2

    if not valid:
        flash("URL は http:// か https:// から入力してください。")
    elif not store().add(request.form.get("name", "").strip() or parts.hostname, url, wait):
        flash("その URL は登録済みです。")
    return redirect(url_for("main.sites"))


@main.route("/sites/<int:site_id>/delete", methods=["POST"])
@login_required
def delete_site(site_id):
    if job.status()["running"]:
        flash("巡回が終わってから削除してください。")
    else:
        store().delete(site_id)
        (current_app.config["SHOTS_DIR"] / f"{site_id}.png").unlink(missing_ok=True)
    return redirect(url_for("main.sites"))


@main.route("/crawl", methods=["POST"])
@login_required
def crawl():
    site_id = request.form.get("site_id", type=int)
    targets = [s for s in store().all() if site_id is None or s["id"] == site_id]
    if not job.start(targets, store(), current_app.config["SHOTS_DIR"]):
        flash("巡回を始められませんでした。サイトが未登録か、すでに巡回中です。")
    # エラー一覧から巡回したときは、エラー一覧に戻る
    back = "main.errors" if request.form.get("back") == "main.errors" else "main.sites"
    return redirect(url_for(back))


@main.route("/status")
@login_required
def status():
    return jsonify(job.status())


@main.route("/shots/<int:site_id>.png")
@login_required
def shot(site_id):
    site = store().get(site_id) or abort(404)
    name = re.sub(r'[\\/:*?"<>|\s]+', "-", site["name"])
    return send_from_directory(
        current_app.config["SHOTS_DIR"], f"{site_id}.png",
        as_attachment="download" in request.args, download_name=f"{name}.png", max_age=0)


@main.route("/logout", methods=["GET", "POST"])
def logout():
    if request.method == "GET":
        return render_template("logout.html")
    session.pop("loginUser", None)
    return redirect(url_for("main.index"))
