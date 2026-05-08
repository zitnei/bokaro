# 完全無料・24時間稼働・本番品質スタック

このガイドは「**お金を1円も払わず、PCをシャットダウンしても24時間動き続ける本番URL**」を作るための具体的手順です。

## 構成図

```
            (ブラウザ)
                │
                ▼
     ┌──────────────────────┐
     │  Vercel (frontend)   │  常時稼働・無料・無制限
     │  https://*.vercel.app│
     └──────────┬───────────┘
                │ /api/* rewrite
                ▼
     ┌──────────────────────┐    ┌──────────────────────┐
     │  Render (backend)    │◀───│ GitHub Actions cron  │
     │  /healthz keep-alive │    │ */10 * * * * /healthz │
     └──┬────────┬─────────┬┘    └──────────────────────┘
        │        │         │
        ▼        ▼         ▼
  ┌───────┐ ┌────────┐ ┌────────────────┐
  │ Neon  │ │Upstash │ │Cloudflare R2   │
  │  PG   │ │ Redis  │ │ 音源/MP4 永続  │
  │ 0.5GB │ │ 256MB  │ │ 10GB / 無料    │
  └───────┘ └────────┘ └────────────────┘
            ▲
            │ Celery
     ┌──────┴───────┐
     │Render worker │  常時稼働 (workerはスリープしない)
     └──────────────┘
```

すべて完全無料枠で常時稼働します。月の上限は:
- Render web 750h (1サービスを24/7で744h)
- Render worker 750h (同上)
- GitHub Actions 2000分 (cron 144回/日 × 30日 ≈ 4320回 × 1秒 = 72分)
- Neon 0.5GB / 5GB転送
- Upstash 10000コマンド/日
- R2 10GB保管 / クラス操作 月100万・月1000万 / **エグレス無料**

→ 個人利用なら一生無料で運用可能。

---

## 全部の手順 (約30分)

### 0. GitHub にプッシュ

```bash
cd C:\Users\konas\OneDrive\デスクトップ\ボカロ映像
git init
git add .
git commit -m "feat: initial"
git remote add origin https://github.com/<あなた>/vocamv.git
git branch -M main
git push -u origin main
```

### 1. Neon で Postgres (3分)

1. https://neon.tech → GitHub サインアップ
2. New Project → name `vocamv` / region `Asia Pacific (Singapore)`
3. Connection Details → Connection string をコピー
4. **`postgresql://` を `postgresql+psycopg://` に書き換えてメモ**

例:
```
postgresql+psycopg://owner:abcXYZ@ep-xxx.ap-southeast-1.aws.neon.tech/vocamv?sslmode=require
```

### 2. Upstash で Redis (3分)

1. https://upstash.com → GitHub サインアップ
2. Create Database → name `vocamv-redis` / region `Tokyo` / TLS `Enabled`
3. 画面下の Redis Connect の **rediss://** URL をコピー
4. **3パターン作る**:

```
REDIS_URL              = rediss://default:xxx@xxx.upstash.io:6379/0?ssl_cert_reqs=none
CELERY_BROKER_URL      = rediss://default:xxx@xxx.upstash.io:6379/1?ssl_cert_reqs=none
CELERY_RESULT_BACKEND  = rediss://default:xxx@xxx.upstash.io:6379/2?ssl_cert_reqs=none
```

### 3. Cloudflare R2 でストレージ (5分)

> R2 は egress (転送量) が無料。ユーザがダウンロードしまくっても0円。

1. https://dash.cloudflare.com → サインアップ (クレカ不要)
2. 左メニュー "R2 Object Storage" → "Purchase R2" → 無料プラン (クレカ登録だけ要求されるが課金されない無料枠)
   - **クレカに抵抗があるなら Backblaze B2 でもOK** (10GB 無料・要メールアドレスのみ)
3. "Create bucket" → name `vocamv` / location `Asia-Pacific (APAC)`
4. 左メニュー R2 → "Manage R2 API Tokens" → "Create API Token"
   - Permission: "Object Read & Write"
   - TTL: Forever
   - Specify Bucket: `vocamv` のみ
   - Create → **Access Key ID と Secret Access Key をメモ** (再表示できない)
