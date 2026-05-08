# Fly.io デプロイ手順 (常時稼働・低コスト)

Fly.io は東京リージョンで小さな VM を 3 つまで無料枠 (要クレカ登録) で常時起動できます。
Render の「無料だがスリープ」と違い、起動直後の応答が早いのが利点です。

## 0. 前提

- GitHub にプッシュ済み (まだなら deploy/README.md 参照)
- Postgres と Redis は外部サービスを使う (Neon + Upstash 推奨、無料・常時稼働)
  - Postgres: https://neon.tech
  - Redis: https://upstash.com

## 1. flyctl インストール

PowerShell:
```powershell
iwr https://fly.io/install.ps1 -useb | iex
fly version
fly auth signup   # or: fly auth login
```

## 2. バックエンドをデプロイ

```bash
cd backend

# 設定ファイルを backend ディレクトリにコピー
cp ../fly/backend.toml fly.toml

# アプリ作成 (ビルドはまだしない)
fly launch --no-deploy --copy-config

# ボリューム作成 (動画ファイル永続化用)
fly volumes create vocamv_storage --region nrt --size 1

# シークレット設定
fly secrets set \
  JWT_SECRET=$(openssl rand -hex 32) \
  DATABASE_URL="postgresql+psycopg://USER:PASS@ep-xxx.neon.tech/vocamv?sslmode=require" \
  REDIS_URL="rediss://default:xxx@xxx.upstash.io:6379/0?ssl_cert_reqs=none" \
  CELERY_BROKER_URL="rediss://default:xxx@xxx.upstash.io:6379/1?ssl_cert_reqs=none" \
  CELERY_RESULT_BACKEND="rediss://default:xxx@xxx.upstash.io:6379/2?ssl_cert_reqs=none" \
  ALLOWED_ORIGINS="https://your-frontend.vercel.app"

# デプロイ
fly deploy
```

ヘルスチェック:
```bash
curl https://vocamv-app.fly.dev/healthz
# => {"status":"ok"}
```

## 3. Worker をデプロイ (別アプリ)

```bash
cd backend
cp ../fly/worker.toml fly.toml

fly launch --no-deploy --copy-config --name vocamv-worker

# Worker は backend と同じ DB/Redis を使う
fly secrets set \
  JWT_SECRET=<同じ値> \
  DATABASE_URL=<同じ値> \
  REDIS_URL=<同じ値> \
  CELERY_BROKER_URL=<同じ値> \
  CELERY_RESULT_BACKEND=<同じ値>

fly volumes create vocamv_storage --region nrt --size 1

fly deploy
```

> **注**: backend と worker で同じファイルストレージを共有したい場合は VPS かオブジェクトストレージ (R2/S3) を検討してください。Fly のボリュームはアプリ単位で独立しています。

## 4. 管理者を作る

```bash
fly ssh console -a vocamv-app
python -m scripts.seed_admin --email you@example.com --username admin --password "StrongPass!23" --role admin
exit
```

## 5. フロントエンドを Vercel に

deploy/README.md の A-5 と同じ。`NEXT_PUBLIC_API_URL` を `https://vocamv-app.fly.dev` に設定。

## 6. オートスケーリング (省電力)

無料枠維持のために idle 時は止める設定が `fly/backend.toml` に入っています:

```toml
[http_service]
auto_stop_machines = true
auto_start_machines = true
min_machines_running = 0
```

これでリクエストが来た時だけ VM が起動し、無料枠の時間消費を抑えられます。
Worker は常時起動が必要なので止まらない設定にしてください (上記オプションを Worker 側では外す)。

## トラブルシュート

| 症状 | 対処 |
|---|---|
| `Error: failed to fetch an image` | リージョンを変える: `fly regions add nrt` |
| デプロイ中に OOM | Dockerfile のビルド層を減らすか `--vm-memory 1024` |
| Cold start が遅い | `min_machines_running = 1` で常時1台稼働 (有料化の可能性あり) |
| `volume not found` | `fly volumes list` で確認、リージョン違いだと見えない |
