"use client";

import { useEffect, useState } from "react";

import { DataTable } from "@/components/admin/data-table";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";

interface Row {
  id: number;
  project_id: number;
  status: string;
  progress: number;
  preset: string;
  created_at: string;
  finished_at: string | null;
}

export default function AdminRendersPage() {
  const [rows, setRows] = useState<Row[]>([]);

  useEffect(() => {
    api<{ items: Row[] }>("/api/admin/renders?limit=100")
      .then((r) => setRows(r.items))
      .catch(() => {});
  }, []);

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Render Jobs</h1>
      <DataTable
        columns={[
          { key: "id", label: "ID" },
          { key: "project_id", label: "Project" },
          {
            key: "status",
            label: "Status",
            render: (r) => (
              <Badge
                tone={
                  r.status === "success"
                    ? "success"
                    : r.status === "failed"
                      ? "red"
                      : r.status === "running"
                        ? "warn"
                        : "cyan"
                }
              >
                {r.status}
              </Badge>
            ),
          },
          { key: "progress", label: "%" },
          { key: "preset", label: "Preset" },
          {
            key: "created_at",
            label: "Created",
            render: (r) => new Date(r.created_at).toLocaleString(),
          },
          {
            key: "finished_at",
            label: "Finished",
            render: (r) => (r.finished_at ? new Date(r.finished_at).toLocaleString() : "-"),
          },
        ]}
        rows={rows}
      />
    </div>
  );
}
