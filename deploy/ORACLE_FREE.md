# Oracle Cloud Always Free で完全自前運用 (上級者向け代替案)

Oracle Cloud は **永久無料** の VM を 4 コア / 24GB メモリ / 200GB ディスク分提供しています。
Render の制約 (15分スリープ・揮発ディスク・CPU/RAMの制限) すべてが消える上、
**docker-compose.prod.yml をそのまま動かせる**ので最も自由度が高い選択肢です。

## 提供されるリソース (一生無料)

| 項目 | 量 |
|---|---|
| Always Free Compute (ARM Ampere A1) | 4 OCPU / 24GB RAM 合計 (1台にまとめて確保可) |
| Block Volume | 200GB |
| Object Storage | 20GB |
| 帯域 | 月10TB outbound |
| ロードバランサ | 10Mbps × 1 |

ARM ベースなので、x86 Docker イメージは動かない点に注意 (Python/Node イメージは ARM ビルドあり)。

## 注意点

- 申込時にクレカ登録 + SMS 認証が要る (課金は発生しないが本人確認用)
- Always Free のVM は需要過多のリージョンでは取れないことがある
  - おすすめ: Tokyo を諦めて Osaka / Sydney / Melbourne / Hyderabad
- 90日間使わないと Always Free でも自動停止する → cron で毎日 `uname` を叩くだけでOK

---

## 1. アカウント開設

1. https://signup.cloud.oracle.com/ で Always Free Tier を選択
2. クレカ + SMS 認証
3. ホーム リージョンに Asia Pacific (Tokyo) を選択 (枠が足りなければ Osaka)

## 2. VM を建てる

1. ハンバーガー → Compute → Instances → "Create instance"
2. Name: `vocamv`
3. Image: **Canonical Ubuntu 22.04** (Always Free Eligible)
4. Shape: **VM.Standard.A1.Flex** (Always Free)
   - OCPUs: 4 / Memory: 24 GB
5. SSH key: 公開鍵を貼る (Windows で `ssh-keygen -t ed25519` → `id_ed25519.pub` の内容)
6. "Create" → 1分でできる

## 3. ネットワーク (port 80/443 開放)

VCN は自動でできるが、デフォルトは port 22 のみ。Web 用に Ingress Rules を追加:

1. Networking → Virtual cloud networks → 自動生成された VCN を選択
2. Subnet → Default Security List → "Add Ingress Rules"
3. 2 つ追加:
   - Source CIDR `0.0.0.0/0` / Destination Port Range `80`
   - Source CIDR `0.0.0.0/0` / Destination Port Range `443`

Ubuntu 側のファイアウォールも開ける (後述)。

## 4. ドメインを向ける

ドメインを持っているなら Cloudflare DNS で A レコードを VM の Public IP に向ける。
Cloudflare proxy はオフ (Caddy が証明書取れなくなるため)。

ドメインを持たない場合は無料ドメイン: https://www.duckdns.org (例 `vocamv.duckdns.org`)

## 5. SSH してセットアップ

```bash
ssh ubuntu@<VMのIP>

# 必須パッケージ
sudo apt update
sudo apt install -y docker.io docker-compose-v2 git ufw
sudo systemctl enable --now docker
sudo usermod -aG docker ubuntu
exit
ssh ubuntu@<VMのIP>   # 再ログインしてグループ反映

# ファイアウォール
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw --force enable

# Oracle 側のホストファイアウォールも開ける (これが落とし穴)
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
sudo netfilter-persistent save
```

## 6. リポジトリを clone

```bash
cd /opt
sudo git clone https://github.com/<あなた>/vocamv.git
sudo chown -R ubuntu:ubuntu vocamv
cd vocamv
```

## 7. .env 作成

```bash
cp .env.example .env
nano .env
```

最低限:
```env
JWT_SECRET=<openssl rand -hex 32 で生成>
POSTGRES_PASSWORD=<強いパスワード>
DOMAIN=vocamv.example.com
ALLOWED_ORIGINS=https://vocamv.example.com
MAX_UPLOAD_MB=50
```

## 8. Caddy のドメインを修正

`caddy/Caddyfile` の `{$DOMAIN}` は `.env` から読み込まれるので追加作業なし。

## 9. 起動

```bash
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml logs -f
```

初回ビルドは ARM の librosa wheel ビルドで 10〜15分かかります。コーヒー休憩。

完了したら `https://vocamv.example.com` を開いて VocaMV が表示される。Caddy が自動で
Let's Encrypt 証明書を取得。証明書の TLS A+ ランクが付きます。

## 10. 管理者作成

```bash
docker compose -f docker-compose.prod.yml exec app \
  python -m scripts.seed_admin --email you@example.com --username admin --password "StrongPass!23" --role admin
```

## 11. 90日アクセスチェック対策

cron で毎日VMに何か走らせれば90日タイマーがリセットされる:

```bash
crontab -e
# 毎日朝3時に noop
0 3 * * * uname -a > /dev/null
```

## 12. 自動デプロイ (任意)

GitHub Actions から SSH で `git pull && docker compose up -d --build` を流す:

```yaml
# .github/workflows/oci-deploy.yml
on:
  push:
    branches: [main]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - name: SSH deploy
        uses: appleboy/ssh-action@v1
        with:
          host: ${{ secrets.OCI_HOST }}
          username: ubuntu
          key: ${{ secrets.OCI_SSH_KEY }}
          script: |
            cd /opt/vocamv
            git pull
            docker compose -f docker-compose.prod.yml up -d --build
            docker image prune -f
```

`OCI_HOST` と `OCI_SSH_KEY` (秘密鍵全文) を Secrets に登録するだけで、push だけでデプロイ完了。

---

## こんな人にOracle Cloudが向く

| 当てはまる? | 推奨 |
|---|---|
| 完全自由に好きなだけスケールしたい | ◎ |
| クレカ登録できる | ◎ |
| 自前で SSH やシェル操作ができる | ◎ |
| Render/Vercelより少し手間をかけても良い | ◎ |

## こんな人には Render+Vercel の方がラク

| 当てはまる? | 推奨 |
|---|---|
| クレカ登録したくない | Render+Vercel |
| サーバ運用したくない | Render+Vercel |
| 30秒のコールドスタートは許容できる | Render+Vercel |
| とにかく10分で公開したい | Render+Vercel |

---

## 比較表

| 項目 | Render+Vercel (Free) | Oracle Cloud (Always Free) |
|---|---|---|
| 月額 | 0円 | 0円 |
| クレカ要求 | 不要 | 必要 (課金なし) |
| セットアップ時間 | 30分 | 60〜90分 |
| 常時稼働 | Keep-Alive で実現 | 標準で常時稼働 |
| RAM | 512MB | 24GB |
| ストレージ | R2 + DB は外部 | 200GB ローカル |
| 学習価値 | 中 (PaaS) | 高 (本格的VPS運用) |
| 上限突破 | 課金で素直にスケール | スケールするには別アカ追加 |

両方試して気に入った方に決めるのも全然アリです。
