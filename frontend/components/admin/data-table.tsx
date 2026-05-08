"use client";

import * as React from "react";

import { Card, CardContent } from "@/components/ui/card";

export interface Column<T> {
  key: keyof T | string;
  label: string;
  render?: (row: T) => React.ReactNode;
  className?: string;
}

export function DataTable<T extends { [k: string]: any }>({
  columns,
  rows,
  empty = "no data",
}: {
  columns: Column<T>[];
  rows: T[];
  empty?: string;
}) {
  return (
    <Card>
      <CardContent className="p-0">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs uppercase text-white/50 border-b border-white/5">
              {columns.map((c) => (
                <th key={String(c.key)} className={`px-4 py-3 ${c.className || ""}`}>
                  {c.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 && (
              <tr>
                <td colSpan={columns.length} className="px-4 py-12 text-center text-white/40">
                  {empty}
                </td>
              </tr>
            )}
            {rows.map((row, i) => (
              <tr key={i} className="border-b border-white/5 hover:bg-white/[0.02]">
                {columns.map((c) => (
                  <td key={String(c.key)} className={`px-4 py-3 ${c.className || ""}`}>
                    {c.render ? c.render(row) : String(row[c.key as keyof T] ?? "")}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </CardContent>
    </Card>
  );
}
