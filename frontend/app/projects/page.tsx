"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import { AuthGuard } from "@/components/auth-guard";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { api, type Project } from "@/lib/api";

export default function ProjectsListPage() {
  return (
    <AuthGuard>
      <Inner />
    </AuthGuard>
  );
}

function Inner() {
  const [list, setList] = useState<Project[]>([]);

  useEffect(() => {
    api<Project[]>("/api/projects").then(setList).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold glow-text">All Projects</h1>
      <Card>
        <CardContent className="p-0">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase text-white/50 border-b border-white/5">
                <th className="px-4 py-3">ID</th>
                <th className="px-4 py-3">タイトル</th>
                <th className="px-4 py-3">Mood</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">更新</th>
                <th className="px-4 py-3" />
              </tr>
            </thead>
            <tbody>
              {list.map((p) => (
                <tr key={p.id} className="border-b border-white/5 hover:bg-white/[0.02]">
                  <td className="px-4 py-3 font-mono text-white/40">#{p.id}</td>
                  <td className="px-4 py-3">{p.title}</td>
                  <td className="px-4 py-3">
                    <Badge>{p.mood}</Badge>
                  </td>
                  <td className="px-4 py-3">
                    <Badge tone={p.status === "done" ? "success" : "cyan"}>{p.status}</Badge>
                  </td>
                  <td className="px-4 py-3 text-white/50 text-xs">
                    {new Date(p.updated_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Button asChild size="sm" variant="outline">
                      <Link href={`/projects/${p.id}`}>開く</Link>
                    </Button>
                  </td>
                </tr>
              ))}
              {list.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-4 py-12 text-center text-white/40">
                    プロジェクトがありません
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  );
}
