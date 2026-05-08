"use client";

import { useEffect, useState } from "react";

import { DataTable } from "@/components/admin/data-table";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";

interface Row {
  path: string;
  method: string;
  avg_ms: number;
  max_ms: number;
  count: number;
}

export default function AdminSlowApisPage() {
  const [rows, setRows] = useState<Row[]>([]);

  useEffect(() => {
    api<{ items: Row[] }>("/api/admin/slow-apis?limit=50")
      .then((r) => setRows(r.items))
      .catch(() => {});
  }, []);

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Slow APIs</h1>
      <p className="text-sm text-white/60">
        平均レスポンスタイム降順。本番のボトルネック特定に。
      </p>
      <DataTable
        columns={[
          {
            key: "method",
            label: "Method",
            render: (r) => <Badge tone="cyan">{r.method}</Badge>,
          },
          { key: "path", label: "Path" },
          {
            key: "avg_ms",
            label: "Avg ms",
            render: (r) => <span className="font-mono">{r.avg_ms.toFixed(1)}</span>,
          },
          {
            key: "max_ms",
            label: "Max ms",
            render: (r) => <span className="font-mono">{r.max_ms}</span>,
          },
          {
            key: "count",
            label: "Calls",
            render: (r) => <span className="font-mono">{r.count}</span>,
          },
        ]}
        rows={rows}
      />
    </div>
  );
}