5. Bucket → Settings → S3 API の Endpoint URL もメモ
   - 例: `https://abc123.r2.cloudflarestorage.com`

### 4. Render Blueprint でデプロイ (8分)

1. https://dashboard.render.com → GitHub サインアップ
2. New → Blueprint → リポジトリ `vocamv` を選択
3. Render が `render.yaml` を読み、`vocamv-app` (web) と `vocamv-worker` を発見
4. Environment Variables を全部埋める:

| Key | Value |
|---|---|
| `DATABASE_URL` | Step 1 の `postgresql+psycopg://...` |
| `REDIS_URL` | Step 2 の `/0` |
| `CELERY_BROKER_URL` | Step 2 の `/1` |
| `CELERY_RESULT_BACKEND` | Step 2 の `/2` |
| `ALLOWED_ORIGINS` | 一旦 `*` |
| `S3_ENDPOINT_URL` | Step 3 の R2 Endpoint URL |
| `S3_BUCKET` | `vocamv` |
| `S3_ACCESS_KEY` | Step 3 のアクセスキー |
| `S3_SECRET_KEY` | Step 3 のシークレット |
| `S3_REGION` | `auto` |

5. "Apply" → 約5分でビルド+デプロイ
6. `vocamv-app` の URL (例: `https://vocamv-app.onrender.com`) をメモ
7. ヘルスチェック確認:
   ```
   curl https://vocamv-app.onrender.com/healthz
   → {"status":"ok"}
   ```

### 5. 管理者アカウント作成 (1分)

Render dashboard → `vocamv-app` → 上部タブ "Shell":

```bash
python -m scripts.seed_admin --email you@example.com --username admin --password "StrongPass!23" --role admin
```

### 6. Vercel でフロント (3分)

1. https://vercel.com → GitHub サインアップ
2. Add New → Project → リポジトリ `vocamv` を Import
3. **Root Directory: `frontend`** に変更 (重要)
4. Environment Variables:
   - `NEXT_PUBLIC_API_URL` = `https://vocamv-app.onrender.com` (Step 4 で確認した URL)
5. Deploy → 1〜2分で完了
6. `https://vocamv-XXX.vercel.app` の URL をメモ

### 7. CORS を本番URLに絞る (1分)

Render dashboard → `vocamv-app` → Environment:

- `ALLOWED_ORIGINS` を Step 6 の Vercel URL に変更
- Save → 自動再デプロイ

(`ALLOW_VERCEL_PREVIEWS=true` がデフォルトなので、Pull Request プレビュー URL も自動許可される)

### 8. GitHub Actions Keep-Alive を有効化 (2分)

これが**Renderの15分スリープを防ぐ**最後のピース。

1. リポジトリ → Settings → Secrets and variables → Actions
2. New repository secret:
   - Name: `BACKEND_URL`
   - Value: `https://vocamv-app.onrender.com`
3. Save
4. Actions タブを開いて "Keep Alive" workflow を確認
5. 手動で1回実行 → 緑のチェックマーク = OK

これで**10分ごとに `/healthz` が叩かれてバックエンドが永遠に起きている**状態になります。

### 9. (任意) 監視を仕掛ける

UptimeRobot で **Vercel** の URL も監視:
1. https://uptimerobot.com → 無料サインアップ
2. New Monitor → HTTP(s)
3. URL: `https://vocamv-XXX.vercel.app`
4. Interval: 5 minutes
5. ダウン時の通知先 (Email/LINE/Slack)

これで**プロダクションのダウンタイムをすぐ検知**できる。

---

## 完了チェックリスト

- [ ] `https://vocamv-XXX.vercel.app` が表示される
- [ ] /register でユーザー作成できる
- [ ] /login → /dashboard が見える
- [ ] プロジェクト作成 → 音源アップロード (R2 に入る) → AI解析 → MV生成 → ダウンロード (R2 presigned URL) が通る
- [ ] /admin にログインで7画面アクセス可能
- [ ] **PCをシャットダウンしても URL は生き続ける**
- [ ] GitHub Actions Keep-Alive が10分ごとに走っている
- [ ] R2 dashboard でアップロード済みファイルが見える

