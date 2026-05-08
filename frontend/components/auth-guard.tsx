"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { useAuth } from "@/lib/store";

export function AuthGuard({
  children,
  role,
}: {
  children: React.ReactNode;
  role?: "user" | "premium" | "admin";
}) {
  const { user, loadMe, loaded } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loaded) loadMe();
  }, [loaded, loadMe]);

  useEffect(() => {
    if (loaded && !user) {
      router.replace("/login");
    } else if (loaded && user && role === "admin" && user.role !== "admin") {
      router.replace("/dashboard");
    } else if (loaded && user && role === "premium" && user.role === "user") {
      router.replace("/dashboard");
    }
  }, [loaded, user, role, router]);

  if (!loaded || !user) {
    return (
      <div className="text-center py-20 text-white/40">読み込み中...</div>
    );
  }
  return <>{children}</>;
}
