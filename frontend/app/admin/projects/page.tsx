"use client";

import { useEffect, useState } from "react";

import { DataTable } from "@/components/admin/data-table";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";

interface Row {
  id: number;
  title: string;
  owner_id: number;
  owner_username: string | null;
  status: string;
  created_at: string;
}

export default function AdminProjectsPage() {
  const [rows, setRows] = useState<Row[]>([]);

  useEffect(() => {
    api<{ items: Row[] }>("/api/admin/projects?limit=100")
      .then((r) => setRows(r.items))
      .catch(() => {});
  }, []);

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Projects</h1>
      <DataTable
        columns={[
          { key: "id", label: "ID" },
          { key: "title", label: "Title" },
          {
            key: "owner_username",
            label: "Owner",
            render: (r) => r.owner_username || `#${r.owner_id}`,
          },
          {
            key: "status",
            label: "Status",
            render: (r) => <Badge tone={r.status === "done" ? "success" : "cyan"}>{r.status}</Badge>,
          },
          {
            key: "created_at",
            label: "Created",
            render: (r) => new Date(r.created_at).toLocaleString(),
          },
        ]}
        rows={rows}
      />
    </div>
  );
}
