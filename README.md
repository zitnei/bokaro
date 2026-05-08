# VocaMV — ボカロ専用 AI 自動MV制作スタジオ

縦型 1080×1920 のボカロMVを、音源と歌詞だけで自動生成するフルスタックアプリです。
完全無料・GTX 1660 でも動作する構成。

```
[ Next.js 14 + Tailwind + shadcn/ui ]
          │
          ▼
[ FastAPI + JWT + ロール ] ──── [ PostgreSQL / SQLite ]
          │
          ▼
[ Celery Worker + Redis + FFmpeg + librosa + OpenCV/PIL ]
```

---

## 1. 必要ソフト (Windows)

| ツール | 用途 | 確認コマンド |
|---|---|---|
| Python 3.11+ | FastAPI / Celery | `python --version` |
| Node.js 20+ | Next.js | `node -v` |
| FFmpeg | 動画書き出し | `ffmpeg -version` |
| Redis | Celery ブローカー | `redis-cli ping` |
| Docker Desktop (推奨) | 全サービスを一発起動 | `docker --version` |
| PostgreSQL 16 (任意) | 本番DB | `psql --version` |

> Docker を使う場合は Python / Node / Redis / FFmpeg / PostgreSQL の個別インストールは不要です。

FFmpeg を Windows に入れるには [https://www.gyan.dev/ffmpeg/builds/](https://www.gyan.dev/ffmpeg/builds/) から取得し PATH を通してください。

---

## 2. ディレクトリ

```
ボカロ映像/
├── docker-compose.yml      # db / redis / app / worker / frontend
├── .env.example            # 環境変数テンプレート
├── backend/                # FastAPI
│   ├── app/
│   │   ├── core/           # config / database / security / logging / deps
│   │   ├── models/         # User / Project / RenderJob / Analysis / Payment / Logs
│   │   ├── schemas/        # Pydantic IO
│   │   ├── api/v1/         # 各APIルーター
│   │   ├── services/       # video_renderer / audio_analyzer
│   │   ├── workers/        # celery_app / render_tasks
│   │   └── main.py
│   ├── alembic/            # DBマイグレーション
│   ├── scripts/seed_admin.py
│   ├── tests/              # pytest
│   ├── Dockerfile
│   └── requirements.txt
└── frontend/               # Next.js 14
    ├── app/                # /, /login, /register, /dashboard, /projects/[id], /admin/*
    ├── components/ui/      # shadcn風 Button / Card / Input / Toaster / Progress / Badge
    ├── components/admin/data-table.tsx
    ├── lib/                # api.ts / store.ts (Zustand) / utils.ts
    ├── tailwind.config.ts
    └── package.json
```

---

## 3. Docker Compose で一発起動 (推奨)

```bash
cp .env.example .env
docker compose build
docker compose up -d
```

起動するサービス:

| Service | URL | 役割 |
|---|---|---|
| frontend | http://localhost:3000 | Next.js UI |
| app | http://localhost:8000/docs | FastAPI + Swagger UI |
| worker | (ログのみ) | Celery worker |
| db | localhost:5432 | PostgreSQL |
| redis | localhost:6379 | Redis |

初回起動時に `alembic upgrade head` が自動で走ります。

管理者ユーザを作成:

```bash
docker compose exec app python -m scripts.seed_admin \
  --email admin@example.com --username admin --password "AdminPass123!" --role admin
```

---

## 4. ローカルで個別起動 (Docker を使わない場合)

### 4.1 FastAPI 起動

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows PowerShell の場合
pip install -r requirements.txt

# .env を編集 (デフォルトは SQLite なのでそのままでも動きます)
copy ..\.env.example .env

# DB マイグレーション (Postgresを使う場合)
alembic upgrade head

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

OpenAPI: http://localhost:8000/docs

### 4.2 Redis 起動

```bash
# Windows: WSL or memurai or Redis docker
docker run -d --name vocamv-redis -p 6379:6379 redis:7-alpine
```

### 4.3 Celery worker 起動

```bash
cd backend
.venv\Scripts\activate
celery -A app.workers.celery_app.celery_app worker --loglevel=info --concurrency=2 --pool=solo
```

> Windows では `--pool=solo` を付けないと Celery 5 で警告が出ます。

### 4.4 Next.js フロントエンド起動

```bash
cd frontend
npm install
npm run dev   # http://localhost:3000
```

`NEXT_PUBLIC_API_URL` は `.env.local` で `http://localhost:8000` を指してください。
Next.js の `rewrites` 設定によりブラウザは `/api/*` を直接 FastAPI にプロキシします。

---

## 5. API 一覧

| Method | Path | 認可 | 内容 |
|---|---|---|---|
| POST | /api/auth/register | public | 新規登録 |
| POST | /api/auth/login | public | ログイン → JWT 取得 |
| GET | /api/auth/me | user | 自分の情報 |
| POST | /api/auth/logout | user | ログアウト監査 |
| POST | /api/projects | user | プロジェクト作成 |
| GET | /api/projects | user | 自分のプロジェクト一覧 (admin は全件) |
| GET | /api/projects/{id} | owner/admin | 詳細 |
| PUT | /api/projects/{id} | owner/admin | 更新 |
| DELETE | /api/projects/{id} | owner/admin | 削除 |
| POST | /api/projects/{id}/audio | owner/admin | 音源アップロード (multipart) |
| POST | /api/projects/{id}/lyrics | owner/admin | 歌詞更新 |
| POST | /api/render | owner/admin | レンダリングジョブ投入 |
| GET | /api/render/{job_id} | owner/admin | 進捗ポーリング |
| GET | /api/render/{job_id}/download | owner/admin | MP4ダウンロード |
| GET | /api/search?q= | user | プロジェクト全文検索 |
| POST | /api/analysis | owner/admin | 音声特徴抽出 |
| GET | /api/analysis/{id} | owner/admin | 解析結果取得 |
| POST | /api/billing/checkout | user | Checkoutセッション作成 |
| GET | /api/billing/history | user | 自分の課金履歴 |
| POST | /api/billing/webhook | public | Stripe webhook (シグネチャ検証は実装雛形) |
| GET | /api/admin/users | admin | ユーザ一覧 |
| DELETE | /api/admin/users/{id} | admin | ユーザ削除 |
| GET | /api/admin/projects | admin | 全プロジェクト |
| GET | /api/admin/renders | admin | 全レンダーJOB |
| GET | /api/admin/logs | admin | エラーログ |
| GET | /api/admin/payments | admin | 全課金履歴 |
| GET | /api/admin/slow-apis | admin | 遅いAPIランキング |

---

## 6. 権限ロール

| ロール | 概要 |
|---|---|
| `user` | デフォルト。自分のプロジェクトのみ操作可 |
| `premium` | 課金成功後に webhook が昇格 |
| `admin` | `/api/admin/*` および全プロジェクトを操作可能。`scripts/seed_admin.py` で作成 |

JWT に `sub` (ユーザID) と `role` を含み、FastAPI の Depends で常に検証されます。
パスワードは bcrypt でハッシュ化、生のパスワードは DB に保存されません。

---

## 7. テスト

```bash
cd backend
.venv\Scripts\activate
pytest -q
# カバレッジ付き
pytest --cov=app --cov-report=term-missing
```

含まれるテスト:

- `tests/test_auth.py` — 登録・ログイン・JWT 検証・ハッシュ確認
- `tests/test_projects.py` — CRUD・所有者以外アクセス拒否・検索
- `tests/test_render.py` — 音源なしで拒否・ジョブキュー (Celery はスタブ) ・未完了ダウンロード拒否
- `tests/test_admin.py` — 一般ユーザの 403・admin 一覧 6 種・自己削除拒否・他ユーザ削除
- `tests/test_billing.py` — Checkout・webhook 成功で role が premium に昇格
- `tests/test_health.py` — ルート・healthz・OpenAPI 主要パス存在
- `tests/test_db_models.py` — リレーション・デフォルト値
- `tests/test_analyzer.py` — 解析フォールバックの形

---

## 8. ログ・監視

- 全リクエストに `request_id` を付与
- 標準出力には JSON 構造化ログ (`level`, `event`, `path`, `ms`, `request_id`)
- 例外発生時は `error_logs` テーブルに本文と stack を永続化 → 管理画面で閲覧
- 全API のレスポンスタイムを `api_timing_logs` に記録 → `/api/admin/slow-apis` で平均/最大ms を集計
- 主要操作 (login / project.create / render.queue / billing.checkout 等) は `audit_logs` に記録

---

## 9. ボカロMV 機能

- 音源 (mp3/wav/m4a/ogg/flac) アップロード、最大 30MB (`MAX_UPLOAD_MB` で変更可)
- 歌詞テキスト (改行ごとにテロップ)
- ムード (`neon` / `glitch` / `dream` / `noir` / `wave`) で配色とエフェクトが切り替わる
- librosa による BPM・キー・エネルギー・推奨ムード抽出
- 1080×1920 / 30fps / H.264 + AAC で MP4 を生成
- Celery + Redis でバックグラウンド実行、フロントは進捗バーで 0..100 を表示

> **GTX 1660 で重くしない工夫**: GPUは使わず CPU + PIL/OpenCV による軽量な合成のみ。
> librosa は最大 180 秒だけ読み込み、フレームは PNG 連番で書き出して FFmpeg `libx264 -preset veryfast` で muxing します。

---

## 10. UI ガイドライン

- 配色: 黒 (`ink-900` `#0a0c10`) / 白 / シアン (`#22d3ee`) / 赤 (`#ff3258`) / 深い青 (`#0b1d4a`)
- 紫グラデーションは使わない (要件)
- グリッド背景 + スキャンライン + 微フリッカで「サイバー / ボカロ感」
- スマホ縦動画プレビューはエディタ右側にミニウィンドウ表示
- 日本語可読フォント (Hiragino Sans / Yu Gothic UI / Meiryo) を最優先

---

## 11. URLでデプロイ (PCシャットダウン後も24時間稼働)

完全無料・本番品質の構成を `deploy/` に用意してあります。**おすすめは [deploy/FREE_24_7.md](deploy/FREE_24_7.md)**。

### 最推奨: 完全無料・24時間稼働 (Render + Vercel + Neon + Upstash + R2)

> 詳細手順: **[deploy/FREE_24_7.md](deploy/FREE_24_7.md)** (約30分)

| レイヤー | サービス | 無料枠 |
|---|---|---|
| フロント | Vercel | 常時稼働 / 無制限 |
| バックエンド + worker | Render Free | 750h × 2サービス |
| Renderを起こし続ける | GitHub Actions cron | 月2000分 |
| Postgres | Neon | 常時稼働 / 0.5GB |
| Redis | Upstash | 常時稼働 / 256MB |
| 動画ファイル永続化 | Cloudflare R2 | 10GB / エグレス無料 |

`.github/workflows/keep-alive.yml` が10分ごとに `/healthz` を叩くので Render の15分スリープに引っかからず、ファイルは R2 に永続化されるので再デプロイで消えない。**完全無料で24時間動き続ける本番URL**が手に入ります。

### 代替: Oracle Cloud Always Free

> [deploy/ORACLE_FREE.md](deploy/ORACLE_FREE.md)

ARM 4コア / 24GB RAM の VM を永久無料で使い、`docker-compose.prod.yml` をそのまま運用。

### その他

| ガイド | 内容 |
|---|---|
| [deploy/README.md](deploy/README.md) | 全ルート比較 |
| [deploy/RENDER.md](deploy/RENDER.md) | Render + Vercel の最小構成 (R2なし) |
| [deploy/FLY.md](deploy/FLY.md) | Fly.io 東京リージョン |
| [deploy/VPS.md](deploy/VPS.md) | Hetzner / Lightsail / Conoha 等 |

### 本番チェックリスト

- [ ] `JWT_SECRET` を `openssl rand -hex 32` で生成
- [ ] `ALLOWED_ORIGINS` を本番ドメインだけに (Vercel preview は `ALLOW_VERCEL_PREVIEWS=true` で自動許可)
- [ ] `S3_BUCKET` 等を設定して動画ファイルを R2/B2 に永続化
- [ ] GitHub Secret に `BACKEND_URL` を設定して Keep-Alive を有効化
- [ ] UptimeRobot で本番URLを5分間隔監視

### 本番ハードニング (実装済み)

- レート制限 (slowapi): `RATE_LIMIT_AUTH=30/分`, `RATE_LIMIT_WRITE=60/分`, `RATE_LIMIT_READ=300/分`
- request_id付き構造化ログ + DB永続化 + admin画面で可視化
- ストレージ抽象化 (Local / S3-R2-B2)、ダウンロードは presigned URL に redirect
- パスワード bcrypt + JWT HS256 + role-based 権限
- CORS で Vercel preview 自動許可、本番 origin は厳密
- レスポンスタイムを `api_timing_logs` に記録 → `/api/admin/slow-apis` で集計

### CI/CD

`.github/workflows/ci.yml` がプッシュ毎に pytest + Next.js build + Docker build。
`.github/workflows/keep-alive.yml` が10分毎に Render を起こす。
Render / Vercel は GitHub 連携で main の push を自動検知して再デプロイ。
**コードを書いて git push するだけで本番が更新される。PCはずっと自由に使える。**

---

## 12. よくあるエラーと対処

| 症状 | 対処 |
|---|---|
| `ffmpeg: command not found` (worker) | Docker を使うか、Windows ホストで FFmpeg を PATH に追加 |
| Celery タスクが消化されない | Redis が起動しているか確認 (`docker compose ps`)。`CELERY_BROKER_URL` を確認 |
| `bcrypt` 関連の警告 (passlib) | `bcrypt==4.0.1` で固定済み。requirements.txt のままなら問題なし |
| Postgres `connection refused` | `db` の health check 完了前に `app` が立ち上がっている。`docker compose up -d` で再試行すれば自動再接続 |
| Next.js から CORS エラー | `.env.example` の `ALLOWED_ORIGINS` に `http://localhost:3000` が入っているか確認 |
| MP4 のダウンロードが 401 | フロントの `download_url` はヘッダー認証を使う。token をクエリで付与する場合は `lib/api.ts` 参照 |
| `librosa` のロードが遅い | 解析対象が長すぎる可能性。`audio_analyzer.py` 内で 180 秒まで切り詰めています |

---

## 13. ライセンスと再利用

このコードは MVP 雛形です。再配布・改変は自由ですが、ボカロ素材の音源・歌詞の権利関係はユーザー責任で管理してください。
本ソフトウェア自体は商用利用可能ですが、生成したMVを公開する場合は元曲の利用規約に従ってください。
