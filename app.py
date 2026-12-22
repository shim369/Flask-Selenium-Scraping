import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask

from controller.controllers import main
from model.sites import SiteStore

# .env の値を環境変数に読み込む。すでに設定されている環境変数は上書きしない
load_dotenv(Path(__file__).parent / ".env")


def create_app(data_dir=None):
    app = Flask(__name__)
    app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(16)
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    data_dir = Path(data_dir or app.instance_path)
    app.config["SHOTS_DIR"] = data_dir / "shots"
    app.config["SHOTS_DIR"].mkdir(parents=True, exist_ok=True)
    app.extensions["sites"] = SiteStore(data_dir / "sites.db")

    app.register_blueprint(main)
    return app


if __name__ == "__main__":
    # このアプリは手元で使う前提なので、127.0.0.1 だけで待ち受ける
    create_app().run(host="127.0.0.1", debug=os.environ.get("FLASK_DEBUG") == "1")
