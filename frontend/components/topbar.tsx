"use client";

import Link from "next/link";
import { useRouter, usePathname } from "next/navigation";
import { useEffect } from "react";
import { Music2, LogOut, Shield, User as UserIcon } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useAuth } from "@/lib/store";
import { cn } from "@/lib/utils";

export function Topbar() {
  const { user, loadMe, logout, loaded } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (!loaded) loadMe();
  }, [loaded, loadMe]);

  return (
    <header className="sticky top-0 z-40 w-full border-b border-white/5 bg-ink-900/80 backdrop-blur-md">
      <div className="container max-w-6xl flex items-center justify-between h-14">
        <Link href="/" className="flex items-center gap-2 group">
          <div className="h-8 w-8 grid place-items-center rounded-md bg-cyan-500/10 ring-1 ring-cyan-400/40">
            <Music2 className="h-4 w-4 text-cyan-300" />
          </div>
          <span className="font-semibold tracking-wider glow-text">VocaMV</span>
          <span className="text-xs text-white/40 ml-1 hidden sm:inline">// vocaloid · ai · video</span>
        </Link>

        <nav className="flex items-center gap-1">
          {user && (
            <>
              <NavLink href="/dashboard" active={pathname?.startsWith("/dashboard")}>
                Dashboard
              </NavLink>
              <NavLink href="/projects" active={pathname?.startsWith("/projects")}>
                Projects
              </NavLink>
              {user.role === "admin" && (
                <NavLink href="/admin" active={pathname?.startsWith("/admin")}>
                  <Shield className="h-3.5 w-3.5 mr-1" /> Admin
                </NavLink>
              )}
            </>
          )}
        </nav>

        <div className="flex items-center gap-2">
          {user ? (
            <>
              <span className="text-xs text-white/60 hidden sm:flex items-center gap-1">
                <UserIcon className="h-3.5 w-3.5" />
                {user.username}
                <span className="ml-1 px-1.5 py-0.5 rounded bg-cyan-500/10 text-cyan-300 text-[10px] uppercase">
                  {user.role}
                </span>
              </span>
              <Button
                variant="ghost"
                size="sm"
                onClick={async () => {
                  await logout();
                  router.push("/");
                }}
              >
                <LogOut className="h-3.5 w-3.5" /> Logout
              </Button>
            </>
          ) : (
            <>
              <Button asChild variant="ghost" size="sm">
                <Link href="/login">Login</Link>
              </Button>
              <Button asChild size="sm">
                <Link href="/register">Sign up</Link>
              </Button>
            </>
          )}
        </div>
      </div>
    </header>
  );
}

function NavLink({
  href,
  active,
  children,
}: {
  href: string;
  active?: boolean;
  children: React.ReactNode;
}) {
  return (
    <Link
      href={href}
      className={cn(
        "inline-flex items-center px-3 h-8 rounded-md text-sm transition",
        active ? "bg-cyan-500/10 text-cyan-300" : "text-white/70 hover:bg-white/5 hover:text-white"
      )}
    >
      {children}
    </Link>
  );
}
