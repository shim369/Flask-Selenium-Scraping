# SiteShot

Flask × Selenium Scraping

[English](README.md) | **日本語**

![サイト一覧の画面](docs/screenshot.png)

![エラー一覧の画面](docs/errors.png)

![ログイン画面](docs/login.png)

画像に写っているのは、自分で公開しているサイトです。

自分が公開しているサイトを Selenium で順番に開き、キャプチャと状態を一覧にする Flask の Web アプリです。
README に載せる画像の撮影と、公開中のアプリが動いているかの確認を、まとめて済ませるために作りました。

| | 技術 |
|---|---|
| Web アプリ | Python / Flask(Blueprint・セッション・Jinja2 テンプレート)/ SCSS |
| 巡回 | Selenium(ヘッドレス Chrome) |
| データ | SQLite |
| テスト | pytest(手元に立てたサイトを本物の Chrome で巡回) |
| 開発環境 | uv(Python 3.15)/ python-dotenv(`.env`) |

## 記録するもの

- **キャプチャ**: 1280×800 の画面を2倍の解像度で撮影。PNG で保存できます。
- **HTTP ステータスと表示時間**
- **エラーログ**: ブラウザのコンソールに出た、JavaScript のエラーや読み込みの失敗
- **リンク切れ**: ページ内のリンクを先頭から50件まで確認。404・410・5xx と接続できないものを数えます。

結果は「正常」「注意」(エラーログかリンク切れがある)「表示できない」の3つに分けます。

**エラー一覧**の画面では、直近の巡回で見つかった問題(表示できない・エラーログ・リンク切れ)を、サイトごとにまとめて表示します。種類で絞り込めて、その場でサイトを巡回し直せます。
接続できなかったリンクは、最後に1件ずつ待ち時間を長くして確かめ直します。応答が遅いだけのサーバーを、リンク切れと数えないためです。

## Selenium を使う理由

JavaScript で描画されるページは、HTML を取得するだけでは見た目もエラーもわかりません。
実際のブラウザで開き、アニメーションや遅延表示を待ってから記録します。待ち時間はサイトごとに決められます。

## 構成

```
app.py                     Flask アプリの作成
controller/controllers.py  ルート(ログイン・登録・エラー一覧・巡回・画像)
crawler.py                 Selenium での巡回と、結果の判定
model/models.py            ログインアカウント(.env から読む)
model/sites.py             サイトと結果の保存(SQLite)
templates/ static/         画面
tests/                     テスト
pyproject.toml uv.lock     依存パッケージ(uv)
.env.example               設定のひな形
```

## 起動方法

Google Chrome と [uv](https://docs.astral.sh/uv/) が必要です。Python とパッケージは uv が入れます。

```bash
cp .env.example .env       # Windows: copy .env.example .env
uv sync
uv run app.py              # http://127.0.0.1:5000
```

設定は `.env` から読み込みます。

| 名前 | 用途 |
|---|---|
| `FLASK_SECRET_KEY` | セッションの署名。設定すると、再起動してもログインが続きます |
| `FLASK_DEBUG` | `1` でデバッグモード |
| `LOGIN_EMAIL` / `LOGIN_PASSWORD` | ログインアカウント(初期値: `demo@example.com` / `demo1234`) |

公開していないアプリも、起動してから `http://localhost:3000` のような URL を登録すれば撮影できます。

```bash
uv run pytest
```

SCSS を直したときは、`npx sass --no-source-map static/scss/style.scss static/css/style.css` で CSS を作り直します。

## 使うときの注意

- 自分が管理しているサイトだけを登録してください。
- 手元で使うためのアプリです。登録した URL をサーバーが開くので、このままインターネットに公開しないでください。
- ログインが必要なページの巡回には対応していません。
