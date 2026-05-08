# VPS デプロイ手順 (Hetzner / DigitalOcean / Lightsail / Conoha 等)

VPS = 自分専用の小さな仮想サーバ。月¥600〜¥1,500 で**完全自由・常時稼働・容量無制限**の運用ができます。

## 1. VPS を建てる

| プロバイダ | スペック | 月額 (目安) |
|---|---|---|
| Hetzner CX22 | 2vCPU / 4GB / 40GB | ¥780 |
| DigitalOcean Basic | 1vCPU / 2GB / 50GB | $12 |
| AWS Lightsail | 2vCPU / 2GB | $5 |
| Conoha VPS 2GB | 3vCPU / 2GB | ¥1,065 |

おすすめ: Hetzner CX22 (Tokyo は無いので Helsinki/Falkenstein/Ashburn から選択)。

OS は Ubuntu 22.04 か Ubuntu 24.04 を選択。

## 2. ドメインを取る (任意)

Cloudflare Registrar / お名前.com / ムームードメイン などで `.com` `.dev` `.app` を取得 (年¥1,000〜)。
A レコードを VPS の IP に向ける。HTTPS は Caddy が自動で取ってきます。

ドメイン無しでも動きますが HTTPS が付かないので、できれば取ることを推奨。

## 3. VPS に SSH

```bash
ssh root@<VPSのIP>
```

## 4. Docker と git をインストール

```bash
apt update
apt install -y docker.io docker-compose-v2 git ufw
systemctl enable --now docker
```

簡単なファイアウォール:
```bash
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable
```

## 5. リポジトリを clone

```bash
cd /opt
git clone https://github.com/YOUR_NAME/vocamv.git
cd vocamv
```

## 6. .env を作る

```bash
cp .env.example .env
nano .env
```

最低限以下を埋める:

```bash
# 必須
JWT_SECRET=<openssl rand -hex 32 で生成した32+文字>
POSTGRES_PASSWORD=<強いパスワード>
DOMAIN=yourdomain.com               # ドメインがあれば
ALLOWED_ORIGINS=https://yourdomain.com

# 任意
MAX_UPLOAD_MB=50
```

ドメインが無い場合は `DOMAIN=<VPSのIP>` でも動きますが Caddy の自動 HTTPS は使えないので
Caddyfile を編集して `:80` で listen させてください。

## 7. 起動

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

初回ビルドは 5〜10 分かかります。

ログを確認:
```bash
docker compose -f docker-compose.prod.yml logs -f
```

`https://yourdomain.com` を開いて VocaMV が表示されれば成功。

## 8. 管理者ユーザを作る

```bash
docker compose -f docker-compose.prod.yml exec app \
  python -m scripts.seed_admin --email you@example.com --username admin --password "StrongPass!23" --role admin
```

## 9. アップデート方法

```bash
cd /opt/vocamv
git pull
docker compose -f docker-compose.prod.yml up -d --build
```

## 10. バックアップ

毎日 cron で Postgres ダンプを取る:

```bash
crontab -e
# 毎日3時にバックアップ
0 3 * * * cd /opt/vocamv && docker compose -f docker-compose.prod.yml exec -T db pg_dump -U vocamv vocamv | gzip > /backup/vocamv_$(date +\%Y\%m\%d).sql.gz
```

ストレージ (動画ファイル) も:

```bash
0 4 * * * tar -czf /backup/storage_$(date +\%Y\%m\%d).tar.gz /var/lib/docker/volumes/vocamv_storage
```

## 11. 監視 (任意)

シンプル監視: UptimeRobot (無料) で `https://yourdomain.com/healthz` を5分間隔でチェック。
ダウン時にメール/LINE/Slack に通知。

詳細監視: Grafana + Prometheus を別コンテナで追加するなど。

## トラブルシュート

| 症状 | 対処 |
|---|---|
| `Cannot connect to Docker daemon` | `systemctl start docker` |
| Caddy が証明書を取れない | ドメインの A レコードが VPS の IP を向いているか確認。port 80 が開いているか |
| `disk space full` | `docker system prune -af` で古いイメージを削除 |
| ビルドが遅すぎる | スワップを足す: `fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile` |
| `permission denied` on storage | `chown -R 1000:1000 /var/lib/docker/volumes/vocamv_storage` |
