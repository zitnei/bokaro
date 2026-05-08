"use client";

import { useEffect, useState } from "react";

import { DataTable } from "@/components/admin/data-table";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";

interface Row {
  id: number;
  user_id: number;
  plan: string;
  amount_cents: number;
  currency: string;
  status: string;
  created_at: string;
}

export default function AdminPaymentsPage() {
  const [rows, setRows] = useState<Row[]>([]);

  useEffect(() => {
    api<{ items: Row[] }>("/api/admin/payments?limit=100")
      .then((r) => setRows(r.items))
      .catch(() => {});
  }, []);

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Payments</h1>
      <DataTable
        columns={[
          { key: "id", label: "ID" },
          { key: "user_id", label: "User" },
          { key: "plan", label: "Plan" },
          {
            key: "amount_cents",
            label: "Amount",
            render: (r) => `${(r.amount_cents / 100).toFixed(0)} ${r.currency}`,
          },
          {
            key: "status",
            label: "Status",
            render: (r) => (
              <Badge
                tone={r.status === "succeeded" ? "success" : r.status === "failed" ? "red" : "cyan"}
              >
                {r.status}
              </Badge>
            ),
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
