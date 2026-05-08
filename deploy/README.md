# デプロイガイド — VocaMV をURLで公開する

このディレクトリには、ローカルPC をシャットダウンしても **24/7 でアクセスできる URL** に
VocaMV を載せるための手順が入っています。3つのルートから選べます。

| ルート | 月額 | 常時稼働 | 難易度 | 推奨度 |
|---|---|---|---|---|
| **A. Render + Vercel** (無料スタック) | **¥0** | △ (バックエンド15分でスリープ・初回30秒ウォームアップ) | ★☆☆ | 趣味・MVP公開 |
| **B. Fly.io + Vercel** | **¥0〜¥300** (要クレカ登録) | ◎ | ★★☆ | 本気の公開 |
| **C. VPS (Hetzner / Lightsail)** | **¥600〜¥1,500** | ◎ | ★★★ | 自由度最大 |

> ⚠ 私 (Claude) はあなたの代わりにクラウドアカウントを作ったり、課金したり、
> GitHub にプッシュしたりはできません。設定ファイルは全部用意してあるので、
> 下の手順を踏むだけで本番稼働します。

---

## まず最初に: GitHub にプッシュ

クラウドサービスはほぼすべて GitHub からビルドします。

```bash
cd C:\Users\konas\OneDrive\デスクトップ\ボカロ映像
git init
git add .
git commit -m "feat: initial commit"

# GitHub で空リポジトリを作る (例: vocamv)
git remote add origin https://github.com/YOUR_NAME/vocamv.git
git branch -M main
git push -u origin main
```

---

## ルートA: Render + Vercel (無料・最速)

### A-1. Postgres を Neon で作る (無料・常時稼働)

1. https://neon.tech にサインアップ (GitHub ログイン)
2. New project → "vocamv" → リージョンは Tokyo
3. Connection string をコピー (例: `postgresql://user:pass@ep-xxx.ap-southeast-1.aws.neon.tech/vocamv?sslmode=require`)
4. **後で使うのでメモ**

> Neon は free tier で 0.5GB / 常時稼働 / 自動バックアップ付き。

### A-2. Redis を Upstash で作る (無料・常時稼働)

1. https://upstash.com にサインアップ
2. Create Database → "vocamv-redis" → Tokyo
3. **TLS 必須**: 詳細から "Redis Connect URL" をコピー (`rediss://default:xxx@xxx.upstash.io:6379`)

### A-3. バックエンドを Render にデプロイ

1. https://dashboard.render.com/blueprints/new
2. GitHub リポジトリ `vocamv` を選択
3. Render が `render.yaml` を読んで `vocamv-app` (web) と `vocamv-worker` (worker) を発見する
4. "Apply" を押す前に環境変数を埋める:

| 変数名 | 値 |
|---|---|
| `DATABASE_URL` | A-1 でコピーした Neon の URL を `postgresql://` → `postgresql+psycopg://` に書き換えたもの |
| `REDIS_URL` | A-2 の rediss:// URL に `?ssl_cert_reqs=none` を付けたもの |
| `CELERY_BROKER_URL` | 同上 + `/1` |
| `CELERY_RESULT_BACKEND` | 同上 + `/2` |
| `ALLOWED_ORIGINS` | 後で Vercel URL を入れる。最初は `*` でも可 |

例:
```
DATABASE_URL=postgresql+psycopg://user:pass@ep-xxx.aws.neon.tech/vocamv?sslmode=require
REDIS_URL=rediss://default:xxxxx@xxxx.upstash.io:6379/0?ssl_cert_reqs=none
CELERY_BROKER_URL=rediss://default:xxxxx@xxxx.upstash.io:6379/1?ssl_cert_reqs=none
CELERY_RESULT_BACKEND=rediss://default:xxxxx@xxxx.upstash.io:6379/2?ssl_cert_reqs=none
```

5. "Apply" → 数分でビルド完了。`https://vocamv-app.onrender.com` のような URL が発行される
6. `https://vocamv-app.onrender.com/healthz` を開いて `{"status":"ok"}` が返れば成功
7. `https://vocamv-app.onrender.com/docs` で Swagger UI が見える

### A-4. 管理者ユーザを作る

Render dashboard → vocamv-app → Shell:

```bash
python -m scripts.seed_admin --email you@example.com --username admin --password "StrongPass!23" --role admin
```

