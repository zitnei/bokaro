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

export default function LoginPage() {
  const router = useRouter();
  const { loginWith } = useAuth();
  const [emailOrUsername, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      const r = await api<{ access_token: string }>("/api/auth/login", {
        method: "POST",
        json: { email_or_username: emailOrUsername, password },
        auth: false,
      });
      const u = await loginWith(r.access_token);
      toast({ title: `Welcome back, ${u.username}`, tone: "success" });
      router.push("/dashboard");
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Login failed";
      toast({ title: "ログイン失敗", description: msg, tone: "error" });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="max-w-md mx-auto pt-10">
      <Card>
        <CardHeader>
          <CardTitle>ログイン</CardTitle>
          <CardDescription>VocaMV にサインイン</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={submit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="user">Email または ユーザー名</Label>
              <Input
                id="user"
                value={emailOrUsername}
                onChange={(e) => setEmail(e.target.value)}
                required
                autoComplete="username"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="pw">パスワード</Label>
              <Input
                id="pw"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                autoComplete="current-password"
              />
            </div>
            <Button className="w-full" disabled={busy}>
              {busy ? "..." : "ログイン"}
            </Button>
            <p className="text-sm text-white/60 text-center">
              アカウントがない?{" "}
              <Link href="/register" className="text-cyan-300 hover:underline">
                新規登録
              </Link>
            </p>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
