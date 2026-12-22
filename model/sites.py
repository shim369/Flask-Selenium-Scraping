"""巡回するサイトと、直近の巡回結果を SQLite に保存する。"""
import json
import sqlite3
from contextlib import closing

SCHEMA = """
CREATE TABLE IF NOT EXISTS sites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    url TEXT NOT NULL UNIQUE,
    wait REAL NOT NULL DEFAULT 2,
    result TEXT
)
"""


class SiteStore:
    def __init__(self, path):
        self.path = path
        self._run(SCHEMA)

    def _run(self, sql, params=()):
        with closing(sqlite3.connect(self.path)) as con, con:
            con.row_factory = sqlite3.Row
            return con.execute(sql, params).fetchall()

    @staticmethod
    def _to_dict(row):
        site = dict(row)
        site["result"] = json.loads(site["result"]) if site["result"] else None
        return site

    def all(self):
        return [self._to_dict(r) for r in self._run("SELECT * FROM sites ORDER BY id")]

    def get(self, site_id):
        rows = self._run("SELECT * FROM sites WHERE id = ?", (site_id,))
        return self._to_dict(rows[0]) if rows else None

    def add(self, name, url, wait):
        """登録できたら True。同じ URL が登録済みなら False。"""
        try:
            self._run("INSERT INTO sites (name, url, wait) VALUES (?, ?, ?)", (name, url, wait))
        except sqlite3.IntegrityError:
            return False
        return True

    def delete(self, site_id):
        self._run("DELETE FROM sites WHERE id = ?", (site_id,))

    def save_result(self, site_id, result):
        self._run(
            "UPDATE sites SET result = ? WHERE id = ?",
            (json.dumps(result, ensure_ascii=False), site_id),
        )
