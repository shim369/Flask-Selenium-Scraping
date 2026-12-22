"""登録したサイトを Selenium で順番に開き、状態を記録する。"""
import base64
import os
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from selenium import webdriver
from selenium.common.exceptions import WebDriverException

WIDTH, HEIGHT = 1280, 800
PAGE_TIMEOUT = 30
LINK_TIMEOUT = 10
RETRY_TIMEOUT = 30  # 同時に問い合わせて遅くなっただけのサーバーを、リンク切れと数えないため
MAX_LINKS = 50
USER_AGENT = "Mozilla/5.0 (compatible; Flask-Selenium-Scraping link check)"

COLLECT_JS = """
const nav = performance.getEntriesByType('navigation')[0];
const links = [...document.querySelectorAll('a[href]')]
  .map(a => a.href)
  .filter(h => typeof h === 'string' && /^https?:/.test(h))
  .map(h => h.split('#')[0]);
return {
  failed: location.protocol === 'chrome-error:',
  title: document.title,
  status: nav ? nav.responseStatus : 0,
  loadMs: nav && nav.loadEventEnd ? Math.round(nav.loadEventEnd) : null,
  links: [...new Set(links)],
};
"""


def make_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--hide-scrollbars")
    options.set_capability("goog:loggingPrefs", {"browser": "ALL"})
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        options.add_argument("--no-sandbox")  # Docker など root で動かすとき
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(PAGE_TIMEOUT)
    return driver


def check_link(url, timeout=LINK_TIMEOUT):
    """リンク切れなら理由を、問題なし・判定できないときは None を返す。"""
    code = None
    for method in ("HEAD", "GET"):  # HEAD を受け付けないサイトは GET で確かめ直す
        request = urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=timeout):
                return None
        except urllib.error.HTTPError as e:
            code = e.code
        except (OSError, ValueError):
            return "接続できません"
        except Exception:  # 応答が壊れているなど。リンク切れとは言い切れない
            return None
    # 401・403・429 などは、機械的なアクセスを断られただけかもしれないので数えない
    return f"HTTP {code}" if code in (404, 410) or code >= 500 else None


def judge(result):
    if result["error"] or result["status"] >= 400:
        return "error"
    if result["console_errors"] or result["broken_links"]:
        return "warn"
    return "ok"


def crawl_site(driver, site, shot_path):
    result = {
        "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "title": "", "status": 0, "load_ms": None, "error": "",
        "console_errors": [], "links_checked": 0, "links_found": 0, "broken_links": [],
    }
    try:
        driver.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {
            "width": WIDTH, "height": HEIGHT, "deviceScaleFactor": 2, "mobile": False,
        })
        driver.get_log("browser")  # 前のサイトのログを捨てる
        driver.get(site["url"])
        time.sleep(site["wait"])  # アニメーションや遅延表示を待つ

        page = driver.execute_script(COLLECT_JS)
        if page["failed"]:  # 例外にならず、Chrome のエラー画面が出ることがある
            raise WebDriverException("ページを開けませんでした")
        result.update(title=page["title"], status=page["status"], load_ms=page["loadMs"])
        result["console_errors"] = [
            log["message"] for log in driver.get_log("browser")
            if log["level"] == "SEVERE" and "/favicon.ico" not in log["message"]
        ]
        shot = driver.execute_cdp_cmd("Page.captureScreenshot", {"format": "png"})
        shot_path.write_bytes(base64.b64decode(shot["data"]))

        links = page["links"][:MAX_LINKS]
        with ThreadPoolExecutor(8) as pool:
            reasons = list(pool.map(check_link, links))
        # 接続できなかったものは、1件ずつ待ち時間を長くして確かめ直す
        reasons = [check_link(u, RETRY_TIMEOUT) if r == "接続できません" else r
                   for u, r in zip(links, reasons)]
        result["links_found"] = len(page["links"])
        result["links_checked"] = len(links)
        result["broken_links"] = [
            {"url": u, "reason": r} for u, r in zip(links, reasons) if r
        ]
    except WebDriverException as e:
        result["error"] = (e.msg or "ページを開けませんでした").splitlines()[0]
        shot_path.unlink(missing_ok=True)  # 古いキャプチャを今の結果に見せない
    result["state"] = judge(result)
    return result


class CrawlJob:
    """巡回を裏で1つだけ動かし、進み具合を返す。"""

    def __init__(self):
        self._lock = threading.Lock()
        self._status = {"running": False, "done": 0, "total": 0, "current": "", "error": ""}

    def status(self):
        with self._lock:
            return dict(self._status)

    def _set(self, **values):
        with self._lock:
            self._status.update(values)

    def start(self, sites, store, shots_dir):
        with self._lock:
            if self._status["running"] or not sites:
                return False
            self._status = {"running": True, "done": 0, "total": len(sites),
                            "current": sites[0]["name"], "error": ""}
        threading.Thread(target=self._run, args=(sites, store, shots_dir), daemon=True).start()
        return True

    def _run(self, sites, store, shots_dir):
        driver = None
        try:
            driver = make_driver()
            for i, site in enumerate(sites):
                self._set(done=i, current=site["name"])
                store.save_result(site["id"], crawl_site(driver, site, shots_dir / f"{site['id']}.png"))
            self._set(done=len(sites))
        except Exception as e:
            message = str(e).splitlines()[0] if str(e) else type(e).__name__
            self._set(error=f"巡回が止まりました: {message}")
        finally:
            if driver:
                driver.quit()
            self._set(running=False)


job = CrawlJob()
