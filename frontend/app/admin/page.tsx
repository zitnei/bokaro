"use client";

import { useEffect, useState } from "react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { api } from "@/lib/api";

interface Counts {
  users: number;
  projects: number;
  renders: number;
  payments: number;
}

export default function AdminOverviewPage() {
  const [counts, setCounts] = useState<Counts | null>(null);

  useEffect(() => {
    Promise.all([
      api<{ page: { total: number } }>("/api/admin/users?limit=1"),
      api<{ page: { total: number } }>("/api/admin/projects?limit=1"),
      api<{ page: { total: number } }>("/api/admin/renders?limit=1"),
      api<{ page: { total: number } }>("/api/admin/payments?limit=1"),
    ])
      .then(([u, p, r, pay]) =>
        setCounts({
          users: u.page.total,
          projects: p.page.total,
          renders: r.page.total,
          payments: pay.page.total,
        })
      )
      .catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold glow-text">Overview</h1>
      <div className="grid sm:grid-cols-4 gap-4">
        {(
          [
            { label: "Users", value: counts?.users },
            { label: "Projects", value: counts?.projects },
            { label: "Renders", value: counts?.renders },
            { label: "Payments", value: counts?.payments },
          ] as const
        ).map((s) => (
          <Card key={s.label}>
            <CardHeader>
              <CardTitle className="text-xs uppercase tracking-widest text-white/40">
                {s.label}
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-mono glow-text">{s.value ?? "--"}</div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
