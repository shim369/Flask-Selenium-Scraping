# Flask × Selenium Scraping

[English](README.md) | **日本語**

Excel から読み込んだ名簿を、ログイン後に表で表示する Flask の小さな Web アプリと、
そのページに Selenium でログインして表を読み取るスクリプトです。
`persons.xlsx` のデータはダミーです。

| | 技術 |
|---|---|
| Web アプリ | Python / Flask(Blueprint・セッション・Jinja2 テンプレート)/ SCSS |
| データ | openpyxl(`persons.xlsx` を読み込む) |
| スクレイピング | Selenium(Chrome WebDriver) |

## 動き

1. **ログイン**(`/`): メールアドレスとパスワードのフォーム。ランダムなトークンをセッションに入れ、送信時に照合します。
2. **一覧**(`/main`): ログインした人だけが見られます。`persons.xlsx` の ID・名前・性別・都道府県・血液型を表示します。
3. **ログアウト**(`/logout`): セッションを消します。
4. **スクレイピング**(`selenium_test.py`): Chrome でアプリを開き、ログインフォームに入力して送信し、
   表の各行を辞書の形で出力します。

## 構成

```
app.py                  Flask アプリと Blueprint の登録
controller/controllers.py  ルート(ログイン・一覧・ログアウト)
model/models.py         デモ用のログインアカウント
load_excel.py           openpyxl で persons.xlsx を読む
selenium_test.py        Selenium でログインして表を読み取る
templates/              Jinja2 テンプレート
static/                 SCSS とコンパイル済みの CSS
```

## 起動方法

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install flask openpyxl selenium webdriver-manager

python app.py              # http://127.0.0.1:5000
```

デモ用のログインアカウントは `model/models.py` にあります。再起動してもセッションを保ちたい時は、`FLASK_SECRET_KEY` を設定してください(未設定ならランダムなキーを使います)。

アプリを起動したまま、別のターミナルでスクレイピングを実行します(Google Chrome が必要です)。

```bash
python selenium_test.py
```
