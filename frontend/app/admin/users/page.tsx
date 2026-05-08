"use client";

import { useEffect, useState } from "react";

import { DataTable } from "@/components/admin/data-table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { toast } from "@/components/ui/toaster";
import { api } from "@/lib/api";

interface Row {
  id: number;
  email: string;
  username: string;
  role: string;
  is_active: boolean;
  created_at: string;
  project_count: number;
}

export default function AdminUsersPage() {
  const [rows, setRows] = useState<Row[]>([]);

  async function load() {
    const r = await api<{ items: Row[] }>("/api/admin/users?limit=100");
    setRows(r.items);
  }

  useEffect(() => {
    load();
  }, []);

  async function destroy(id: number) {
    if (!confirm(`Delete user #${id}?`)) return;
    try {
      await api(`/api/admin/users/${id}`, { method: "DELETE" });
      toast({ title: "削除しました" });
      load();
    } catch (e: any) {
      toast({ title: "削除失敗", description: e.message, tone: "error" });
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Users</h1>
      <DataTable
        columns={[
          { key: "id", label: "ID" },
          { key: "username", label: "Username" },
          { key: "email", label: "Email" },
          {
            key: "role",
            label: "Role",
            render: (r) => (
              <Badge tone={r.role === "admin" ? "red" : r.role === "premium" ? "cyan" : "default"}>
                {r.role}
              </Badge>
            ),
          },
          {
            key: "is_active",
            label: "Active",
            render: (r) => <Badge tone={r.is_active ? "success" : "warn"}>{r.is_active ? "yes" : "no"}</Badge>,
          },
          { key: "project_count", label: "Projects" },
          {
            key: "created_at",
            label: "Created",
            render: (r) => new Date(r.created_at).toLocaleString(),
          },
          {
            key: "actions",
            label: "",
            render: (r) => (
              <Button onClick={() => destroy(r.id)} variant="danger" size="sm">
                Delete
              </Button>
            ),
            className: "text-right",
          },
        ]}
        rows={rows}
      />
    </div>
  );
}
