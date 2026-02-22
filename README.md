# 飲食店経営管理ツール (Restaurant Ops)

飲食店の店舗運営・経営に役立つ管理ツールです。日々の売上管理、メニューの原価率管理、在庫管理、スタッフ・シフト管理をWebブラウザ上で行えます。

## 機能

| 機能 | 概要 |
|------|------|
| **ダッシュボード** | 売上推移・KPI（原価率・人件費率・客単価）を一画面で表示 |
| **売上管理** | 日次売上・来客数・原価・人件費の入力・一覧表示 |
| **メニュー管理** | メニュー登録、売価・原価の設定、原価率の自動計算 |
| **在庫管理** | 食材・資材の在庫追跡、最低在庫数アラート、入出庫ログ |
| **スタッフ管理** | スタッフ情報・時給の管理 |
| **シフト管理** | シフトスケジュールの登録、勤務時間・人件費の自動計算 |

## 技術スタック

- **Backend**: Python / FastAPI
- **Database**: SQLite（設定不要でそのまま使える）
- **Frontend**: HTML / CSS / JavaScript（Chart.js でグラフ表示）
- **ORM**: SQLAlchemy 2.0

## セットアップ

```bash
# 依存パッケージのインストール
pip install -r requirements.txt

# サーバー起動
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

ブラウザで http://localhost:8000 にアクセスしてください。

## API エンドポイント

| Method | Path | 説明 |
|--------|------|------|
| GET | `/api/dashboard` | ダッシュボードデータ取得 |
| GET/POST | `/api/sales` | 売上一覧取得 / 登録 |
| PUT/DELETE | `/api/sales/{id}` | 売上更新 / 削除 |
| GET | `/api/sales/summary` | 期間別売上集計 |
| GET/POST | `/api/menu` | メニュー一覧 / 登録 |
| GET | `/api/menu/cost-analysis` | 原価率分析 |
| GET/POST | `/api/inventory` | 在庫一覧 / 登録 |
| POST | `/api/inventory/{id}/stock` | 入出庫処理 |
| GET | `/api/inventory/alerts` | 在庫アラート |
| GET/POST | `/api/staff` | スタッフ一覧 / 登録 |
| GET/POST | `/api/staff/shifts` | シフト一覧 / 登録 |
| GET | `/api/staff/labor-cost` | 人件費集計 |

## プロジェクト構成

```
├── app/
│   ├── main.py              # FastAPI アプリケーション
│   ├── database.py           # DB接続設定
│   ├── models/
│   │   └── models.py         # SQLAlchemy モデル
│   ├── routers/
│   │   ├── dashboard.py      # ダッシュボード API
│   │   ├── sales.py          # 売上管理 API
│   │   ├── menu.py           # メニュー管理 API
│   │   ├── inventory.py      # 在庫管理 API
│   │   └── staff.py          # スタッフ・シフト管理 API
│   ├── templates/
│   │   └── index.html        # メイン画面テンプレート
│   └── static/
│       ├── css/style.css     # スタイルシート
│       └── js/app.js         # フロントエンド JS
├── requirements.txt
└── README.md
```
