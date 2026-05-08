# Render + Vercel 詳細手順 (完全無料・最速ルート)

deploy/README.md のルートA をコピペで踏める形にした版です。

## 所要時間: 約20分

## 必要なアカウント (全部無料)

- GitHub
- Neon (Postgres) — https://neon.tech
- Upstash (Redis) — https://upstash.com
- Render (バックエンド) — https://render.com
- Vercel (フロントエンド) — https://vercel.com

すべて GitHub ログインで5秒。クレカ不要。

---

## Step 1: GitHub にプッシュ

```bash
cd C:\Users\konas\OneDrive\デスクトップ\ボカロ映像
git init
git add .
git commit -m "feat: initial commit"
git remote add origin https://github.com/YOUR_NAME/vocamv.git
git branch -M main
git push -u origin main
```

## Step 2: Neon で Postgres を作る (3分)

1. https://neon.tech → "Sign up with GitHub"
2. "Create project"
   - Name: `vocamv`
   - Postgres version: 16
   - Region: `Asia Pacific (Singapore)` または `Asia Pacific (Tokyo)`
3. プロジェクト作成後、左メニュー → "Connection Details"
4. "Connection string" を表示し、コピー
   - 例: `postgresql://vocamv_owner:abcXYZ@ep-xxx.ap-southeast-1.aws.neon.tech/vocamv?sslmode=require`
5. **これを `postgresql+psycopg://` に書き換えてメモ**:
   - `postgresql+psycopg://vocamv_owner:abcXYZ@ep-xxx.ap-southeast-1.aws.neon.tech/vocamv?sslmode=require`

## Step 3: Upstash で Redis を作る (3分)

1. https://upstash.com → "Login with GitHub"
2. "Create Database"
   - Name: `vocamv-redis`
   - Type: `Regional`
   - Region: `Asia Pacific (Tokyo)`
   - TLS: `Enabled` (重要)
3. 作成後、画面下の "REST API" の隣にある "Redis CLI" タブ → "Endpoint" の下に rediss:// URL がある
4. "Copy" でコピー、3つのDB番号を作る:
   - `rediss://default:xxxxx@xxx.upstash.io:6379/0?ssl_cert_reqs=none` ← Cache用
   - `rediss://default:xxxxx@xxx.upstash.io:6379/1?ssl_cert_reqs=none` ← Celery broker
   - `rediss://default:xxxxx@xxx.upstash.io:6379/2?ssl_cert_reqs=none` ← Celery result

## Step 4: Render に Blueprint デプロイ (5分)

1. https://dashboard.render.com → "Sign up with GitHub"
2. 左メニュー "Blueprints" → "New Blueprint Instance"
3. リポジトリ `vocamv` を選んで "Connect"
4. Render が `render.yaml` を読んで2つのサービスを検出:
   - `vocamv-app` (web)
   - `vocamv-worker` (worker)
5. Environment Variables の欄で **sync: false** になっている変数を埋める:

| 変数 | 値 |
|---|---|
| `DATABASE_URL` | Step 2 の `postgresql+psycopg://...` |
| `REDIS_URL` | Step 3 の `/0` 付き |
| `CELERY_BROKER_URL` | Step 3 の `/1` 付き |
| `CELERY_RESULT_BACKEND` | Step 3 の `/2` 付き |
| `ALLOWED_ORIGINS` | 一旦 `*` (後で絞る) |

6. "Apply" → ビルド開始 (約 5 分)
7. ビルド完了後、`vocamv-app` の URL をコピー (`https://vocamv-app.onrender.com`)

確認:
```
https://vocamv-app.onrender.com/healthz  → {"status":"ok"}
https://vocamv-app.onrender.com/docs     → Swagger UI
```

## Step 5: 管理者ユーザを作る (1分)

Render dashboard → `vocamv-app` → 上部タブ "Shell":

```bash
python -m scripts.seed_admin --email you@example.com --username admin --password "StrongPass!23" --role admin
```

## Step 6: Vercel にフロントをデプロイ (3分)

1. https://vercel.com → "Sign Up with GitHub"
2. "Add New" → "Project"
3. リポジトリ `vocamv` を Import
4. Framework Preset: `Next.js`
5. Root Directory: **`frontend`** (重要)
6. Environment Variables:
   - `NEXT_PUBLIC_API_URL` = `https://vocamv-app.onrender.com`
7. "Deploy" → 1〜2分で完了
8. URL が発行される: `https://vocamv-XXX.vercel.app`

## Step 7: CORS を本番URLだけに絞る (1分)

Render dashboard → `vocamv-app` → "Environment":

- `ALLOWED_ORIGINS` を `https://vocamv-XXX.vercel.app` に変更
- "Save Changes" → 自動再デプロイ

`ALLOW_VERCEL_PREVIEWS=true` がデフォルトでONなのでプレビュー URL も自動許可されます。

## 完了チェックリスト

- [ ] `https://vocamv-XXX.vercel.app` を開いてトップが表示される
- [ ] /register からアカウント作成できる
- [ ] /login → /dashboard で空のプロジェクト一覧が見える
- [ ] 管理者ログインで /admin にアクセスできる
- [ ] プロジェクト作成 → 音源アップロード → AI解析 → MV生成 → ダウンロードが通る

→ **PCをシャットダウンしてもこの URL は生きています。**

---

## Render 無料層の制約と対処

| 制約 | 対処 |
|---|---|
| 15分アイドルでスリープ | UptimeRobot で5分ごとに `/healthz` を叩いて起こし続ける (無料) |
| 月750時間 / インスタンス | 1サービスなら24h x 31日 = 744h で収まる |
| ストレージは揮発性 | 動画ファイルは再起動で消える。常設なら R2/B2 を統合 |
| Build minutes に上限 | autoDeploy を切って手動デプロイにすると節約 |

常時稼働 & ファイル永続にしたいなら:
- Render Starter ($7/mo) にアップグレード
- Fly.io に切替 (deploy/FLY.md)
- VPS に切替 (deploy/VPS.md)
