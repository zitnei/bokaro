"use client";

import { useEffect, useState } from "react";

import { DataTable } from "@/components/admin/data-table";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";

interface Row {
  id: number;
  request_id: string | null;
  level: string;
  source: string;
  message: string;
  created_at: string;
}

export default function AdminLogsPage() {
  const [rows, setRows] = useState<Row[]>([]);

  useEffect(() => {
    api<{ items: Row[] }>("/api/admin/logs?limit=100")
      .then((r) => setRows(r.items))
      .catch(() => {});
  }, []);

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Error Logs</h1>
      <DataTable
        columns={[
          { key: "id", label: "ID" },
          {
            key: "level",
            label: "Level",
            render: (r) => (
              <Badge tone={r.level === "ERROR" ? "red" : r.level === "WARN" ? "warn" : "default"}>
                {r.level}
              </Badge>
            ),
          },
          { key: "source", label: "Source" },
          {
            key: "message",
            label: "Message",
            render: (r) => <span className="line-clamp-2 max-w-xl">{r.message}</span>,
          },
          {
            key: "request_id",
            label: "Req ID",
            render: (r) => <span className="font-mono text-xs text-white/50">{r.request_id || "-"}</span>,
          },
          {
            key: "created_at",
            label: "When",
            render: (r) => new Date(r.created_at).toLocaleString(),
          },
        ]}
        rows={rows}
      />
    </div>
  );
}
