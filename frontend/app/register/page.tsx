"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { toast } from "@/components/ui/toaster";
import { ApiError, api } from "@/lib/api";
import { useAuth } from "@/lib/store";

export default function RegisterPage() {
  const router = useRouter();
  const { loginWith } = useAuth();
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      await api("/api/auth/register", {
        method: "POST",
        json: { email, username, password },
        auth: false,
      });
      const r = await api<{ access_token: string }>("/api/auth/login", {
        method: "POST",
        json: { email_or_username: email, password },
        auth: false,
      });
      await loginWith(r.access_token);
      toast({ title: "アカウント作成", description: "ようこそ VocaMV へ", tone: "success" });
      router.push("/dashboard");
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Registration failed";
      toast({ title: "登録失敗", description: msg, tone: "error" });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="max-w-md mx-auto pt-10">
      <Card>
        <CardHeader>
          <CardTitle>アカウント作成</CardTitle>
          <CardDescription>無料です。8文字以上のパスワードを設定してください。</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={submit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="username">ユーザー名</Label>
              <Input
                id="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                pattern="[A-Za-z0-9_\-]{3,50}"
                title="英数字とアンダースコア・ハイフン (3-50文字)"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="password">パスワード</Label>
              <Input
                id="password"
                type="password"
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
            <Button className="w-full" disabled={busy}>
              {busy ? "..." : "登録"}
            </Button>
            <p className="text-sm text-white/60 text-center">
              既にアカウントがある?{" "}
              <Link href="/login" className="text-cyan-300 hover:underline">
                ログイン
              </Link>
            </p>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
