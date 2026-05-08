"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Plus, Search } from "lucide-react";

import { AuthGuard } from "@/components/auth-guard";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { toast } from "@/components/ui/toaster";
import { api, type Project } from "@/lib/api";

const STATUS_TONE: Record<Project["status"], "default" | "cyan" | "warn" | "success" | "red"> = {
  draft: "default",
  ready: "cyan",
  rendering: "warn",
  done: "success",
  failed: "red",
};

export default function DashboardPage() {
  return (
    <AuthGuard>
      <Inner />
    </AuthGuard>
  );
}

function Inner() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);

  async function load() {
    try {
      const list = await api<Project[]>("/api/projects");
      setProjects(list);
    } catch (e) {
      toast({ title: "読み込み失敗", tone: "error" });
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function search() {
    if (!q.trim()) return load();
    try {
      const list = await api<Project[]>(`/api/search?q=${encodeURIComponent(q)}`);
      setProjects(list);
    } catch {
      toast({ title: "検索失敗", tone: "error" });
    }
  }

  async function quickCreate() {
    setBusy(true);
    try {
      const p = await api<Project>("/api/projects", {
        method: "POST",
        json: { title: "Untitled MV", mood: "neon" },
      });
      window.location.href = `/projects/${p.id}`;
    } catch {
      toast({ title: "作成失敗", tone: "error" });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-semibold glow-text">Dashboard</h1>
          <p className="text-white/60 mt-1 text-sm">プロジェクト一覧 / クイック作成</p>
        </div>
        <Button onClick={quickCreate} disabled={busy}>
          <Plus className="h-4 w-4" /> 新規プロジェクト
        </Button>
      </div>

      <div className="flex gap-2">
        <Input
          placeholder="タイトル・歌詞・ムードで検索..."
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && search()}
        />
        <Button variant="secondary" onClick={search}>
          <Search className="h-4 w-4" />
        </Button>
      </div>

      {projects.length === 0 ? (
        <Card>
          <CardContent className="py-16 text-center text-white/50">
            まだプロジェクトがありません。「新規プロジェクト」から始めましょう。
          </CardContent>
        </Card>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {projects.map((p) => (
            <Card key={p.id} className="hover:border-cyan-400/30 transition">
              <CardHeader className="pb-3">
                <CardTitle className="text-base">{p.title}</CardTitle>
                <div className="flex items-center gap-2 mt-2">
                  <Badge tone={STATUS_TONE[p.status]}>{p.status}</Badge>
                  <Badge>{p.mood}</Badge>
                </div>
              </CardHeader>
              <CardContent className="text-xs text-white/50 line-clamp-2 min-h-[2.5rem]">
                {p.description || "no description"}
              </CardContent>
              <div className="px-6 pb-6">
                <Button asChild variant="outline" className="w-full" size="sm">
                  <Link href={`/projects/${p.id}`}>編集</Link>
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
