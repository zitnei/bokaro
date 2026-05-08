import Link from "next/link";
import { ArrowRight, Sparkles, Wand2, Cpu, Layers } from "lucide-react";

import { Button } from "@/components/ui/button";

export default function HomePage() {
  return (
    <div className="space-y-24">
      <section className="relative overflow-hidden rounded-2xl border border-white/5 grid-bg scanline">
        <div className="relative px-8 py-20 sm:py-28 max-w-3xl">
          <p className="text-cyan-300 text-xs uppercase tracking-[0.3em] mb-4 animate-flicker">
            // vocaloid · video · synthesis
          </p>
          <h1 className="text-4xl sm:text-6xl font-bold leading-tight glow-text">
            音源と歌詞を投げるだけ。<br />
            <span className="text-cyan-300">縦型1080×1920のMV</span>が、AIで自動生成。
          </h1>
          <p className="mt-6 text-white/70 max-w-xl text-lg">
            ボカロ専用のスタジオ。グリッチ、ネオン、波形、歌詞テロップを自動でミックスして、
            ショート動画にそのまま投げ込めるMVを作ります。GTX 1660でも軽快に動作。
          </p>
          <div className="mt-10 flex gap-3">
            <Button asChild size="lg">
              <Link href="/register">
                今すぐ作り始める <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
            <Button asChild size="lg" variant="outline">
              <Link href="/login">ログイン</Link>
            </Button>
          </div>
        </div>
      </section>

      <section className="grid sm:grid-cols-3 gap-6">
        <Feature
          icon={<Wand2 className="h-5 w-5 text-cyan-300" />}
          title="自動MV生成"
          desc="音源・歌詞・雰囲気を渡すと、Celery+FFmpegが裏でMP4を組み立てます。"
        />
        <Feature
          icon={<Sparkles className="h-5 w-5 text-cyan-300" />}
          title="AI音声分析"
          desc="BPM・キー・エネルギー・推奨ムードを抽出し、エフェクトの強度に反映。"
        />
        <Feature
          icon={<Cpu className="h-5 w-5 text-cyan-300" />}
          title="完全ローカル"
          desc="Docker一発でDB/Redis/Worker/UIすべて起動。GPUなしでも動きます。"
        />
      </section>

      <section className="rounded-2xl border border-white/5 bg-ink-800/60 p-8">
        <div className="flex items-center gap-3 mb-4">
          <Layers className="h-5 w-5 text-cyan-300" />
          <h2 className="text-2xl font-semibold glow-text">本番レベルのバックエンド</h2>
        </div>
        <p className="text-white/70 max-w-2xl">
          FastAPI + JWT認証 + ロール権限 (user / premium / admin) +
          Celery + Redis + Postgres + Alembic + 構造化ログ + 管理画面 + 課金フロー +
          API遅延ランキング + テストスイート、すべて含まれています。
        </p>
        <ul className="mt-6 grid sm:grid-cols-2 gap-3 text-sm text-white/80">
          {[
            "Auth: register / login / me / logout (JWT)",
            "Projects: 完全CRUD + 検索",
            "Render: ジョブキュー + ダウンロード",
            "Analysis: librosa による音声特徴抽出",
            "Billing: Checkout / Webhook / 履歴",
            "Admin: ユーザ/動画/ログ/課金/遅延API",
          ].map((t) => (
            <li key={t} className="flex items-center gap-2">
              <span className="h-1.5 w-1.5 rounded-full bg-cyan-400 shadow-glow" />
              {t}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

function Feature({
  icon,
  title,
  desc,
}: {
  icon: React.ReactNode;
  title: string;
  desc: string;
}) {
  return (
    <div className="rounded-xl border border-white/5 bg-ink-800/60 p-6 hover:border-cyan-400/30 transition">
      <div className="h-10 w-10 grid place-items-center rounded-md bg-cyan-500/10 ring-1 ring-cyan-400/30 mb-4">
        {icon}
      </div>
      <h3 className="text-lg font-semibold mb-2">{title}</h3>
      <p className="text-sm text-white/60">{desc}</p>
    </div>
  );
}