→ **完全無料・24時間・本番品質の VocaMV が稼働中**

---

## 運用 Tips

### コードを書き換えてデプロイ

PCで編集 → コミット → push するだけ:

```bash
# どこかコードを直す
git add .
git commit -m "fix: improve mood selection"
git push
```

→ Render と Vercel が自動で検知して再デプロイ (1〜3分)。
**PCはずっと普通の作業用PCのまま使えます**。

### 運用コストを増やしたくなったとき

| やりたいこと | 月額 |
|---|---|
| Render でスリープ無し / RAM 増加 | $7 / Starter |
| Neon で容量3GB / Pointer-In-Time-Recovery | $19 / Launch |
| Upstash で 10,000コマンド/秒 | $0.20/100k |
| R2 で 10GB超 | $0.015/GB |
| 独自ドメイン | 年¥1,000〜 |

カジュアルにバズらない限りは**全部無料のまま使い続けられます**。

---

## クレカ登録に抵抗がある場合の代替

Cloudflare R2 が「無料枠だけど登録時にクレカが要る」のが気になる人は、
**Backblaze B2** に置き換えてください。手順は同じで、エンドポイントだけ違います。

| 項目 | Cloudflare R2 | Backblaze B2 |
|---|---|---|
| 無料容量 | 10GB | 10GB |
| エグレス | **無料** | 無料(月3倍ストレージまで) |
| クレカ要求 | あり (課金されない) | なし (メールのみ) |
| エンドポイント例 | `https://abc.r2.cloudflarestorage.com` | `https://s3.us-west-002.backblazeb2.com` |
| `S3_REGION` | `auto` | `us-west-002` (など実リージョン) |

Backblaze の手順:
1. https://www.backblaze.com/b2/sign-up.html
2. Buckets → Create a Bucket → name `vocamv` / Private
3. App Keys → Add a New Application Key → bucket only / read+write
4. KeyID / applicationKey / Endpoint をメモして `S3_ACCESS_KEY` `S3_SECRET_KEY` `S3_ENDPOINT_URL` に貼る

---

## トラブルシュート

| 症状 | 対処 |
|---|---|
| Renderビルドが OOM (out of memory) | requirements.txt から librosa を一時的に外して、後で復活 |
| Worker のヘルスが Unhealthy | Render は worker を ping しない。`Logs` でクラッシュ理由を確認 |
| `botocore.exceptions.SSLError` | エンドポイントが http:// になってないか確認。R2/B2 は https:// |
| アップロードしたファイルが R2 に出てこない | Bucket名 / Access Key の Permission を確認 |
| MP4 ダウンロードで CORS エラー | R2 Bucket → Settings → CORS Policy に `AllowedOrigins: ["https://*.vercel.app"]` を追加 |
| Keep-Alive workflow が走らない | GitHub の Actions が無効化されていないか確認 (Settings → Actions → Allow all actions) |
| Render free tier が 90日経過後に Postgres 削除? | Neon を使っているのでこれは関係なし。Neon free は永久 |

---

## なぜこれで「本番品質」と言えるのか

| 本番品質要件 | この構成での担保 |
|---|---|
| HTTPS | Render と Vercel が自動 |
| データ永続化 | Neon (Postgres) は自動バックアップ |
| ファイル永続化 | R2 はデータ重複削減 + 99.999999999% durability |
| 認証 | JWT + bcrypt + role-based |
| 監視 | UptimeRobot + Render dashboard + GitHub Actions のログ |
| ログ | request_id 付き構造化ログ + DB に永続化 |
| レート制限 | slowapi で auth/write/read 別々に絞る |
| CORS | 本番ドメインだけに限定 |
| CI | プッシュ毎にテスト + ビルド (.github/workflows/ci.yml) |
| 自動再デプロイ | git push で Render / Vercel が反応 |

→ Hobby スケールの本番には十分。スケールが必要になったら Render を Starter / Neon を Launch にアップグレードしていけば連続性を保ったまま成長できます。
