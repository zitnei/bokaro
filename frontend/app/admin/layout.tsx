"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { AuthGuard } from "@/components/auth-guard";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/admin", label: "Overview" },
  { href: "/admin/users", label: "Users" },
  { href: "/admin/projects", label: "Projects" },
  { href: "/admin/renders", label: "Renders" },
  { href: "/admin/payments", label: "Payments" },
  { href: "/admin/logs", label: "Error Logs" },
  { href: "/admin/slow-apis", label: "Slow APIs" },
];

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  return (
    <AuthGuard role="admin">
      <div className="grid lg:grid-cols-[200px_1fr] gap-8">
        <aside className="space-y-1">
          <p className="text-xs uppercase tracking-widest text-white/40 mb-3">Admin</p>
          {NAV.map((n) => {
            const active = path === n.href || (n.href !== "/admin" && path?.startsWith(n.href));
            return (
              <Link
                key={n.href}
                href={n.href}
                className={cn(
                  "block px-3 py-2 rounded-md text-sm transition",
                  active
                    ? "bg-cyan-500/10 text-cyan-300 ring-1 ring-cyan-400/30"
                    : "text-white/70 hover:bg-white/5 hover:text-white"
                )}
              >
                {n.label}
              </Link>
            );
          })}
        </aside>
        <section>{children}</section>
      </div>
    </AuthGuard>
  );
}
