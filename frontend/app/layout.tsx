import type { Metadata } from "next";
import "./globals.css";

import { Topbar } from "@/components/topbar";
import { Toaster } from "@/components/ui/toaster";

export const metadata: Metadata = {
  title: "VocaMV — ボカロ専用 AI 自動MV制作",
  description: "音源と歌詞をアップロードするだけで縦型1080x1920のMVが自動生成されます。",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ja" className="dark">
      <body>
        <Topbar />
        <main className="container max-w-6xl py-10">{children}</main>
        <Toaster />
        <footer className="mt-24 border-t border-white/5">
          <div className="container max-w-6xl py-6 text-xs text-white/40 flex justify-between">
            <span>VocaMV v0.1 — Vocaloid AI Music Video Studio</span>
            <span>FastAPI · Celery · FFmpeg · Next.js 14</span>
          </div>
        </footer>
      </body>
    </html>
  );
}