### A-5. フロントエンドを Vercel にデプロイ

1. https://vercel.com にサインアップ (GitHub ログイン)
2. Add New → Project → `vocamv` リポジトリを Import
3. Root Directory を `frontend` に設定
4. Environment Variables:
   - `NEXT_PUBLIC_API_URL` = `https://vocamv-app.onrender.com`
5. Deploy → 1〜2分で完了
6. `https://vocamv-XXX.vercel.app` の URL が発行される

### A-6. CORS を絞る

Render dashboard → vocamv-app → Environment:

- `ALLOWED_ORIGINS` を Vercel URL に書き換える: `https://vocamv-XXX.vercel.app`
- Save → 自動再デプロイ

完了。**PCをシャットダウンしてもアクセスできる URL** ができました。

> Render 無料 web は 15 分アイドルでスリープし、最初の 1 リクエストで自動起動 (~30秒)。
> 常時起動にしたいなら Starter プラン ($7/mo) にアップグレードするか、ルートB へ。

---

## ルートB: Fly.io + Vercel (常時稼働・無料に近い)

詳細は [FLY.md](FLY.md) を参照。要クレジットカード登録ですが、無料枠内で常時稼働します。

```bash
# 概要
fly auth signup
cd backend
fly launch --config ../fly/backend.toml --copy-config --no-deploy
fly volumes create vocamv_storage --size 1
fly secrets set JWT_SECRET=$(openssl rand -hex 32) DATABASE_URL=... REDIS_URL=...
fly deploy

# Worker は別アプリとして
fly launch --config ../fly/worker.toml --copy-config --no-deploy --name vocamv-worker
fly secrets set ...
fly deploy --config ../fly/worker.toml
```

フロントは Vercel (ルートA-5 と同じ手順) でつなぎます。

---

## ルートC: VPS (Hetzner / Lightsail / Conoha)

完全自前運用で月¥600〜。自分のドメインで HTTPS が付き、ストレージ無制限。
詳細は [VPS.md](VPS.md) を参照。

要点だけ:
1. Ubuntu 22.04 のVMを建てる (Hetzner CX11 ¥430/月、Lightsail $5/月など)
2. ドメインの A レコードを VM の IP に向ける
3. SSH してコマンド実行:
   ```bash
   sudo apt update && sudo apt install -y docker.io docker-compose-v2 git
   git clone https://github.com/YOUR_NAME/vocamv.git && cd vocamv
   cp .env.example .env
   nano .env   # JWT_SECRET, POSTGRES_PASSWORD, DOMAIN, ALLOWED_ORIGINS
   docker compose -f docker-compose.prod.yml up -d
   ```
4. Caddy が自動で Let's Encrypt 証明書を取得し HTTPS が立ち上がる
5. `https://yourdomain.com` でアクセス可能

---

## デプロイ後の運用

| やること | 方法 |
|---|---|
| 管理者作成 | `seed_admin.py` をシェルで実行 |
| ログ確認 | Render: dashboard / Fly: `fly logs` / VPS: `docker compose logs -f` |
| マイグレーション再実行 | `alembic upgrade head` (起動時に自動実行されるが手動も可) |
| シークレットローテ | プロバイダの env 編集 → 再デプロイ |
| バックアップ | Neon は自動 / Render Postgresは手動 / VPSは `pg_dump` |
| ドメイン変更 | Render は dashboard / Vercel は Settings → Domains |

---

## トラブルシュート

| 症状 | 原因と対処 |
|---|---|
| Render で起動直後に 502 | コールドスタート中。30秒待つ |
| `password authentication failed for user` | DATABASE_URL の `postgresql://` を `postgresql+psycopg://` に書き換える |
| Redis に繋がらない | Upstash の URL は `rediss://` (TLS)。`?ssl_cert_reqs=none` が付いているか |
| CORS エラー | `ALLOWED_ORIGINS` に Vercel の本番URLとプレビューURL両方を含める。`ALLOW_VERCEL_PREVIEWS=true` (デフォルトON) ならプレビューは自動許可 |
| 動画ファイルが消える | Render/Fly の無料層はディスクが揮発性。S3 互換ストレージ (Cloudflare R2 / Backblaze B2) を使う or VPS に切り替える |
| Celery タスクが消化されない | Worker サービスが落ちている。Render dashboard で worker のログを見る |
